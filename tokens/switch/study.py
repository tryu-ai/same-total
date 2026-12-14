"""Rebuild ten numeric observations from pinned public files. No model calls."""

from datetime import datetime
from decimal import Decimal
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SRC = json.loads((HERE / "source.json").read_text())
DIGITS = frozenset(range(1, 10))
GROUPS = (
    [tuple(row * 9 + j for j in range(9)) for row in range(9)]
    + [tuple(i * 9 + col for i in range(9)) for col in range(9)]
    + [
        tuple(i * 9 + j for i in range(row, row + 3) for j in range(col, col + 3))
        for row in range(0, 9, 3)
        for col in range(0, 9, 3)
    ]
)
EDGES = [set().union(*(g for g in GROUPS if i in g)) - {i} for i in range(81)]


def check(test):
    if not test:
        raise ValueError("Failed source or calculation check")


def solve(board):
    """Enumerate legal fills, choosing the smallest remaining domain."""
    choices = [
        (DIGITS - {board[j] for j in EDGES[i]}, i) for i in range(81) if not board[i]
    ]
    if not choices:
        if all({board[j] for j in g} == DIGITS for g in GROUPS):
            yield list(board)
        return
    opts, i = min(choices, key=lambda x: len(x[0]))
    for n in sorted(opts):
        board[i] = n
        yield from solve(board)
    board[i] = 0


def read(raw, fetch, name):
    file = raw / name
    if fetch and not file.is_file():
        url = (
            f"https://raw.githubusercontent.com/{SRC['name']}/{SRC['revision']}/{name}"
        )
        with urlopen(url, timeout=45) as download:
            blob = download.read(100_000)
        check(hashlib.sha256(blob).hexdigest() == SRC["files"][name])
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as out:
            out.write(blob)
    blob = file.read_bytes()
    check(hashlib.sha256(blob).hexdigest() == SRC["files"][name])
    return blob


def observe(raw, fetch=False):
    check((HERE / "LICENSE-source").read_bytes() == read(raw, fetch, "LICENSE"))
    p = json.loads(read(raw, fetch, "puzzle.json"))
    check(len(p["puzzle"]) == 81 and sum(x != 0 for x in p["puzzle"]) == 24)
    check(list(solve(p["puzzle"][:])) == [p["solution"]])
    rows = []
    for group, model in zip(("before", "after"), ("argon", "carbon")):
        for n in range(1, 6):
            name = f"results/run-gemini-4-{model}-high-{n}.json"
            rec = json.loads(read(raw, fetch, name), parse_float=Decimal)
            check(rec["model"] == "gemini-4-" + model and rec["run"] == n)
            check(rec["level"] == "high" and rec["status"] == "completed")
            check(rec["api"] == "interactions (background)")
            check(rec["submitted_utc"].startswith("2026-11-10T"))
            check(re.fullmatch(r"ANSWER\s+(?:[1-9]{9}\s+){9}END\s*", rec["text"]))
            solution = [int(x) for x in rec["text"] if x.isdigit()]
            check(solution == p["solution"] == rec["answer"] and rec["correct"])
            check(all({solution[i] for i in g} == DIGITS for g in GROUPS))
            check(all(x in (0, y) for x, y in zip(p["puzzle"], solution)))
            u = rec["usage"]
            check(u["total_cached_tokens"] == u["total_tool_use_tokens"] == 0)
            a, b, t = [u[f"total_{k}_tokens"] for k in ("input", "output", "thought")]
            check(a + b + t == u["total_tokens"] and b == 94)
            check(u["input_tokens_by_modality"] == [{"modality": "text", "tokens": a}])
            check(u["output_tokens_by_modality"] == [{"modality": "text", "tokens": b}])
            cost = 4 * a + 20 * (b + t)  # December Standard, microdollars
            check(
                abs(Decimal(cost) / 2_000_000 - rec["cost_usd"]) <= Decimal("0.000005")
            )
            update = rec["seconds_to_server_updated"]
            delta = datetime.fromisoformat(
                rec["server_updated"]
            ) - datetime.fromisoformat(rec["submitted_utc"])
            check(0 <= Decimal(int(delta.total_seconds())) - update <= 1)
            check(0 < update <= rec["seconds"])
            rows.append(
                dict(
                    run=group,
                    task=n,
                    update_ms=int(update * 1000),
                    elapsed_ms=int(rec["seconds"] * 1000),
                    input=a,
                    output=b,
                    thinking=t,
                    ok=1,
                    usd_micros=cost,
                )
            )
    return rows


def sweep(rows):
    """Display every whole second in the stated window. Descriptive only."""
    cuts = []
    for sec in range(1, 901):
        score = [
            sum(r["ok"] for r in rows if r["run"] == side and r[k] <= sec * 1000)
            for k in ("update_ms", "elapsed_ms")
            for side in ("before", "after")
        ]
        if cuts and cuts[-1]["counts"] == score:
            cuts[-1]["to"] = sec
        else:
            cuts.append(dict(start=sec, to=sec, counts=score))
    return cuts


def make(rows):
    totals = {
        s: {
            k: sum(r[k] for r in rows if r["run"] == s)
            for k in ("input", "output", "thinking", "usd_micros")
        }
        for s in ("before", "after")
    }
    return dict(data=rows, totals=totals, sweep=sweep(rows))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "raw", type=Path, help="Directory for the pinned files outside this repository"
    )
    cli.add_argument(
        "--fetch", action="store_true", help="Download missing public source files"
    )
    cli.add_argument(
        "--write", action="store_true", help="Update the numeric observations"
    )
    args = cli.parse_args()
    result = make(observe(args.raw, args.fetch))
    target = HERE / "observed.json"
    if args.write:
        target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    check(result == json.loads(target.read_text()))
    print(result["totals"])
    for interval in result["sweep"]:
        print(interval)
