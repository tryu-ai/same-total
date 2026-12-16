"""Independent vectorized check, using only the four relevant Parquet fields."""
import hashlib
import json
import sys
from collections import Counter
from decimal import Decimal as D, localcontext
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


def grouped(path):
    fields = ["user_id"] + ["requests.list.element.provider_tokens." + f
                            for f in ("cached", "completion", "prompt")]
    table = pq.ParquetFile(path).read(columns=fields).combine_chunks()
    rows = table["requests"].chunk(0)
    who = pc.take(table["user_id"], pc.list_parent_indices(rows))
    stats = pc.list_flatten(rows).field("provider_tokens")
    i, o, c = [stats.field(k) for k in ("prompt", "completion", "cached")]
    ok = pc.and_(pc.greater(i, 0), pc.and_(pc.less_equal(i, 1000000), pc.greater_equal(o, 0)))
    valid = pc.and_(ok, pc.and_(pc.greater_equal(c, 0), pc.less_equal(c, i)))
    t = pa.table({"label": who, "u": pc.subtract(i, c), "r": c, "o": o}).filter(valid)
    collapse = t.group_by("label").aggregate([(f, "sum") for f in "uro"])
    return list(zip(*(collapse[f + "_sum"].to_pylist() for f in "uro"))), (
        len(i), pc.sum(ok).as_py(), t.num_rows
    )


def verify(folder):
    this = Path(__file__).resolve()
    lock = json.loads((this.parents[2] / "study/sources.json").read_bytes())
    reference = json.loads((this.parents[1] / "study/trace.json").read_bytes())
    data, counts, labels = [], [0, 0, 0], 0
    for w in lock["weeks"]:
        path = folder / (w["week"] + ".parquet")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == w["sha256"]
        groups, (outer, valid, used) = grouped(path)
        data.append(groups)
        labels += len(groups)
        tally = reference["by_week"][w["week"]]
        assert (len(groups), outer, outer - valid, valid - used, used) == (
            tally["labels"], tally["outer"], tally["missing_or_out_of_scope"],
            tally["no_valid_cache"], tally["used"]
        )
        for h in range(3):
            counts[h] += sum(r[h] for r in groups)
    assert counts == reference["token_totals_uro"]
    assert labels == reference["counts"]["label_weeks"]
    for series in reference["prices_uro"]:
        weights = series["weights"]
        total = 0
        shifts = []
        for k, grouped_week in enumerate(data):
            base = sum(sum(p * q for p, q in zip(weights, row)) for row in grouped_week)
            total += base
            results = []
            for keep in (None, 0, 1, 2):
                # Discard the exact component. A transfer equals just the positive
                # part of weighted-usage minus blended share for the other meters.
                r = [i for i in range(3) if i != keep]
                pieces = [(sum(z[j] for j in r), sum(z[j] * weights[j] for j in r))
                          for z in grouped_week]
                n = sum(q for q, _ in pieces)
                rest = sum(charge for _, charge in pieces)
                positive = sum(max(charge * n - q * rest, 0) for q, charge in pieces)
                results.append(D(positive) / (n or 1))
            shifts.append(results)
            assert [format(s * 100 / base, ".8f") for s in results] == series["weekly_pct"][k]
        assert total == series["modeled_units"]
        modes = ["total", "uncached", "read", "output"]
        pooled = [sum(v) for v in zip(*shifts)]
        assert dict(zip(modes, (format(100 * s / total, ".8f") for s in pooled))) == series["moved_pct"]

        def key(xs):
            return "+".join(modes[i] for i in (1, 2, 3) if xs[i] == min(xs[1:]))

        assert series["best_counter"] == key(pooled)
        assert series["weekly_wins"] == Counter(map(key, shifts))
        leave_out = [[x - y for x, y in zip(pooled, r)] for r in shifts]
        assert series["drop_one_week"] == Counter(map(key, leave_out))
        for i in [1, 2, 3]:
            assert series["below_total_weeks"][modes[i]] == sum(s[i] < s[0] for s in shifts)
            assert series["above_total_weeks"][modes[i]] == sum(s[i] > s[0] for s in shifts)
    print(f"Independent check OK · {labels} label-weeks, {len(data)} weeks, "
          f"{len(reference['prices_uro'])} schedules")


if __name__ == "__main__":
    with localcontext() as ctx:
        ctx.prec = 70
        verify(Path(sys.argv[1]))
