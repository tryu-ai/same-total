"""Pure integer pricing of projected request counts. Nothing here opens a model API."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from fetch import LOCK, ROOT, check

# One integer unit is 1e-7 CNY. No rounding, including the 80 percent profile.
TABLES = {
    "A": ((8, 20), (24, 200), (48, 480)),
    "B": ((8, 48), (20, 120), (40, 240)),
    "R": ((20, 80), (20, 80), (60, 240)),
    "P": ((16, 64), (16, 64), (48, 192)),
}
PAIRS = ("AB", "AR", "BR", "AP")
EMPTY = (None, None)


def index(p):
    return (p > 128000) + (p > 256000)


def binary(p):
    return (p > 131072) + (p > 262144)


def pairs(requests, level=0):
    for item in requests or ():
        item = item or {}
        t = item.get("provider_tokens") or {}
        yield level, t.get("prompt"), t.get("completion")
        for call in item.get("tool_calls") or ():
            agent = (call or {}).get("subagent") or {}
            yield from pairs(agent.get("requests"), level + 1)


def weekly(raw, w):
    import pyarrow.parquet as pq

    name = w["week"]
    m = json.loads((raw / (name + ".json")).read_text(encoding="utf-8"))
    src = pq.ParquetFile(raw / (name + ".parquet"))
    cols = [
        src.schema.column(i).path
        for i in range(len(src.schema))
        if src.schema.column(i).path.endswith(
            (".provider_tokens.prompt", ".provider_tokens.completion")
        )
    ]
    assert "requests.list.element.provider_tokens.prompt" in cols
    assert m["week"] == name
    assert src.metadata.num_rows == sum(item["lines"] for item in m["files"].values())
    outer, inside = [], []
    for batch in src.iter_batches(batch_size=128, columns=cols):
        for requests in batch.column(0).to_pylist():
            for level, p, o in pairs(requests):
                (inside if level else outer).append((p, o))
    return src.metadata.num_rows, outer, inside


def traces(raw, trace):
    with (raw / (trace["trace"] + ".jsonl")).open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            yield rec.get("input_length"), rec.get("output_length")


def clean(records, tight):
    kept = []
    reasons = Counter()
    for p, o in records:
        if type(p) is not int or type(o) is not int:
            reasons["missing_or_nonnumeric"] += 1
        elif p < 1 or o < 0:
            reasons["nonpositive_input_or_negative_output"] += 1
        elif p > 1_000_000:
            reasons["input_above_tariff"] += 1
        elif tight and (p > 990_000 or o > 32_768 or p + o > 1_000_000):
            reasons["size_test"] += 1
        else:
            kept.append((p, o))
    return kept, dict(reasons)


def quote(t, band, p, o):
    a, b = TABLES[t][band]
    return a * p + b * o


def extent(x, y, bands, outputs):
    """Rearrangement bound for the arithmetic pairing experiment only."""
    assert sum(n for n, _, _ in bands) == len(outputs)
    fixed = sum(
        (TABLES[x][j][0] - TABLES[y][j][0]) * p for j, (_, p, _) in enumerate(bands)
    )
    blocks = sorted(
        (TABLES[x][j][1] - TABLES[y][j][1], n) for j, (n, _, _) in enumerate(bands)
    )

    def paired(chunks):
        s = fixed
        i = 0
        for weight, n in chunks:
            s += weight * sum(outputs[i : i + n])
            i += n
        return s

    return [paired(reversed(blocks)), paired(blocks)]


def evaluate(rawrows, tight=False):
    rows, dropped = clean(rawrows, tight)
    n = len(rows)
    result = {"rows": n, "dropped": dropped}
    if not n:
        return result
    ptotal = sum(p for p, _ in rows)
    ototal = sum(o for _, o in rows)
    outputs = sorted(o for _, o in rows)
    avg = (ptotal > n * 128000) + (ptotal > n * 256000)
    bins = [[0, 0, 0] for _ in range(3)]
    actual = Counter()
    bad_k = Counter()
    impacts = [[0, 0] for _ in range(3)]
    binary_moves = 0
    for p, o in rows:
        k = index(p)
        wrong = binary(p)
        binary_moves += k != wrong
        bins[k][0] += 1
        bins[k][1] += p
        bins[k][2] += o
        for t in TABLES:
            actual[t] += quote(t, k, p, o)
            bad_k[t] += quote(t, wrong, p, o)
        delta = quote("R", k, p, o) - quote("A", k, p, o)
        impact = impacts[1 + (delta > 0) - (delta < 0)]
        impact[0] += 1
        impact[1] += delta
    result.update(
        bands=bins,
        prompt=ptotal,
        completion=ototal,
        zero_output=outputs.count(0),
        repriced_by_binary_k=binary_moves,
        lower_equal_higher=impacts,
    )
    assert sum(r[1] for r in impacts) == actual["R"] - actual["A"]
    fees = {}
    for t, prices in TABLES.items():
        sums = [quote(t, j, p, o) for j, (_, p, o) in enumerate(bins)]
        assert sum(sums) == actual[t]
        premium_in = sum(
            (prices[j][0] - prices[0][0]) * p for j, (_, p, _) in enumerate(bins)
        )
        premium_out = sum(
            (prices[j][1] - prices[0][1]) * o for j, (_, _, o) in enumerate(bins)
        )
        floor = quote(t, 0, ptotal, ototal)
        assert actual[t] == floor + premium_in + premium_out
        fees[t] = dict(
            actual=actual[t],
            mean=quote(t, avg, ptotal, ototal),
            base=floor,
            binary=bad_k[t],
            premium_in=premium_in,
            premium_out=premium_out,
        )
    result["prices"] = fees
    compares = {}
    for key in PAIRS:
        x, y = key
        observed = actual[x] - actual[y]
        naive = fees[x]["mean"] - fees[y]["mean"]
        low, high = extent(x, y, bins, outputs)
        assert low <= observed <= high
        compares[key] = dict(
            delta=observed,
            mean_delta=naive,
            flip=naive * observed < 0,
            low=low,
            high=high,
            ambiguous=low < 0 < high,
        )
    result["comparisons"] = compares
    return result


def group(all_rows, sessions=None):
    return dict(
        outer_sessions=sessions,
        base=evaluate(all_rows),
        size_check=evaluate(all_rows, True),
    )


def total(rows):
    groups = [r for r in rows if r["rows"]]
    if not groups:
        return {"rows": 0}
    out = {
        k: sum(s[k] for s in groups)
        for k in ("rows", "prompt", "completion", "zero_output", "repriced_by_binary_k")
    }
    out["bands"] = [
        [sum(s["bands"][j][i] for s in groups) for i in range(3)] for j in range(3)
    ]
    out["lower_equal_higher"] = [
        [sum(s["lower_equal_higher"][j][i] for s in groups) for i in range(2)]
        for j in range(3)
    ]
    out["dropped"] = dict(sum((Counter(s["dropped"]) for s in rows), Counter()))
    out["prices"] = {
        t: {k: sum(s["prices"][t][k] for s in groups) for k in groups[0]["prices"][t]}
        for t in TABLES
    }
    out["comparisons"] = {}
    for key in PAIRS:
        comps = [r["comparisons"][key] for r in groups]
        a = {
            k: sum(y[k] for y in comps) for k in ("delta", "mean_delta", "low", "high")
        }
        a["group_flips"] = sum(y["flip"] for y in comps)
        a["group_mean_ties"] = sum(y["mean_delta"] == 0 for y in comps)
        a["group_cost_ties"] = sum(y["delta"] == 0 for y in comps)
        a["group_ambiguous"] = sum(y["ambiguous"] for y in comps)
        a["opportunity_gap"] = sum(abs(y["delta"]) for y in comps if y["flip"])
        a["groups"] = len(comps)
        out["comparisons"][key] = a
    return out


def run(raw):
    for part in ("plan", "migration"):
        expected = (ROOT / (part + ".sha256")).read_text().split()[0]
        assert (
            hashlib.sha256((ROOT / (part + ".md")).read_bytes()).hexdigest() == expected
        )
    check(raw)
    result = {
        "unit": "CNY / 10,000,000",
        "outer": {},
        "nested": {},
        "including_nested": {},
        "qwen": {},
    }
    for w in LOCK["weeks"]:
        n, outer, inside = weekly(raw, w)
        name = w["week"]
        for sec, rows in [
            ("outer", outer),
            ("nested", inside),
            ("including_nested", outer + inside),
        ]:
            result[sec][name] = group(rows, n)
        print(name, n, len(outer), len(inside), flush=True)
    for t in LOCK["traces"]:
        name = t["trace"]
        result["qwen"][name] = group(list(traces(raw, t)))
    for sec in ("outer", "nested", "including_nested"):
        result[sec + "_sum"] = {
            "outer_sessions": sum(s["outer_sessions"] for s in result[sec].values())
        }
        for k in ("base", "size_check"):
            result[sec + "_sum"][k] = total([s[k] for s in result[sec].values()])
    return result


def write_summary(dst, data):
    with dst.open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(
            [
                "source",
                "period",
                "requests",
                "inputs",
                "outputs",
                "above_128k",
                "above_256k",
                "A_CNY",
                "R_CNY",
                "A_mean_CNY",
                "R_mean_CNY",
                "B_CNY",
                "P_CNY",
                "B_mean_CNY",
                "P_mean_CNY",
                "A_R_mean_reverses",
                "A_B_mean_reverses",
                "A_R_output_pairing_can_reverse",
            ]
        )
        for bucket in ("outer", "qwen"):
            for name, load in data[bucket].items():
                t = load["base"]
                costs = t["prices"]
                cmp = t["comparisons"]
                cols = [
                    (m, f)
                    for group in ("AR", "BP")
                    for f in ("actual", "mean")
                    for m in group
                ]
                out.writerow(
                    [
                        bucket,
                        name,
                        t["rows"],
                        t["prompt"],
                        t["completion"],
                        t["rows"] - t["bands"][0][0],
                        t["bands"][2][0],
                        *[f"{costs[m][f] / 1e7:.7f}" for m, f in cols],
                        int(cmp["AR"]["flip"]),
                        int(cmp["AB"]["flip"]),
                        int(cmp["AR"]["ambiguous"]),
                    ]
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    got = run(args.folder)
    path = args.destination
    path.mkdir(exist_ok=True, parents=True)
    (path / "results.json").write_text(
        json.dumps(got, indent=2) + "\n", encoding="utf-8"
    )
    write_summary(path / "workloads.csv", got)
