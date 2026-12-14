"""Local, strict converter for paired text-only attempts. Python 3.11+, no dependencies."""

from __future__ import annotations
import argparse
import csv
import io
import json
from pathlib import Path
import sys

HEADER = "run,task,attempt,elapsed_ms,input,cached,output,thinking,ok"
RUNS = ("before", "after")
CAP = 2_000_000
LIMITS = (
    (1, 99_999_999),
    (1, 1000),
    (0, 86_400_000),
    (1, CAP),
    (0, CAP),
    (0, CAP),
    (0, CAP),
    (0, 1),
)
FIELDS = {
    "usage": (
        "total_input_tokens",
        "total_cached_tokens",
        "total_output_tokens",
        "total_thought_tokens",
        "total_tool_use_tokens",
        "total_tokens",
    ),
    "usageMetadata": (
        "promptTokenCount",
        "cachedContentTokenCount",
        "candidatesTokenCount",
        "thoughtsTokenCount",
        "toolUsePromptTokenCount",
        "totalTokenCount",
    ),
}
BASE = {"run", "task", "attempt", "elapsed_ms", "ok"}


def strict_object(items):
    if len(set(k for k, _ in items)) != len(items):
        raise ValueError("Repeated key")
    return dict(items)


def convert(record):
    if type(record) is not dict:
        raise ValueError("Object expected")
    api = next((k for k in FIELDS if set(record) == BASE | {k}), None)
    if not api:
        raise ValueError("Use an allowlisted envelope only")
    u = record[api]
    if type(u) is not dict or set(u) != set(FIELDS[api]):
        raise ValueError("Expected exactly six usage numbers")
    a, c, b, t, tool, total = (u[k] for k in FIELDS[api])
    if not all(type(v) is int for v in u.values()) or tool or a + b + t != total:
        raise ValueError("Non-integer, tools or unreconciled tokens")
    return [
        record["run"],
        record["task"],
        record["attempt"],
        record["elapsed_ms"],
        a,
        c,
        b,
        t,
        record["ok"],
    ]


def validate(rows):
    if not 2 <= len(rows) <= 100_000:
        raise ValueError("Need 2 to 100000 attempts")
    ledger = {s: {} for s in RUNS}
    for row in rows:
        side, task, attempt, ms, a, c, b, t, ok = row
        if side not in RUNS or any(
            type(x) is not int or not lo <= x <= hi
            for x, (lo, hi) in zip(row[1:], LIMITS)
        ):
            raise ValueError("Out of range")
        if c > a or (ok and b == 0):
            raise ValueError("Check hits and accepted output")
        chain = ledger[side].setdefault(task, [])
        if attempt != len(chain) + 1 or (
            chain and (chain[-1][-1] or chain[-1][3] > ms)
        ):
            raise ValueError("Invalid retry order or attempt after success")
        chain.append(row)
    if ledger["before"].keys() != ledger["after"].keys():
        raise ValueError("Different task sets")
    return ledger


def cost10(row):
    a, c, b, t = row[4:8]
    return 40 * (a - c) + 2 * c + 200 * (b + t)


def score(rows, deadline_ms):
    if type(deadline_ms) is not int or not 1 <= deadline_ms <= 86_400_000:
        raise ValueError("Deadline out of range")
    ledger = validate(rows)
    result = {
        "deadline_ms": deadline_ms,
        "currency": "USD",
        "price_basis": "Gemini 4 Argon/Carbon Standard, 2026-12-14",
        "cost_scale": 10_000_000,
    }
    hits = {}
    for side, tasks in ledger.items():
        attempts = [row for chain in tasks.values() for row in chain]
        wins = {n: seq[-1][3] for n, seq in tasks.items() if seq[-1][-1]}
        hits[side] = {n for n, ms in wins.items() if ms <= deadline_ms}
        result[side] = dict(
            tasks=len(tasks),
            attempts=len(attempts),
            total_units=sum(map(cost10, attempts)),
            thinking_units=sum(200 * r[7] for r in attempts),
            accepted=len(wins),
            delivered=len(hits[side]),
        )
    old, new = (result[k] for k in RUNS)
    result["before_only"] = len(hits["before"] - hits["after"])
    result["after_only"] = len(hits["after"] - hits["before"])
    result["both"] = len(hits["before"] & hits["after"])
    result["neither"] = old["tasks"] - len(hits["before"] | hits["after"])
    result["after_needed_to_match_unit_cost"] = (
        (new["total_units"] * old["delivered"] + old["total_units"] - 1)
        // old["total_units"]
        if old["delivered"]
        else None
    )
    return result


def dump(rows):
    validate(rows)
    out = io.StringIO()
    out.write(HEADER + "\n")
    csv.writer(out, lineterminator="\n").writerows(rows)
    value = out.getvalue()
    if len(value) > 4_000_000:
        raise ValueError("CSV larger than 4 MB")
    return value


def read(path):
    with path.open("rb") as f:
        blob = f.read(40_000_001)
    if len(blob) > 40_000_000:
        raise ValueError("Too large")
    rows = []
    for data in blob.decode("utf-8-sig").splitlines():
        if len(data) > 4096 or len(rows) >= 100_000:
            raise ValueError("Row or file too large")
        rows.append(convert(json.loads(data, object_pairs_hook=strict_object)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path, help="One allowlisted object per line")
    parser.add_argument(
        "--deadline-ms", type=int, help="Output paired aggregate JSON instead of CSV"
    )
    args = parser.parse_args()
    try:
        rows = read(args.records)
        rendered = dump(rows)
        if args.deadline_ms is not None:
            rendered = json.dumps(score(rows, args.deadline_ms), indent=2) + "\n"
    except (OSError, ValueError, KeyError, RecursionError, TypeError):
        print(
            "Rejected input. Check local metadata, limits, order and pairing. No rows exported.",
            file=sys.stderr,
        )
        return 2
    sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
