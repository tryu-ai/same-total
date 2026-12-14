"""Aggregate only files already on this machine. Python 3.11+, standard library.

    python3 prep.py calls earlier.csv later.csv > four.csv
    python3 prep.py copilot 2026-10-05 report.ndjson > four.csv

No API calls. No identifier or source filename in output or validation errors.
"""

from __future__ import annotations

import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import sys

SCALE = 10**12
LIMIT = 10**12
MAX_BYTES = 512 * 1024 * 1024
MAX_RECORD = 8 * 1024 * 1024
MAX_ROWS = 2_000_000
TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
WHOLE = re.compile(r"(?:[1-9][0-9]{0,12}|0)")
NUM = re.compile(r"(?:[1-9][0-9]{0,12}|0)(?:\.[0-9]{1,12})?")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
GROUPS = ("first", "second", "both_first", "both_second")
HEADER = "measure,group,accounts,units,amount"
USAGE = __doc__.strip().splitlines()[2:4]


class Bad(ValueError):
    pass


def need(ok, msg):
    if not ok:
        raise Bad(msg)


def amount(n):
    need(type(n) in (Decimal, int), "Amount must be a number.")
    v = Decimal(n)
    need(
        v.is_finite() and 0 <= v <= LIMIT and v.as_tuple().exponent >= -12,
        "Use nonnegative amounts up to 1e12 and 12 decimal places.",
    )
    return int(v * SCALE)


def fmt(n):
    return f"{n // SCALE}.{n % SCALE:012d}".rstrip("0").rstrip(".")


def records(files):
    lines = size = 0
    for arg in files:
        p = Path(arg)
        need(p.is_file(), "Select regular files already on disk.")
        with p.open("rb") as f:
            rows = 0
            while True:
                raw = f.readline(MAX_RECORD + 1)
                if not raw:
                    break
                size += len(raw)
                need(
                    size <= MAX_BYTES and len(raw) <= MAX_RECORD,
                    "Combined input over 512 MiB or one line over 8 MiB.",
                )
                s = raw.decode("utf-8")
                if rows == 0:
                    s = s.removeprefix("\ufeff")
                line = s.removesuffix("\n").removesuffix("\r")
                need(line.strip(), "Blank record.")
                rows += 1
                lines += 1
                need(lines <= MAX_ROWS, "Combined row limit exceeded.")
                yield rows, line
            need(rows, "Empty file.")


def calls(filename):
    group = {}
    for idx, line in records([filename]):
        if idx == 1:
            need(line == "tag,calls,amount", "Use the exact tag,calls,amount header.")
            continue
        parts = line.split(",")
        need(len(parts) == 3, "One anonymous tag, call count and amount per row.")
        tag, cost_units, cost = parts
        need(
            TAG.fullmatch(tag),
            "Use only stable short, opaque alphanumeric tags, hyphens and underscores.",
        )
        need(
            tag not in group,
            "Repeated tag. Aggregate to one row per account and week first.",
        )
        need(
            WHOLE.fullmatch(cost_units) and 1 <= int(cost_units) <= LIMIT,
            "Positive whole call counts required.",
        )
        need(
            NUM.fullmatch(cost),
            "Use decimal points, no currency symbols or thousands separators.",
        )
        group[tag] = (int(cost_units), amount(Decimal(cost)))
    need(group, "No call records.")
    return group


def date(text):
    need(type(text) is str and DAY.fullmatch(text), "Expected a YYYY-MM-DD date.")
    return datetime.date.fromisoformat(text)


def pairs(data):
    d = {}
    for k, v in data:
        need(k not in d, "Repeated JSON key.")
        d[k] = v
    return d


def invalid_number(_):
    raise Bad("Invalid JSON number.")


def scope_id(k):
    need(
        type(k) in (int, str) and TAG.fullmatch(str(k)),
        "Missing or invalid reporting scope.",
    )
    return str(k)


def copilot(first, files):
    """Per-user daily report rows. Units count reported account-days only."""
    start = date(first)
    days = set()
    seen = set()
    scope = None
    groups = [{}, {}]
    window = None
    for _, line in records(files):
        item = json.loads(
            line,
            parse_float=Decimal,
            object_pairs_hook=pairs,
            parse_constant=invalid_number,
        )
        need(
            type(item) is dict
            and all(
                k in item
                for k in ("enterprise_id", "user_id", "day", "ai_credits_used")
            ),
            "Expected per-user daily NDJSON with enterprise_id, user_id, day and ai_credits_used. Include all shards.",
        )
        need(
            not any(
                k in item
                for k in ("day_totals", "download_links", "team_id", "repository_id")
            ),
            "Do not use aggregate, link, team or repository files.",
        )
        which = (
            scope_id(item["enterprise_id"]),
            scope_id(item["organization_id"])
            if item.get("organization_id") is not None
            else None,
        )
        if scope is None:
            scope = which
        need(
            which == scope,
            "Use a single enterprise or organization. Never add reports from multiple scopes.",
        )
        event = date(item["day"])
        if "report_start_day" in item or "report_end_day" in item:
            a, b = date(item.get("report_start_day")), date(item.get("report_end_day"))
            need((b - a).days == 27 and a <= event <= b, "Invalid 28-day window.")
            boundary = (a, b)
        else:
            boundary = ()
        if window is None:
            window = boundary
        need(
            window == boundary,
            "Use one 28-day report, or daily files for exactly 14 days.",
        )
        uid = item["user_id"]
        need(
            type(uid) is int and 0 < uid <= 2**63 - 1, "Use a positive numeric user_id."
        )
        cost = amount(item["ai_credits_used"])
        key = (event, uid)
        need(key not in seen, "Repeated user-day. Check for overlapping exports.")
        seen.add(key)
        offset = (event - start).days
        if not 0 <= offset < 14:
            need(boundary, "Daily inputs must fall in the requested fourteen days.")
            continue
        days.add(offset)
        book = groups[offset // 7]
        n, total = book.get(uid, (0, 0))
        book[uid] = (n + 1, total + cost)
    need(
        len(days) == 14,
        "One or more requested days have no user rows. Confirm export completeness.",
    )
    return groups


def summary(measure, x, y):
    both = x.keys() & y.keys()
    out = [HEADER]
    for name, group, keys in zip(
        GROUPS, (x, y, x, y), (x.keys(), y.keys(), both, both), strict=True
    ):
        count = sum(group[k][0] for k in keys)
        total = sum(group[k][1] for k in keys)
        need(
            len(keys) <= LIMIT and count <= LIMIT and total <= LIMIT * SCALE,
            "Aggregate too large.",
        )
        out.append(f"{measure},{name},{len(keys)},{count},{fmt(total)}")
    return "\n".join(out) + "\n"


def main(args):
    try:
        if len(args) == 3 and args[0] == "calls":
            out = summary("money", calls(args[1]), calls(args[2]))
        elif len(args) >= 3 and args[0] == "copilot":
            out = summary("credits", *copilot(args[1], args[2:]))
        else:
            raise Bad("\n".join(USAGE))
    except Bad as e:
        print(str(e), file=sys.stderr)
        return 2
    except (ValueError, ArithmeticError, OSError, MemoryError, RecursionError):
        print(
            "Unreadable input. Check UTF-8, date, numeric precision, file access and JSON syntax.",
            file=sys.stderr,
        )
        return 2
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
