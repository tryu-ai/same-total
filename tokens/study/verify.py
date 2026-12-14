"""Independent query of the original, pinned columns using DuckDB."""

import argparse
import csv
import hashlib
import itertools
import json
import random
from pathlib import Path

import duckdb

from fetch import LOCK, check

# Prices below are in tenths of CNY per million tokens.
# Different implementation from replay.py. No expected numbers are pasted in.
PRICES = {
    "A": ([8, 24, 48], [20, 200, 480]),
    "B": ([8, 20, 40], [48, 120, 240]),
    "R": ([20, 20, 60], [80, 80, 240]),
    "P": ([16, 16, 48], [64, 64, 192]),
}
COMPS = ["AB", "AR", "AP", "BR"]


def expect(actual, want, reason):
    if actual != want:
        raise AssertionError((reason, actual, want))


def bracket(x):
    return 0 if x <= 128_000 else 2 if x > 256_000 else 1


def full(t, p, o):
    i = bracket(p)
    return PRICES[t][0][i] * p + PRICES[t][1][i] * o


def test_extremes():
    from replay import evaluate

    rng = random.Random(31788)
    cases = 0
    for n in range(1, 8):
        for _ in range(7):
            p = [
                rng.choice([1, 128000, 128001, 256000, 256001, 1000000])
                for _ in range(n)
            ]
            o = [rng.randrange(0, 25_000) for _ in range(n)]
            estimates = evaluate(list(zip(p, o)))["comparisons"]
            for key in COMPS:
                x, y = key
                sums = [
                    sum(full(x, i, j) - full(y, i, j) for i, j in zip(p, order))
                    for order in itertools.permutations(o)
                ]
                expect(
                    [min(sums), max(sums)],
                    [estimates[key][k] for k in ("low", "high")],
                    "permutations",
                )
                cases += len(sums)
    return cases


def gate(token):
    return f"(CASE WHEN p <= {128 * token} THEN 1 WHEN p <= {256 * token} THEN 2 ELSE 3 END)"


def testcase(conn, captured, what):
    r = conn.execute("SELECT count(*) FROM sample").fetchone()[0]
    for k, size in [
        ("base", ""),
        ("size_check", " AND p<=990000 AND o<=32768 AND p+o<=1000000"),
    ]:
        subset = captured[k]
        expect(r, subset["rows"] + sum(subset["dropped"].values()), what + " scanned")
        conn.execute(f"""
          CREATE OR REPLACE TEMP TABLE ok AS
          SELECT p, o, {gate(1000)} band, {gate(1024)} kib FROM sample
          WHERE p BETWEEN 1 AND 1000000 AND o>=0 {size}
        """)
        if not subset["rows"]:
            expect(
                conn.execute("SELECT count(*) FROM ok").fetchone()[0],
                0,
                what + " empty",
            )
            continue
        checks = ("rows", "prompt", "completion", "zero_output", "repriced_by_binary_k")
        obs = conn.execute(
            "SELECT count(*),sum(p),sum(o),count_if(o=0),count_if(band!=kib) FROM ok"
        ).fetchone()
        expect(obs, tuple(subset[q] for q in checks), what + " usage")
        agg = conn.execute(
            "SELECT band,count(*),sum(p),sum(o) FROM ok GROUP BY band"
        ).fetchall()
        detail = [[0] * 3 for _ in range(3)]
        for b, n, p, o in agg:
            detail[b - 1] = [n, p, o]
        expect(detail, subset["bands"], what + " cards")
        expected_prices = {}
        for tariff, (i, j) in PRICES.items():
            answer = conn.execute(f"""
               WITH a AS (SELECT sum(p) as pi, sum(o) as co,
                 sum(p*{i}[band]) ip, sum(o*{j}[band]) op,
                 sum(p*{i}[kib]+o*{j}[kib]) alt,
                 CASE WHEN avg(p)<=128000 THEN 1 WHEN avg(p)<=256000 THEN 2 ELSE 3 END AS m FROM ok)
               SELECT ip+op,pi*{i}[m]+co*{j}[m],pi*{i}[1]+co*{j}[1],
                      alt,ip-pi*{i}[1],op-co*{j}[1] FROM a
            """).fetchone()
            expected_prices[tariff] = dict(
                zip(
                    ("actual", "mean", "base", "binary", "premium_in", "premium_out"),
                    answer,
                )
            )
        expect(expected_prices, subset["prices"], what + " prices")
        gain = conn.execute("""
            WITH t AS (SELECT p*[12,-4,12][band]+o*[60,-120,-240][band] AS movement FROM ok)
            SELECT sign(movement) AS s,count(*),sum(movement) FROM t GROUP BY s
        """).fetchall()
        tbl = [[0, 0] for _ in range(3)]
        for s, n, m in gain:
            tbl[1 + s] = [n, m]
        expect(tbl, subset["lower_equal_higher"], what + " changes")
        for key in COMPS:
            x, y = key
            diff_in = [a - b for a, b in zip(PRICES[x][0], PRICES[y][0])]
            diff_out = [a - b for a, b in zip(PRICES[x][1], PRICES[y][1])]
            amount = expected_prices[x]["actual"] - expected_prices[y]["actual"]
            mean = expected_prices[x]["mean"] - expected_prices[y]["mean"]
            # Independent row-number join on band slopes and length order.
            lo, hi = conn.execute(f"""
                WITH rates AS (
                    SELECT p*{diff_in}[band] fixed_cost, {diff_out}[band] weight,
                    row_number() over (order by {diff_out}[band] asc) AS rid FROM ok
                ), amounts AS (
                    SELECT o, row_number() over (order by o asc) AS rid,
                    count(*) over () AS n FROM ok
                )
                SELECT sum(r.fixed_cost+r.weight*b.o),sum(r.fixed_cost+r.weight*a.o)
                FROM rates r JOIN amounts a ON r.rid=a.rid JOIN amounts b ON r.rid=b.n+1-b.rid
            """).fetchone()
            expect(
                dict(
                    low=lo,
                    high=hi,
                    delta=amount,
                    mean_delta=mean,
                    ambiguous=lo < 0 < hi,
                    flip=amount * mean < 0,
                ),
                subset["comparisons"][key],
                what + " " + key,
            )


