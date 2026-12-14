"""Replay prefix writes on top-level, time-ordered requests. Python 3.14, NumPy.

Run from a checkout on the compressed files. Keep no identifiers in output.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from compression import zstd
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json

import numpy as np

from fetch import LOCK, ROOT, verify

BLOCK = 16
# Scenario name, horizon (seconds), minimum prefix (tokens).
SCENARIOS = [
    ("main", 300, 4096),
    ("short", 60, 4096),
    ("long", 900, 4096),
    ("high", 300, 8192),
]
METHODS = ("cold", "default", "wait", "last")
MARKER = b'"block_ids":['
MAX_ARRAY = 16 << 20


@dataclass(slots=True)
class Turn:
    start: int
    end: int
    blocks: np.ndarray
    route: tuple


def events(file, raw):
    """Replace only dense arrays in the fixed JSONL release, before decoding JSON.

    A complete session may exceed 1 GB of text. Read in small windows, retaining
    compact unsigned integer arrays. The compressed and expanded objects are
    pinned. This reader is deliberately specific to their compact encoding.
    """
    hasher = sha256()
    size = lines = 0
    buf = b""
    parts = []
    arrays = []

    def parse(body):
        if not body:
            return np.empty(0, dtype=np.uint32)
        # The 16 weekly vocabularies each have fewer than 41 million entries.
        if not body[0:1].isdigit() or not body[-1:].isdigit():
            raise ValueError("Expected unsigned IDs")
        a = np.fromstring(body, sep=",", dtype=np.uint32)
        if a.size != 1 + body.count(b",") or a.max() > 41000000:
            raise ValueError("Unexpected block ID encoding")
        return a

    with zstd.open(file, "rb") as f:
        while True:
            x = f.read(4 << 20)
            if x:
                hasher.update(x)
                size += len(x)
            buf += x
            i = 0
            while i < len(buf):
                nl = buf.find(b"\n", i)
                stop = nl if nl != -1 else len(buf)
                while True:
                    j = buf.find(MARKER, i, stop)
                    if j < 0:
                        break
                    start = j + len(MARKER)
                    k = buf.find(b"]", start, stop)
                    if k < 0:
                        if nl >= 0 or stop - start > MAX_ARRAY:
                            raise ValueError("Invalid or too long block array")
                        parts.append(buf[i:j])
                        i = j
                        break
                    parts.extend((buf[i : start - 1], str(len(arrays)).encode()))
                    arrays.append(parse(buf[start:k]))
                    i = k + 1
                if nl < 0:
                    if len(buf) - i > MAX_ARRAY:
                        raise ValueError("Large gap between JSON fields")
                    break
                parts.append(buf[i:nl])
                obj = json.loads(b"".join(parts))
                records = []
                for row in obj["requests"]:
                    a, b = row["start_ms"], row["end_ms"]
                    route = (row["provider"], row["model"])
                    if (
                        type(a) is not int
                        or type(b) is not int
                        or a > b
                        or not all(route)
                    ):
                        raise ValueError("Check timing or routing of source row")
                    idx = row["block_ids"]
                    if type(idx) is not int or not (0 <= idx < len(arrays)):
                        raise ValueError("Unexpected ID field")
                    records.append(Turn(a, b, arrays[idx], route))
                yield records
                lines += 1
                i = nl + 1
                parts.clear()
                arrays.clear()
            buf = buf[i:]
            if not x:
                break
    if buf or parts or arrays:
        raise ValueError("Unfinished JSONL record")
    assert (hasher.hexdigest(), size, lines) == (
        raw["sha256"],
        raw["bytes"],
        raw["lines"],
    )


def shared(a, b):
    """Number of equal whole blocks from the start, in consecutive order."""
    m = min(a.size, b.size)
    if not m or a[0] != b[0]:
        return 0
    mask = a[:m] != b[:m]
    k = int(mask.argmax())
    return k if mask[k] else m


def candidates(records):
    # Prefix matching is independent of policy. Keep only observations which
    # could be eligible in at least one of the four sensitivity checks.
    ready = []
    horizon = max(v[1] for v in SCENARIOS) * 1000
    small = min(v[2] for v in SCENARIOS) // BLOCK
    for i, x in enumerate(records):
        ready = [j for j in ready if x.start - records[j].end <= horizon]
        edges = []
        if x.blocks.size >= small:
            for j in reversed(ready):
                prev = records[j]
                elapsed = x.start - prev.end
                if elapsed <= 0:
                    continue
                n = shared(x.blocks, prev.blocks)
                if n >= small:
                    edges.append((j, elapsed, n))
            ready.append(i)
        yield edges


def replay_scope(records):
    # Start from a stable ordering within each (session, provider, model).
    records = sorted(records, key=lambda e: e.start)
    n = len(records)
    stats = {key: Counter() for key, _, _ in SCENARIOS}
    allowed = {key: [False] * n for key, _, _ in SCENARIOS}
    for i, (x, edges) in enumerate(zip(records, candidates(records), strict=True)):
        for key, ttl, minimum in SCENARIOS:
            f = stats[key]
            p = x.blocks.size * BLOCK
            f["input"] += p
            f["requests"] += 1
            if p < minimum:
                continue
            f["eligible"] += 1
            # A hit is possible under Default iff that entire older request
            # (or a longer prefix) became available. Wait writes every time
            # there is any recent overlap, irrespective of earlier admissions.
            best = delayed = 0
            for j, gap, m in edges:
                if gap <= ttl * 1000 and m * BLOCK >= minimum:
                    best = max(best, m * BLOCK)
                    if allowed[key][j]:
                        delayed = max(delayed, m * BLOCK)
            allowed[key][i] = best > 0
            assert 0 <= delayed <= best <= p
            f["default_r"] += best
            f["default_w"] += p - best
            f["last_r"] += best
            f["last_w"] += 0 if i == n - 1 else p - best
            f["wait_r"] += delayed
            f["wait_w"] += p - delayed if best else 0
    return stats


def band(n):
    return "1" if n == 1 else ("2-4" if n <= 4 else ("5-19" if n <= 19 else "20+"))


def price(f, m):
    r, w = f[m + "_r"], f[m + "_w"]
    assert min(r, w) >= 0 and r + w <= f["input"]
    return 20 * f["input"] - 19 * r + 5 * w


def session(records):
    routes = defaultdict(list)
    for x in records:
        routes[x.route].append(x)
    allstats = {key: Counter() for key, _, _ in SCENARIOS}
    for rows in routes.values():
        for key, counters in replay_scope(rows).items():
            allstats[key].update(counters)
    for k, f in allstats.items():
        f["sessions"] = 1
        f["routes"] = len(routes)
        f["no_eligible"] = int(not f["eligible"])
        assert f["requests"] == len(records)
        assert f["default_r"] == f["last_r"] and f["last_w"] <= f["default_w"]
        for m in METHODS:
            f[m + "_cost20"] = price(f, m)
        for m, base in [
            ("default", "cold"),
            ("wait", "cold"),
            ("last", "cold"),
            ("wait", "default"),
            ("last", "default"),
        ]:
            diff = f[m + "_cost20"] - f[base + "_cost20"]
            bucket = "less" if diff < 0 else ("same" if diff == 0 else "more")
            f[m + "_vs_" + base + "_" + bucket] = 1
    return allstats


def file_stats(root, name):
    d = LOCK["files"][name]
    assert verify(root / name, d)
    totals = defaultdict(Counter)
    for rows in events(root / name, d["raw"]):
        for k, f in session(rows).items():
            totals[k].update(f)
            if k == "main":
                totals["sessions_" + band(len(rows))].update(f)
    assert totals["main"]["sessions"] == d["raw"]["lines"]
    return {k: dict(v) for k, v in totals.items()}


def freeze():
    for line in (ROOT / "plan.sha256").read_text().splitlines():
        digest, path = line.split("  ")
        assert sha256((ROOT.parent / path).read_bytes()).hexdigest() == digest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--index", type=int, help="One file by zero-based index")
    p.add_argument("--part", type=int, default=0)
    p.add_argument("--parts", type=int, default=1)
    p.add_argument(
        "--wait",
        action="store_true",
        help="Wait for all compressed files to be fetched separately",
    )
    args = p.parse_args()
    assert 0 <= args.part < args.parts and args.parts <= 8
    freeze()
    args.output.mkdir(exist_ok=True, parents=True)
    for i, name in enumerate(sorted(LOCK["files"])):
        if args.index is not None and i != args.index:
            continue
        if i % args.parts != args.part:
            continue
        out = args.output / f"file-{i:03d}.json"
        if out.exists():
            continue
        if args.wait:
            import time

            for _ in range(150):
                if (args.directory / name).exists():
                    break
                time.sleep(2)
        data = file_stats(args.directory, name)
        with out.open("x", encoding="utf8") as f:
            f.write(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")
        print(i, name, "checked", flush=True)


if __name__ == "__main__":
    main()
