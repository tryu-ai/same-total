"""SQL recount. No import of the Arrow grouping or pricing functions."""

import argparse
import csv
import json
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import duckdb
from fetch import LOCK, check


def check_equal(x, y, label):
    if x != y:
        raise ValueError(label)


def dec(t, k):
    return Fraction(t["e7"], t.get(k, 1)) if t["active"] else None


def compare(x, y):
    if not x["active"] or not y["active"]:
        return None

    def sign(v):
        return 1 if v > 0 else -1 if v < 0 else 0

    return {
        k: sign(dec(y, k) - dec(x, k)) for k in ("active", "calls", "sessions", "total")
    }


def count(pairs):
    c = {
        "n": len(pairs),
        "same": 0,
        "tie": 0,
        "up_down": 0,
        "down_up": 0,
        "opposite": 0,
    }
    for a, b in pairs:
        if 0 in (a, b):
            c["tie"] += 1
        elif a == b:
            c["same"] += 1
        else:
            c["up_down" if a > b else "down_up"] += 1
            c["opposite"] += 1
    return c


def recount(raw, study):
    check(raw)
    data = json.loads((study / "weeks.json").read_text())
    with (study / "weeks.csv").open() as f:
        csv_rows = list(csv.DictReader(f))
    weeks = [w["week"] for w in LOCK["weeks"]]
    check_equal(len(csv_rows), 4 * len(weeks), "CSV length")
    check_equal(weeks, data["weeks"], "date sequence")
    db = duckdb.connect(":memory:")
    db.execute("SET threads=3")
    db.execute("SET memory_limit='1900MB'")
    db.execute(
        "CREATE TEMP TABLE counts(day INT, uid VARCHAR, sid BIGINT, i BIGINT, o BIGINT, hit BIGINT)"
    )
    db.execute("CREATE TEMP TABLE original(day INT, uid VARCHAR)")
    for j, w in enumerate(weeks):
        path = str(raw / (w + ".parquet"))
        db.execute(
            "INSERT INTO original SELECT ?, user_id FROM read_parquet(?)", [j, path]
        )
        # The row number is assigned before expanding the outer requests.
        db.execute(
            """
          INSERT INTO counts
            SELECT ?, uid, sid, item.provider_tokens.prompt,
                   item.provider_tokens.completion,item.provider_tokens.cached
              FROM (SELECT uid,sid,unnest(requests) item
                      FROM (SELECT user_id uid, row_number() OVER () sid,requests FROM read_parquet(?)))
            WHERE item.provider_tokens.prompt BETWEEN 1 AND 1000000
              AND item.provider_tokens.completion >= 0""",
            [j, path],
        )
    check_equal(
        db.execute("SELECT count(*),count(DISTINCT uid) FROM original").fetchone(),
        (data["all_rows"], data["all_distinct_labels"]),
        "source",
    )
    vals = db.execute("""
         SELECT count(*),sum(i),count(hit),
                count(*) FILTER (WHERE hit BETWEEN 0 AND i),
                sum(i) FILTER (WHERE hit BETWEEN 0 AND i),
                sum(hit) FILTER (WHERE hit BETWEEN 0 AND i),
                count(DISTINCT uid), count(DISTINCT (day,uid))>count(DISTINCT uid)
           FROM counts""").fetchone()
    check_equal(
        vals[-2:], (data["retained_labels"], data["labels_repeat"]), "label count"
    )
    check_equal(
        dict(
            zip(
                (
                    "calls",
                    "in",
                    "reported",
                    "with_cache_field",
                    "cache_field_inputs",
                    "reported_cached",
                ),
                vals[:-2],
                strict=True,
            )
        ),
        data["gateway_cache_field"],
        "cache fields",
    )

    def agg(query, params):
        values = db.execute(
            f"""SELECT count(*), coalesce(sum(ns),0),coalesce(sum(nc),0),
            coalesce(sum(total),0) FROM ({query})""",
            params,
        ).fetchone()
        return dict(zip(("active", "sessions", "calls", "e7"), values, strict=True))

    for t in ("base", "size"):
        cond = "TRUE" if t == "base" else "i<=990000 AND o<=32768 AND i+o<=1000000"
        for name, charge in {
            "R": "(i+4*o)*IF(i<=256000,20,60)",
            "A": "(i*8+o*20)+IF(i>128000,i*16+o*180,0)+IF(i>256000,i*24+o*280,0)",
        }.items():
            db.execute(f"""CREATE OR REPLACE TEMP TABLE weekly AS
                           SELECT day,uid,count(DISTINCT sid) ns,count(*) nc,sum({charge}) total
                           FROM counts WHERE {cond} GROUP BY 1,2""")
            target = data[t][name]

            def total(d):
                return agg("SELECT * FROM weekly WHERE day=?", [d])

            def common(d, ref):
                return agg(
                    "SELECT * FROM weekly a WHERE day=? AND EXISTS (SELECT * FROM weekly b WHERE a.uid=b.uid AND b.day=?)",
                    [d, ref],
                )

            def drop(d):
                return agg(
                    "SELECT * FROM weekly WHERE day=? QUALIFY total<max(total) OVER ()",
                    [d],
                )

            alls = [total(d) for d in range(len(weeks))]
            check_equal(alls, target["weekly"], "weekly totals")
            csv_set = [
                (
                    r["week"],
                    int(r["active_labels"]),
                    int(r["sessions"]),
                    int(r["requests"]),
                    Decimal(r["CNY"]) * 10**7,
                )
                for r in csv_rows
                if r["fixed_price"] == name and r["filter"] == t
            ]
            check_equal(
                csv_set,
                [
                    (w, v["active"], v["sessions"], v["calls"], v["e7"])
                    for w, v in zip(weeks, alls, strict=True)
                ],
                "csv",
            )
            periods = []
            for d in range(len(weeks) - 1):
                a, b = common(d, d + 1), common(d + 1, d)
                check_equal(a["active"], b["active"], "matching")
                periods.append(
                    dict(
                        earlier=weeks[d],
                        later=weeks[d + 1],
                        signs=compare(alls[d], alls[d + 1]),
                        without_largest=compare(drop(d), drop(d + 1)),
                        common=dict(earlier=a, later=b, signs=compare(a, b))
                        if a["active"] >= 10
                        else None,
                    )
                )
            check_equal(periods, target["intervals"], "paired values and signs")
            common_rows = [r for r in periods if r["common"]]
            checks = {
                "overall_common": count(
                    [
                        (r["signs"]["active"], r["common"]["signs"]["active"])
                        for r in common_rows
                    ]
                ),
                "common_calls_active": count(
                    [
                        (r["common"]["signs"]["calls"], r["common"]["signs"]["active"])
                        for r in common_rows
                    ]
                ),
                "drop_calls_active": count(
                    [
                        (r["without_largest"]["calls"], r["without_largest"]["active"])
                        for r in periods
                        if r["without_largest"]
                    ]
                ),
            }
            for m in ("total", "sessions", "active"):
                checks["calls_" + m] = count(
                    [(r["signs"]["calls"], r["signs"][m]) for r in periods]
                )
            check_equal(checks, target["counts"], "direction counts")
            print(
                name,
                t,
                "all matched",
                len(periods),
                "intervals",
                len(common_rows),
                "eligible intersections",
            )
    db.close()


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("raw", type=Path)
    a.add_argument("--study", type=Path, default=Path(__file__).resolve().parent)
    p = a.parse_args()
    recount(p.raw, p.study)
