"""A separate test using the four Qwen-Bailian windows. See followup.md."""

from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
import argparse
from pathlib import Path
import json
import numpy as np

from fetch import ROOT
from replay import shared, METHODS, price, freeze

SPECS = json.loads((ROOT.parents[1] / "study/sources.json").read_text())["traces"]
MINIMUM = 256


@dataclass(slots=True)
class Request:
    time: int
    blocks: np.ndarray


def group(src, spec):
    file = src / (spec["trace"] + ".jsonl")
    assert file.stat().st_size == spec["bytes"]
    with file.open("rb") as f:
        assert sha256(f.read()).hexdigest() == spec["sha256"]
    graph = {}
    events = {}
    info = Counter({"missing_parents": 0, "order_violations": 0, "cycles": 0})
    with file.open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line, parse_float=Decimal)
            k = row["chat_id"]
            assert k not in graph
            graph[k] = row["parent_chat_id"]
            p = row["input_length"]
            assert p >= 0 and len(row["hash_ids"]) == (p + 15) // 16
            info["tail_tokens"] += p % 16
            info["input_full"] += p
            a = np.asarray(row["hash_ids"][: p // 16], dtype=np.int64)
            ticks = Decimal(row["timestamp"]) * 1_000_000_000
            assert int(ticks) == ticks
            events[k] = Request(int(ticks), a)
    roots = {}
    result = defaultdict(list)
    for k, t in events.items():
        j = k
        prev = graph[k]
        if prev >= 0:
            info["missing_parents"] += int(prev not in graph)
            info["order_violations"] += int(
                prev in graph and events[prev].time > t.time
            )
        path = []
        while j not in roots:
            assert j not in path, "Cycle in source lineage"
            path.append(j)
            if graph[j] < 0 or graph[j] not in graph:
                break
            j = graph[j]
        root = roots.get(j, j)
        for i in path:
            roots[i] = root
        result[root].append(t)
    info.update(
        dict(
            rows=len(graph),
            roots=len(result),
            singletons=sum(len(v) == 1 for v in result.values()),
        )
    )
    return list(result.values()), list(events.values()), dict(info)


def measure(lines, delay):
    # All requests share one fixed lag. Separate histories by exact initial
    # 4,096 tokens. A history can then be expired in FIFO order.
    heads = defaultdict(deque)
    stats = Counter()
    n = len(lines)
    lag = delay * 1_000_000_000
    for i, r in enumerate(sorted(lines, key=lambda rec: rec.time)):
        p = 16 * r.blocks.size
        stats["requests"] += 1
        stats["input"] += p
        if r.blocks.size < MINIMUM:
            continue
        stats["eligible"] += 1
        q = heads[r.blocks[:MINIMUM].tobytes()]
        while q and q[0][0] + 300_000_000_000 < r.time:
            q.popleft()
        best = wait = 0
        for end, old, written in reversed(q):
            if end >= r.time:
                continue
            size = shared(r.blocks, old) * 16
            best = max(size, best)
            if written:
                wait = max(size, wait)
            if wait == p:
                break
        q.append((r.time + lag, r.blocks, best > 0))
        assert 0 <= wait <= best <= p
        stats["default_r"] += best
        stats["default_w"] += p - best
        stats["last_r"] += best
        stats["last_w"] += p - best if i < n - 1 else 0
        stats["wait_r"] += wait
        stats["wait_w"] += p - wait if best else 0
    for m in METHODS:
        stats[m + "_cost20"] = price(stats, m)
    for a, b in [
        ("default", "cold"),
        ("wait", "cold"),
        ("last", "cold"),
        ("wait", "default"),
        ("last", "default"),
    ]:
        diff = stats[a + "_cost20"] - stats[b + "_cost20"]
        what = "less" if diff < 0 else ("more" if diff > 0 else "same")
        stats[f"{a}_vs_{b}_{what}"] = 1
    stats["scopes"] = 1
    stats["no_eligible"] = int(stats["eligible"] == 0)
    return stats


def analyze(src, spec):
    roots, allrows, info = group(src, spec)
    tests = {}
    for name, buckets, delay in [
        ("tree5", roots, 5),
        ("tree0", roots, 0),
        ("tree30", roots, 30),
        ("pool5", [allrows], 5),
    ]:
        t = Counter()
        for b in buckets:
            t.update(measure(b, delay))
        assert t["input"] + info["tail_tokens"] == info["input_full"]
        assert t["requests"] == info["rows"]
        assert (
            sum(
                t[k]
                for k in [
                    "default_vs_cold_less",
                    "default_vs_cold_same",
                    "default_vs_cold_more",
                ]
            )
            == t["scopes"]
        )
        tests[name] = dict(t)
    return dict(info=info, **tests)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    freeze()
    for row in (ROOT / "followup.sha256").read_text().splitlines():
        digest, p = row.split("  ")
        assert sha256((ROOT.parent / p).read_bytes()).hexdigest() == digest
    out = {}
    for spec in SPECS:
        name = spec["trace"]
        out[name] = analyze(args.raw, spec)
        print(name, out[name]["info"])
        for k in ["tree5", "tree0", "tree30", "pool5"]:
            v = Counter(out[name][k])
            prices = [v[m + "_cost20"] for m in METHODS]
            print(
                k,
                "eligible",
                v["eligible"],
                *(round(100 * (x / prices[0] - 1), 3) for x in prices[1:]),
                "wait vs default",
                round(100 * (prices[2] / prices[1] - 1), 3),
            )
    text = json.dumps(out, sort_keys=True, indent=2) + "\n"
    target = ROOT / "transfer.json"
    if args.write:
        target.write_text(text)
    else:
        assert target.read_text() == text
