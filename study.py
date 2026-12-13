"""Compare a local run with the aggregate counts. No row-level data leaves the work folder."""

import argparse
import csv
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIERS = ["small-pilot", "small", "medium", "large"]
TASKS = {
    "ledger": ["raw", "unique", "eager", "hold", "batch", "residual"],
    "bank": ["amount", "unique", "reference", "anchored"],
}
KEYS = "n published_links eligible_links proposed_links supported_links false_links unsupported_links covered complete incomplete wrong_groups held held_matchable held_unmatchable".split()
CATS = {
    "ledger": set(
        "ambiguous exact date_shifted fee_net fx duplicate missing_ref one_to_many unmatched".split()
    ),
    "bank": {"a", "b"},
}


def verify(c, detail):
    if set(c) != set(KEYS) or not all(type(v) is int and v >= 0 for v in c.values()):
        raise ValueError(detail)
    if not (
        c["n"] == c["covered"] + c["held"]
        and c["covered"] == c["complete"] + c["incomplete"] + c["wrong_groups"]
        and c["held"] == c["held_matchable"] + c["held_unmatchable"]
        and c["proposed_links"] == c["supported_links"] + c["unsupported_links"]
        and c["published_links"] >= c["eligible_links"] >= c["supported_links"]
        and c["false_links"] <= c["unsupported_links"]
    ):
        raise ValueError(detail)


def collate(root):
    rows = []
    for tier in TIERS:
        path = root / tier / "report.json"
        if not path.is_file():
            continue
        x = json.loads(path.read_text())
        if x["tier"] != tier.split("-")[0] or x["pilot"] != (tier == "small-pilot"):
            raise ValueError(tier)
        for task, methods in TASKS.items():
            data = x[task]
            missing = data["totals"]["omitted_truth"]
            if (
                type(missing) is not int
                or missing < 0
                or set(data["methods"]) != set(methods)
            ):
                raise ValueError(task)
            for m in methods:
                t = data["methods"][m]
                verify(t, m)
                rows.append(
                    [tier, task, m, "all", "all", missing] + [t[k] for k in KEYS]
                )
                details = []
                for r0 in data["by_class"]:
                    if r0["method"] != m:
                        continue
                    r = r0.copy()
                    r.pop("method")
                    cat = r.pop("category")
                    ok = r.pop("eligible")
                    if cat not in CATS[task] or type(ok) is not bool:
                        raise ValueError("group")
                    verify(r, m)
                    details.append(r)
                    rows.append(
                        [tier, task, m, cat, int(ok), ""] + [r[k] for k in KEYS]
                    )
                if any(sum(r[k] for r in details) != t[k] for k in KEYS):
                    raise ValueError("strata")
    if not rows:
        raise ValueError("No completed report")
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(
        ["tier", "task", "method", "category", "eligible", "omitted_truth"] + KEYS
    )
    writer.writerows(rows)
    return stream.getvalue()


def load_totals():
    out = {}
    with (HERE / "counts.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["category"] != "all":
                continue
            dst = out.setdefault(row["tier"], {}).setdefault(row["task"], {})
            dst[row["method"]] = {k: int(row[k]) for k in ["omitted_truth"] + KEYS}
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="?", type=Path)
    p.add_argument("--export", action="store_true", help="send aggregate CSV to stdout")
    a = p.parse_args()
    if a.runs:
        s = collate(a.runs)
        if a.export:
            print(s, end="")
            raise SystemExit(0)
        tiers = {r[0] for r in list(csv.reader(io.StringIO(s)))[1:]}
        ref = (HERE / "counts.csv").read_text().splitlines(keepends=True)
        if s != ref[0] + "".join(r for r in ref[1:] if r.split(",")[0] in tiers):
            p.exit(1, "Counts do not agree\n")
        print("Verified", ", ".join(sorted(tiers)))
    print(
        "Tier | Hold queue | Batch queue | Additional complete | Additional unsupported links"
    )
    for tier, data in load_totals().items():
        a, b = data["ledger"]["hold"], data["ledger"]["batch"]
        print(
            tier,
            a["held"],
            b["held"],
            b["complete"] - a["complete"],
            b["unsupported_links"] - a["unsupported_links"],
            sep=" | ",
        )
