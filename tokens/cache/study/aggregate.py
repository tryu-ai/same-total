"""Turn per-file counters into fixed aggregates. No IDs or session rows in the report."""

from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import json

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "sources.json").read_text())
VARIATIONS = ("main", "short", "long", "high")
BINS = ("sessions_1", "sessions_2-4", "sessions_5-19", "sessions_20+")
CONTRASTS = (
    "default_vs_cold",
    "wait_vs_cold",
    "last_vs_cold",
    "wait_vs_default",
    "last_vs_default",
)
SLOTS = ("less", "same", "more")
FIELDS = {"requests", "sessions", "routes", "eligible", "input", "no_eligible"}
FIELDS.update(f"{m}_cost20" for m in ("cold", "default", "wait", "last"))
FIELDS.update(f"{m}_{z}" for m in ("default", "wait", "last") for z in ("w", "r"))
FIELDS.update(f"{c}_{s}" for c in CONTRASTS for s in SLOTS)


def validate(c):
    assert set(c) <= FIELDS
    assert all(type(x) is int and x >= 0 for x in c.values())
    assert c["no_eligible"] <= c["sessions"] <= c["routes"] <= c["requests"]
    assert c["eligible"] <= c["requests"]
    assert c["input"] % 16 == 0
    assert c["cold_cost20"] == 20 * c["input"]
    for m in ("default", "wait", "last"):
        r, w = c[m + "_r"], c[m + "_w"]
        assert r % 16 == w % 16 == 0 and r + w <= c["input"]
        assert c[m + "_cost20"] == 20 * (c["input"] - r - w) + r + 25 * w
    assert c["wait_r"] <= c["default_r"] == c["last_r"]
    assert c["default_w"] >= c["last_w"]
    assert c["last_vs_default_more"] == 0
    for contrast in CONTRASTS:
        assert sum(c[contrast + "_" + s] for s in SLOTS) == c["sessions"]
    return {k: c[k] for k in sorted(FIELDS)}


def collect(path):
    for row in (HERE / "plan.sha256").read_text().splitlines():
        digest, rel = row.split("  ")
        assert sha256((HERE.parent / rel).read_bytes()).hexdigest() == digest
    names = sorted(LOCK["files"])
    assert len(names) == len(list(path.glob("file-*.json"))) == 119
    by = defaultdict(Counter)
    weeks = defaultdict(Counter)
    for i, name in enumerate(names):
        d = json.loads((path / f"file-{i:03d}.json").read_text())
        assert set(VARIATIONS) <= d.keys() <= set(VARIATIONS + BINS)
        n = LOCK["files"][name]["raw"]["lines"]
        for k, c in d.items():
            row = Counter(c)
            validate(row)
            if k in VARIATIONS:
                assert row["sessions"] == n
                for m in ("requests", "input", "routes"):
                    assert c[m] == d["main"][m]
            by[k].update(row)
        assert sum((Counter(d.get(k, {})) for k in BINS), Counter()) == Counter(
            d["main"]
        )
        week = name.split("/")[0]
        weeks[week].update(d["main"])
    assert len(weeks) == 16
    assert sum(weeks.values(), Counter()) == by["main"]
    assert sum((by[k] for k in BINS), Counter()) == by["main"]
    assert by["main"]["sessions"] == 12002 and by["main"]["requests"] == 1186582
    assert by["main"]["default_r"] >= by["short"]["default_r"]
    assert by["long"]["default_r"] >= by["main"]["default_r"] >= by["high"]["default_r"]
    return dict(
        week={k: validate(v) for k, v in weeks.items()},
        size={k.removeprefix("sessions_"): validate(by[k]) for k in BINS},
        settings={k: validate(by[k]) for k in VARIATIONS},
        files=len(names),
        dropped=0,
        block_tokens=16,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("counters", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    result = collect(args.counters)
    target = HERE / "results.json"
    contents = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.write:
        target.write_text(contents)
    assert contents == target.read_text()
    print("Verified 119 files, 16 releases, four size groups and four settings.")
    for k, v in {**result["settings"], **result["size"]}.items():
        print(k, v["sessions"], v["requests"], v["input"], end=" ")
        if v["input"]:
            print(
                "changes vs default",
                *[
                    round(100 * (v[m + "_cost20"] / v["default_cost20"] - 1), 4)
                    for m in ("wait", "last")
                ],
                end="",
            )
        print()
