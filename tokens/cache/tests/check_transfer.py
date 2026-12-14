"""Recount the four comparison traces with Python tuples and bisection, no replay imports."""

from __future__ import annotations
from bisect import bisect_left
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import argparse
import json

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT.parent / "study/sources.json").read_text())["traces"]
EXPECTED = json.loads((ROOT / "study/transfer.json").read_text())
PAIRS = ("default_cold", "wait_cold", "last_cold", "wait_default", "last_default")


def load(path, spec):
    assert path.stat().st_size == spec["bytes"]
    with path.open("rb") as f:
        assert sha256(f.read()).hexdigest() == spec["sha256"]
    table = {}
    i = Counter()
    with path.open(encoding="utf8") as f:
        for line in f:
            d = json.loads(line, parse_float=Decimal)
            key = d["chat_id"]
            n = d["input_length"]
            assert key not in table and 0 <= 16 * len(d["hash_ids"]) - n < 16
            i["input_full"] += n
            i["tail_tokens"] += n % 16
            i["rows"] += 1
            blocks = tuple(d["hash_ids"][: n // 16])
            table[key] = (d["parent_chat_id"], Decimal(d["timestamp"]), blocks)
    links = defaultdict(set)
    for k, (par, t, _) in table.items():
        if par < 0:
            continue
        if par not in table:
            i["missing_parents"] += 1
            continue
        i["order_violations"] += int(table[par][1] > t)
        links[par].add(k)
        links[k].add(par)
    mark = {}
    n = 0
    for k in table:
        if k in mark:
            continue
        n += 1
        todo = [k]
        while todo:
            u = todo.pop()
            if u in mark:
                continue
            mark[u] = n
            todo.extend(links[u])
    i["roots"] = n
    i["cycles"] = (
        sum(2 for par, _, _ in table.values() if par in table and par >= 0) // 2
        - len(table)
        + n
    )
    i["singletons"] = sum(q == 1 for q in Counter(mark.values()).values())
    assert i == Counter(EXPECTED[spec["trace"]]["info"])
    # Keep stable ties from the original input.
    return sorted(
        ((t, mark[k], b) for k, (_, t, b) in table.items()), key=lambda x: x[0]
    )


def common(a, b):
    # Both first 256-block slices matched. Search the remainder via bisection.
    lo, hi = 256, min(len(a), len(b))
    while lo < hi:
        n = (lo + hi + 1) // 2
        if a[256:n] == b[256:n]:
            lo = n
        else:
            hi = n - 1
    return 16 * lo


def count(rows, lag, pool):
    heads = defaultdict(list)
    last = {}
    counts = defaultdict(Counter)
    for order, (time, tree, blocks) in enumerate(rows):
        s = 0 if pool else tree
        f = counts[s]
        n = len(blocks) * 16
        f["requests"] += 1
        f["input"] += n
        last[s] = order
        if n >= 4096:
            f["eligible"] += 1
            heads[(s, blocks[:256])].append((time, order, blocks))
    for (s, _), bucket in heads.items():
        f = counts[s]
        times = [x[0] for x in bucket]
        allowed = []
        for stamp, order, b in bucket:
            t0 = bisect_left(times, stamp - 300 - lag)
            t1 = bisect_left(times, stamp - lag)
            direct = wait = 0
            for j in range(t0, t1):
                match = common(b, bucket[j][2])
                if match > direct:
                    direct = match
                if allowed[j] and match > wait:
                    wait = match
                if wait == len(b) * 16:
                    break
            allowed.append(t1 > t0)
            n = len(b) * 16
            for m, r, on in [
                ("default", direct, True),
                ("last", direct, order != last[s]),
                ("wait", wait, t1 > t0),
            ]:
                f[m + "_r"] += r
                if on:
                    f[m + "_w"] += n - r
    combined = Counter()
    for f in counts.values():
        for m in ["cold", "default", "wait", "last"]:
            r, w = f[m + "_r"], f[m + "_w"]
            f[m + "_cost20"] = r + 25 * w + 20 * (f["input"] - r - w)
        for p in PAIRS:
            m, o = p.split("_")
            a, b = f[m + "_cost20"], f[o + "_cost20"]
            comp = "less" if a < b else "same" if a == b else "more"
            f[f"{m}_vs_{o}_{comp}"] += 1
        f["scopes"] = 1
        f["no_eligible"] = int(f["eligible"] == 0)
        combined.update(f)
    return combined


def check(raw):
    for spec in LOCK:
        name = spec["trace"]
        groups = load(raw / (name + ".jsonl"), spec)
        for kind, lag in [("tree5", 5), ("tree30", 30), ("tree0", 0), ("pool5", 5)]:
            result = count(groups, lag, kind == "pool5")
            expected = Counter(EXPECTED[name][kind])
            assert result == expected, (
                name,
                kind,
                result - expected,
                expected - result,
            )
            print(name, kind, result["requests"], "matched", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    args = parser.parse_args()
    check(args.raw)
