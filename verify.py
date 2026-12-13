"""Independent Arrow + NumPy counter for every reported stratum.

Uses the same checked files and DuckDB for I/O (partitioning) only.
Does not import the SQL scoring logic. Never writes individual outcomes.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from common import check, digest, settings, shard, srcs

SCHEMA = {
    "ledger": (
        "ledger",
        "truth_ledger_processor",
        "labels_ledger",
        "txn_id",
        "line_id",
        "match_type",
        ["raw", "unique", "eager", "hold", "batch", "residual"],
    ),
    "bank": (
        "payouts",
        "truth_payout_bank",
        "labels_payout",
        "payout_id",
        "stmt_line_id",
        "level",
        ["amount", "unique", "reference", "anchored"],
    ),
}


def column(paths, name):
    arr = pa.concat_arrays(
        [pq.ParquetFile(p).read(columns=[name])[name].combine_chunks() for p in paths]
    )
    check(not arr.null_count, "null in " + name)
    return arr


def locate(values, pool):
    return pc.fill_null(pc.index_in(values, value_set=pool), -1).to_numpy()


def part(files, names, counts):
    obs = column(files["obs"], "left_id")
    n = len(obs)
    check(pc.count_distinct(obs).as_py() == n and n > 0, "observations")
    indices = locate(obs, column(files["labels"], "left_id"))
    check(np.all(indices >= 0), "unlabeled item")
    eligible = pc.take(column(files["labels"], "can_link"), indices).to_numpy(
        zero_copy_only=False
    )
    categ = pc.take(column(files["labels"], "grouping"), indices).dictionary_encode()
    code = categ.indices.to_numpy().astype(np.int32) * 2 + eligible
    divisions = list(enumerate(categ.dictionary.to_pylist()))

    # Every observed truth target is unique in its shard. Look each proposed
    # target up in that reverse map and verify the source identity separately.
    who = locate(column(files["truth"], "left_id"), obs)
    right = column(files["truth"], "right_id")
    check(pc.count_distinct(right).as_py() == len(who), "truth target")
    truth = np.bincount(who[who >= 0], minlength=n)
    anchors = locate(column(files["pred"], "left_id"), obs)
    check(np.all(anchors >= 0), "prediction outside inputs")
    pos = locate(column(files["pred"], "right_id"), right)
    hit = np.r_[who, -1][pos] == anchors
    flags = column(files["pred"], "bits").to_numpy()
    check(np.all((flags > 0) & (flags < (1 << len(names)))), "invalid method")
    base = np.bincount(code)
    for j, method in enumerate(names):
        used = ((flags >> j) & 1).astype(bool)
        offered = np.bincount(anchors[used], minlength=n)
        shared = np.bincount(anchors[used & hit], minlength=n)
        supported = shared * eligible
        good = (offered == supported) & (offered > 0)
        held = offered == 0
        arrays = dict(
            published_links=truth,
            eligible_links=truth * eligible,
            proposed_links=offered,
            false_links=offered - shared,
            unsupported_links=offered - supported,
            supported_links=supported,
            covered=~held,
            complete=good & (truth == offered),
            incomplete=good & (truth > offered),
            wrong_groups=offered > supported,
            held=held,
            held_unmatchable=held & ~eligible,
            held_matchable=held & eligible,
        )
        summed = {k: np.bincount(code, weights=v) for k, v in arrays.items()}
        for idx, category in divisions:
            for ok in (True, False):
                i = 2 * idx + int(ok)
                if i >= len(base) or not base[i]:
                    continue
                entry = {k: int(v[i]) for k, v in summed.items()}
                entry["n"] = int(base[i])
                counts[method, category, ok].update(entry)
                counts[method, None, None].update(entry)
    return len(who) - int(truth.sum()), len(anchors)


def verify(src, folder, pilot, parts):
    expected = json.loads((folder / "report.json").read_text())
    meta = json.loads((folder / "predictions.json").read_text())
    check(expected["pilot"] == pilot and expected["tier"] == src.name, "report")
    for key, (o, t, labels, a, b, c, names) in SCHEMA.items():
        raw, _ = srcs(src, [o, t, labels])
        pred = []
        for f, r in sorted(meta["files"].items()):
            if f.startswith(key) and r["sha256"]:
                p = (folder / f).resolve()
                check(
                    p.is_relative_to(folder) and digest(p) == r["sha256"],
                    "prediction hash",
                )
                pred.append(str(p))
        paths = dict(obs=raw[o], truth=raw[t], labels=raw[labels], pred=pred)
        cols = dict(
            obs=a + " as left_id",
            truth=f"{a} as left_id,{b} as right_id",
            labels=f"{a} as left_id,{c} as grouping,is_matchable as can_link",
            pred="aid as left_id,bid as right_id,mask as bits",
        )
        n = parts or (
            {"small": 2, "medium": 11, "large": 109}[src.name] if key == "ledger" else 3
        )
        counts = defaultdict(Counter)
        omitted = edges = 0
        with TemporaryDirectory(dir=folder) as tmp:
            jobs = shard(paths, Path(tmp), n, "md5_number_lower(left_id)", cols)
            for i in range(n):
                missing, proposals = part(jobs[i], names, counts)
                omitted += missing
                edges += proposals
                if (i + 1) % 10 == 0:
                    print(key, i + 1, "/", n, flush=True)
        ref = expected[key]
        check(
            omitted == ref["totals"]["omitted_truth"]
            and edges == ref["totals"]["predicted_distinct_edges"],
            "independent totals",
        )
        for row in ref["by_class"]:
            r = row.copy()
            k = tuple(r.pop(p) for p in ("method", "category", "eligible"))
            check(dict(counts.pop(k)) == r, repr(k))
        for m, row in ref["methods"].items():
            check(dict(counts.pop((m, None, None))) == row, m)
        check(not counts, "extra strata")
        print(
            src.name,
            key,
            len(ref["by_class"]),
            "strata and",
            len(ref["methods"]),
            "totals agree",
            flush=True,
        )


if __name__ == "__main__":
    verify(*settings(__doc__))
