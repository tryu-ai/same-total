"""Prepare two aggregate rows from complete assignments. Offline, standard library only.

Input file columns: unit,arm,sales,refunds,variable_costs,fees
One locally coded randomization unit per line, never individual orders.
Money in currency units with a decimal point. No identifying information needed.
"""

import argparse
from decimal import Decimal, localcontext
from pathlib import Path
import re
import sys

HEADER = "unit,arm,sales,refunds,variable_costs,fees"
SAFE_KEY = re.compile(r"^[A-Za-z0-9_-]{1,48}$")
AMOUNT = re.compile(r"^[0-9]{1,10}(?:\.[0-9]{1,2})?$")


class Invalid(ValueError):
    """Message includes no data values or paths."""


def cents(raw):
    if not AMOUNT.fullmatch(raw):
        raise Invalid("expected a nonnegative amount with up to two decimals")
    whole, _, fractional = raw.partition(".")
    v = 100 * int(whole) + int(fractional.ljust(2, "0"))
    if v > 100_000_000_000:
        raise Invalid("amount above supported limit")
    return v


def fold(rows):
    it = iter(rows)
    if next(it, "").rstrip("\r\n") != HEADER:
        raise Invalid("expected exact header " + HEADER)
    totals = {"T": [0, 0, 0], "C": [0, 0, 0]}
    seen = set()
    for lineno, row in enumerate(it, 2):
        parts = row.rstrip("\r\n").split(",")
        try:
            if len(parts) != 6:
                raise Invalid("expected six comma-separated fields")
            unit, arm, *raw = parts
            if not SAFE_KEY.fullmatch(unit) or unit in seen:
                raise Invalid("invalid or repeated unit, including across groups")
            if arm not in totals:
                raise Invalid("unknown group, expected T or C")
            gross, refunds, variable, fees = map(cents, raw)
            if refunds > gross:
                raise Invalid("refunds exceed assigned sales")
            net = gross - refunds - variable - fees
            seen.add(unit)
            m = totals[arm]
            m[0] += 1
            m[1] += net
            m[2] += net**2
            if m[0] > 100_000_000:
                raise Invalid("too many units")
        except Invalid as err:
            raise Invalid(f"line {lineno} — {err}") from None
    out = []
    with localcontext() as ctx:
        ctx.prec = 48
        for arm, (n, s, ss) in totals.items():
            if n < 2:
                raise Invalid("both groups require at least two units")
            sd = (Decimal(n * ss - s * s) / (n * (n - 1))).sqrt() / 100
            if abs(s) > 100_000_000_000 or sd > 10_000_000:
                raise Invalid("aggregate exceeds worksheet limits")
            out.append((arm, n, f"{Decimal(s) / 100:.2f}", f"{sd:.6f}"))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    opt = parser.parse_args()
    try:
        with opt.file.open(encoding="utf-8-sig", newline="") as handle:
            summary = fold(handle)
    except Invalid as err:
        print(f"Stopped — {err}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError):
        print("Stopped — could not read a UTF-8 file.", file=sys.stderr)
        return 2
    print("arm,assigned,sum_net,sample_sd")
    for row in summary:
        print(*row, sep=",")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