def scan(path, name, db, results):
    week = name["week"]
    n = results["outer"][week]["outer_sessions"]
    meta = json.loads((path / (week + ".tables.json")).read_text(encoding="utf-8"))
    ref = hashlib.sha256((path / (week + ".json")).read_bytes()).hexdigest()
    expect(meta["manifest_sha256"], ref, week + " manifest")
    src = path / (week + ".parquet")
    m = db.execute("SELECT count(*) FROM read_parquet(?)", [str(src)]).fetchone()[0]
    expect(m, n, week + " sessions")
    rec = "SELECT unnest(requests) entry FROM read_parquet(?)"
    depth = db.execute(
        "SELECT count(*) FROM parquet_schema(?) WHERE name='provider_tokens'",
        [str(src)],
    ).fetchone()[0]
    db.execute("CREATE OR REPLACE TEMP TABLE gathered(p BIGINT,o BIGINT, nesting INT)")
    for lv in range(depth):
        db.execute(
            f"INSERT INTO gathered SELECT entry.provider_tokens.prompt,entry.provider_tokens.completion,{lv} FROM ({rec})",
            [str(src)],
        )
        rec = f"SELECT unnest(item.subagent.requests) entry FROM (SELECT unnest(entry.tool_calls) item FROM ({rec}))"
    count = db.execute("SELECT count(*) FROM gathered").fetchone()[0]
    official = meta["files"]["requests.parquet"]["rows"]
    expect(count, official, week + " outer and nested request counts")
    print(week, "session requests", count, "processed requests", official, flush=True)
    for part, condition in [
        ("outer", "nesting=0"),
        ("nested", "nesting>0"),
        ("including_nested", "true"),
    ]:
        db.execute(
            "CREATE OR REPLACE TEMP TABLE sample AS SELECT p,o FROM gathered WHERE "
            + condition
        )
        testcase(db, results[part][week], week + " " + part)
    return count, official


def verify(raw, study):
    check(raw)
    data = json.loads((study / "results.json").read_text(encoding="utf-8"))
    db = duckdb.connect(
        config={
            "memory_limit": "840MB",
            "threads": 1,
            "preserve_insertion_order": False,
        }
    )
    weeks = [scan(raw, w, db, data) for w in LOCK["weeks"]]
    for t in LOCK["traces"]:
        name = t["trace"]
        db.execute(
            """
           CREATE OR REPLACE TEMP TABLE sample AS
           SELECT input_length AS p, output_length AS o FROM read_json(?,format='newline_delimited',
             columns={input_length:'BIGINT',output_length:'BIGINT'})
        """,
            [str(raw / (name + ".jsonl"))],
        )
        testcase(db, data["qwen"][name], name)
    for src in ("outer", "nested", "including_nested"):
        for subset in ("base", "size_check"):
            each = [v[subset] for v in data[src].values() if v[subset]["rows"]]
            a = data[src + "_sum"][subset]
            for fld in (
                "rows",
                "prompt",
                "completion",
                "zero_output",
                "repriced_by_binary_k",
            ):
                expect(a[fld], sum(t[fld] for t in each), src + fld)
            for t in PRICES:
                for stat in (
                    "mean",
                    "actual",
                    "base",
                    "binary",
                    "premium_in",
                    "premium_out",
                ):
                    expect(
                        a["prices"][t][stat],
                        sum(s["prices"][t][stat] for s in each),
                        t + stat,
                    )
            for key in COMPS:
                c = [t["comparisons"][key] for t in each]
                z = a["comparisons"][key]
                expect(z["group_flips"], sum(t["flip"] for t in c), key + " flips")
                expect(
                    z["group_ambiguous"],
                    sum(t["ambiguous"] for t in c),
                    key + " orders",
                )
                for k in ("low", "high", "mean_delta", "delta"):
                    expect(z[k], sum(t[k] for t in c), key + " " + k)
    import decimal

    with (study / "workloads.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
        expect(len(rows), 20, "workloads")
        for row in rows:
            v = data[row["source"]][row["period"]]["base"]
            for t in PRICES:
                for s, mid in [("mean", "_mean"), ("actual", "")]:
                    val = int(decimal.Decimal(row[t + mid + "_CNY"]) * 10**7)
                    expect(val, v["prices"][t][s], "CSV")
    print(
        "Published counts matched in",
        sum(x == y for x, y in weeks),
        "weeks out of",
        len(weeks),
    )
    print("Count differences", [(i, x - y) for i, (x, y) in enumerate(weeks) if x != y])
    print("Tested", test_extremes(), "small assignments")
    print("Passed projections, tariff, band summaries, bounds, size checks and CSV")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("study", type=Path)
    args = parser.parse_args()
    verify(args.raw, args.study)
