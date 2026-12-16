"""Run the locked price sensitivity. The input folder is never written to."""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from pathlib import Path

import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
LOCK = HERE.parents[1] / "study/sources.json"
RATES = [(10, 1, 50), (10, 1, 20), (10, 5, 50), (10, 10, 50), (10, 10, 10)]
MODES = ["total", "uncached", "read", "output"]
COLUMNS = ["user_id"] + [
    "requests.list.element.provider_tokens." + k for k in ("prompt", "completion", "cached")
]


def groups(path, meta):
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("Parquet checksum mismatch")
    labels = defaultdict(lambda: [0, 0, 0])
    stats = Counter(outer=0, missing_or_out_of_scope=0, no_valid_cache=0, used=0)
    for batch in pq.ParquetFile(path).iter_batches(batch_size=128, columns=COLUMNS):
        assert batch.schema.names == ["user_id", "requests"]
        for label, calls in zip(batch[0].to_pylist(), batch[1].to_pylist(), strict=True):
            assert type(label) is str and label.strip()
            for item in calls or []:
                stats["outer"] += 1
                t = (item or {}).get("provider_tokens") or {}
                p, o, h = (t.get(k) for k in ("prompt", "completion", "cached"))
                if type(p) is not int or not (0 < p <= 10**6) or type(o) is not int or o < 0:
                    stats["missing_or_out_of_scope"] += 1
                    continue
                if type(h) is not int or not (0 <= h <= p):
                    stats["no_valid_cache"] += 1
                    continue
                values = labels[label]
                values[0] += p - h
                values[1] += h
                values[2] += o
                stats["used"] += 1
    stats["labels"] = len(labels)
    return list(labels.values()), stats


def totals(xs, rates):
    return sum(a * b for a, b in zip(xs, rates, strict=True))


def errors(data, rates):
    full = [totals(x, rates) for x in data]
    bill = sum(full)
    deviations = []
    for i, name in enumerate(MODES):
        observed = [0 if not i else x[i - 1] for x in data]
        paid = [0 if not i else n * rates[i - 1] for n in observed]
        qty = [sum(x) - n for x, n in zip(data, observed, strict=True)]
        charge = bill - sum(paid)
        pool = sum(qty)
        if pool == 0:
            assert charge == 0
        approx = [a + Fraction(y * charge, pool or 1) for a, y in zip(paid, qty, strict=True)]
        assert sum(approx) == bill, name
        deviations.append(sum(abs(a - b) for a, b in zip(approx, full, strict=True)) / 2)
    return deviations, bill


def winners(xs):
    lowest = min(xs[1:])
    return "+".join(MODES[i] for i in (1, 2, 3) if xs[i] == lowest)


def percent(value):
    with localcontext() as ctx:
        ctx.prec = 40
        return format(100 * Decimal(value.numerator) / Decimal(value.denominator), ".8f")


def measures(rows):
    xs = [[e for e in shifted] for shifted, _ in rows]
    gross = sum(bill for _, bill in rows)
    moved = list(map(sum, zip(*xs, strict=True)))
    return {
        "modeled_units": gross,
        "moved_pct": {k: percent(x / gross) for k, x in zip(MODES, moved, strict=True)},
        "best_counter": winners(moved),
        "weekly_wins": dict(Counter(winners(r) for r in xs)),
        "below_total_weeks": {MODES[k]: sum(x[k] < x[0] for x in xs) for k in (1, 2, 3)},
        "above_total_weeks": {MODES[k]: sum(x[k] > x[0] for x in xs) for k in (1, 2, 3)},
        "drop_one_week": dict(Counter(winners([u - v for u, v in zip(moved, r)]) for r in xs)),
        "weekly_pct": [[percent(v / bill) for v in e] for e, bill in rows],
    }


def run(folder):
    pinned = json.loads(LOCK.read_bytes())
    assert pinned["harvard"] == "f65ece8f88f53e3d4e86766b565b8bc3f79344b1"
    assert hashlib.sha256((HERE / "plan.md").read_bytes()).hexdigest() == (
        HERE / "plan.sha256"
    ).read_text().split()[0]
    stats, tasks = {}, {r: [] for r in RATES}
    total, mix = Counter(), [0, 0, 0]
    for w in pinned["weeks"]:
        week = w["week"]
        data, counts = groups(folder / (week + ".parquet"), w)
        stats[week] = dict(counts)
        total.update(counts)
        mix = [a + sum(c) for a, c in zip(mix, zip(*data, strict=True), strict=True)]
        for rate in RATES:
            tasks[rate].append(errors(data, rate))
    assert len(stats) == 16
    assert total["used"] == 1129996 and mix[1] == 196747415765
    total["label_weeks"] = total.pop("labels")
    return {
        "counts": dict(total), "by_week": stats, "token_totals_uro": mix,
        "columns": MODES, "prices_uro": [{"weights": list(r), **measures(tasks[r])} for r in RATES],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.folder), indent=2))
