"""Compare two local projections of input and cached counts. No API or packages needed."""

from __future__ import annotations

import argparse
from itertools import zip_longest
import json
from pathlib import Path
import re
import sys

FLOOR = 4096
MAX = 2_000_000
PER_FILE = 200_000
MAX_BYTES = 4_000_000
ROW = re.compile(rb"([1-9][0-9]{0,6}),(0|[1-9][0-9]{0,6})")


def records(path):
    """Only accept an exact two-column, integer-only CSV projection."""
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Size limit")
    raw = raw.removeprefix(b"\xef\xbb\xbf").replace(b"\r\n", b"\n").removesuffix(b"\n")
    lines = raw.split(b"\n")
    if not 2 <= len(lines) <= PER_FILE + 1 or lines[0] != b"input,cached":
        raise ValueError("Header or row count")
    for line in lines[1:]:
        m = ROW.fullmatch(line)
        if not m:
            raise ValueError("Expected two counts")
        p, r = map(int, m.groups())
        if p > MAX or r > p or (r and p < FLOOR):
            raise ValueError("Check input and read counts")
        yield p, r


def summarize(on, off=None):
    agg = dict(
        calls=0,
        at_floor=0,
        input=0,
        reads=0,
        write_cap=0,
        off_reads=None if off is None else 0,
    )
    if off is None:
        pairs = ((r, None) for r in on)
    else:
        pairs = zip_longest(on, off)
    for left, right in pairs:
        if (
            not left
            or (off is not None and not right)
            or (right and left[0] != right[0])
        ):
            raise ValueError("Input counts must match in the same order")
        p, r = left
        agg["calls"] += 1
        agg["input"] += p
        agg["reads"] += r
        if p >= FLOOR:
            agg["at_floor"] += 1
            agg["write_cap"] += p - r
        if right:
            agg["off_reads"] += right[1]
    return agg


def project(totals, writes=None):
    """Integer arithmetic in units of 1/20th of one base input token."""
    i, r, cap, s = (totals[k] for k in ("input", "reads", "write_cap", "off_reads"))
    if not (0 < i <= PER_FILE * MAX and 0 <= r <= i and 0 <= cap <= i - r):
        raise ValueError("Invalid input totals")
    if s is not None and (type(s) is not int or not 0 <= s <= i):
        raise ValueError("Read count out of range")
    if writes is not None and (type(writes) is not int or not 0 <= writes <= cap):
        raise ValueError("Write count out of range")
    lo, hi = (0, cap) if writes is None else (writes, writes)
    base = 20 * i - 19 * r
    # If off reads are unknown, bracket the scenario in which they range
    # from zero to all observed reads. A measured second run can exceed r.
    left, right = (0, r) if s is None else (s, s)
    low, high = 5 * lo - 19 * (r - left), 5 * hi - 19 * (r - right)
    if high < 0:
        decision = "on"
    elif low > 0:
        decision = "off"
    elif low == high == 0:
        decision = "equal"
    elif high == 0:
        decision = "on_or_equal"
    elif low == 0:
        decision = "off_or_equal"
    else:
        decision = "depends"
    return {
        **totals,
        "assumed_writes": writes,
        "base20_same_reads": base,
        "on20": [base + 5 * lo, base + 5 * hi],
        "off20": [20 * i - 19 * right, 20 * i - 19 * left],
        "on_minus_off20": [low, high],
        "direction": decision,
        "max_writes_for_no_increase": 19 * (r - s) // 5
        if s is not None and s <= r
        else None,
        "extra_reads_for_strict_saving": (5 * writes // 19 + 1)
        if writes is not None
        else None,
        "scale": 20,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "on", type=Path, help="Write-enabled projection with input,cached header"
    )
    cli.add_argument(
        "--off", type=Path, help="Matched writes-off projection, same row order"
    )
    cli.add_argument(
        "--writes",
        type=int,
        help="Assumed written tokens. Omit to bracket zero to the eligible cap.",
    )
    args = cli.parse_args()
    try:
        totals = summarize(
            records(args.on), records(args.off) if args.off is not None else None
        )
        out = project(totals, args.writes)
    except (OSError, ValueError, TypeError):
        print(
            "Invalid projection. Check the two columns, limits, alignment and assumptions. No output written.",
            file=sys.stderr,
        )
        return 2
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
