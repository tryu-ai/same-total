"""Second implementation. Full JSON decoder, end-time cache and explicit renewal.
This script imports no replay code. The four files were chosen by calendar position
and uncompressed size to permit plain JSON decoding in memory.
"""

from collections import Counter
from compression import zstd
from hashlib import sha256
from pathlib import Path
import json
import argparse

ROOT = Path(__file__).resolve().parents[1] / "study"
INPUTS = json.loads((ROOT / "sources.json").read_text())["files"]
CHECK = (0, 56, 58, 111)
NAMES = ["cold", "default", "wait", "last"]
SCENARIOS = {
    "main": (300000, 256),
    "short": (60000, 256),
    "long": (900000, 256),
    "high": (300000, 512),
}


def match(x, y):
    # Binary search using Python list equality, independent of NumPy.
    lo = 0
    hi = min(len(x), len(y)) + 1
    while hi > lo + 1:
        m = (hi + lo) // 2
        if x[:m] == y[:m]:
            lo = m
        else:
            hi = m
    return lo


def estimate(requests, span, threshold):
    fee = Counter()
    timeline = sorted(requests, key=lambda r: r["start_ms"])
    histories = {k: [] for k in NAMES}
    receipts = []
    for n, r in enumerate(timeline):
        x, y = r["start_ms"], r["end_ms"]
        key = (r["model"], r["provider"])
        data = r["block_ids"]
        length = len(data)
        fee["requests"] += 1
        fee["input"] += 16 * length
        active = length >= threshold
        fee["eligible"] += active
        final = not any((z["model"], z["provider"]) == key for z in timeline[n + 1 :])
        seen = active and any(
            k == key and 0 < x - t <= span and data[:threshold] == p[:threshold]
            for k, t, p in receipts
        )
        for label in NAMES:
            if active:
                h = histories[label]
                h[:] = [(k, t, p) for k, t, p in h if t >= x - span]
                hits = [match(data, p) for k, t, p in h if k == key and t < x]
                read = max([0, *hits])
                if read < threshold:
                    read = 0
                allow = {
                    "cold": False,
                    "default": True,
                    "last": not final,
                    "wait": seen,
                }[label]
                write = length - read if allow else 0
                if read + write:
                    h.append((key, y, data[: read + write]))
            else:
                read = write = 0
            normal = length - write - read
            fee[label + "_cost20"] += 16 * (read + 25 * write + 20 * normal)
            if label != "cold":
                fee[label + "_r"] += read * 16
                fee[label + "_w"] += write * 16
        if active:
            receipts.append((key, y, data))
    for a, b in (
        ("default", "cold"),
        ("last", "cold"),
        ("wait", "cold"),
        ("wait", "default"),
        ("last", "default"),
    ):
        v, w = fee[a + "_cost20"], fee[b + "_cost20"]
        suffix = "less" if v < w else ("more" if v > w else "same")
        fee[a + "_vs_" + b + "_" + suffix] = 1
    fee["no_eligible"] = int(fee["eligible"] == 0)
    fee["routes"] = len({(v["model"], v["provider"]) for v in requests})
    fee["sessions"] = 1
    return fee


def summarize(path):
    data = {
        k: Counter()
        for k in list(SCENARIOS)
        + ["sessions_" + b for b in ("1", "2-4", "5-19", "20+")]
    }
    digest = sha256()
    with zstd.open(path, "rb") as src:
        for line in src:
            digest.update(line)
            q = json.loads(line)["requests"]
            band = ["1", "2-4", "5-19", "20+"][sum(len(q) >= i for i in (2, 5, 20))]
            for k, args in SCENARIOS.items():
                v = estimate(q, *args)
                data[k].update(v)
                if k == "main":
                    data["sessions_" + band].update(v)
    return data, digest.hexdigest()


def check(root, results):
    counts = Counter()
    for i in CHECK:
        key = sorted(INPUTS)[i]
        cfg = INPUTS[key]
        file = root / key
        assert sha256(file.read_bytes()).hexdigest() == cfg["sha256"]
        actual, raw = summarize(file)
        assert raw == cfg["raw"]["sha256"]
        want = json.loads((results / f"file-{i:03d}.json").read_text())
        for k, f in actual.items():
            assert f == Counter(want.get(k, {})), (k, i)
        counts.update(actual["main"])
        print(
            f"verified file {i} for all horizons, thresholds, scopes and fees",
            flush=True,
        )
    print(
        "Complete-file check",
        counts["sessions"],
        "sessions",
        counts["requests"],
        "requests",
    )


def boundary():
    def row(t, n, route=0):
        return dict(
            start_ms=t,
            end_ms=t + 3,
            block_ids=list(range(n)),
            model=route,
            provider="A",
        )

    a, b = SCENARIOS["main"]
    for gap, read in [(-1, 0), (0, 0), (1, 4096), (300000, 4096), (300001, 0)]:
        f = estimate([row(0, 256), row(gap + 3, 257)], a, b)
        assert f["default_r"] == read
    assert estimate([row(0, 255), row(30, 400)], a, b)["default_r"] == 0
    assert estimate([row(0, 256), row(30, 400, 1)], a, b)["default_r"] == 0
    f = estimate([row(0, 256), row(250000, 256), row(500000, 257)], a, b)
    assert f["default_r"] == 8192 and f["wait_r"] == 4096 and f["last_w"] == 4096
    altered = row(1, 400)
    altered["block_ids"][33] = 44
    assert match(row(1, 400)["block_ids"], altered["block_ids"]) == 33
    print("Boundary, overlap, route and refresh tests passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("compressed", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    boundary()
    check(args.compressed, args.results)
