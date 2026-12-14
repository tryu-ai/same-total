"""Reduce two count columns to three rows. No requests to an API."""

import argparse
import csv
from contextlib import nullcontext
from pathlib import Path
import re
import sys

RAW = ("prompt_tokens", "completion_tokens")
COLUMNS = ("band", "calls", *RAW)
BANDS = ("1-128000", "128001-256000", "256001-1000000")
TOKEN = re.compile(r"(?:0|[1-9][0-9]{0,6})")
LIMIT = 1_000_000_000
MAX_COMPLETION = 1_000_000


class BadRecord(ValueError):
    """Reports an index, never the contents of a private row."""


def aggregate(lines):
    totals = [[0, 0, 0] for _ in BANDS]
    start = False
    count = 0
    for rowno, raw in enumerate(lines, 1):
        if rowno == 1:
            raw = raw.removeprefix("\ufeff")
        if not raw.strip(" \t\r\n"):
            continue
        if len(raw) > 128:
            raise BadRecord(f"Record too wide at line {rowno}")
        fields = tuple(x.strip(" \t\r\n") for x in raw.split(","))
        if not start:
            if fields != RAW:
                raise BadRecord("Expected prompt_tokens,completion_tokens only")
            start = True
            continue
        if len(fields) != 2 or not all(TOKEN.fullmatch(s) for s in fields):
            raise BadRecord(f"Expected two unsigned integers at line {rowno}")
        p, o = map(int, fields)
        if not (1 <= p <= 1_000_000 and o <= MAX_COMPLETION):
            raise BadRecord(f"Outside arithmetic limits at line {rowno}")
        count += 1
        if count > LIMIT:
            raise BadRecord("Too many requests for one summary")
        bucket = totals[0 if p <= 128_000 else 1 if p <= 256_000 else 2]
        for j, x in enumerate((1, p, o)):
            bucket[j] += x
    if not count:
        raise BadRecord("No usable rows")
    return totals


def emit(totals, dest):
    out = csv.writer(dest, lineterminator="\n")
    out.writerow(COLUMNS)
    for band, values in zip(BANDS, totals, strict=True):
        out.writerow([band, *values])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("counts", help="Local two-column CSV path, or - for stdin")
    args = ap.parse_args()
    try:
        ctx = (
            nullcontext(sys.stdin)
            if args.counts == "-"
            else Path(args.counts).open(encoding="utf-8-sig")
        )
        with ctx as src:
            result = aggregate(src)
        emit(result, sys.stdout)
    except BadRecord as error:
        ap.error(str(error))
    except (OSError, UnicodeError):
        ap.error("Cannot read the local UTF-8 count file")
