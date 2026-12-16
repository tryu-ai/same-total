"""Prepare team readings from disjoint, sanitized usage records, without a network.

Each NDJSON row has exactly pool, team, event and usage. Supply only the
allowlisted usage fields below. One schema per file. Never include raw requests.
"""

import argparse
import csv
import io
import json
from pathlib import Path
import re
import sys
from collections import Counter

ALIAS = re.compile(r"[A-Za-z\u3400-\u9fff][A-Za-z0-9_\u3400-\u9fff-]{0,39}")
RESERVED = {"team", "pool", "tokens", "currency", "meter", "cost", "true", "false", "null"}
LIFETIMES = {
    "responses": ("ttl_30m_tokens", "ttl_12h_tokens", "write30m", "write12h"),
    "messages": ("ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens", "write5m", "write1h"),
}


class Review(Exception):
    pass


def must(condition, hint):
    if not condition:
        raise Review(hint)


def alias(text):
    must(type(text) is str and ALIAS.fullmatch(text) and text.lower() not in RESERVED,
         "use short aliases, starting with a letter or a Han character")
    return text


def scalar(x):
    must(type(x) is int and 0 <= x < 10**18, "expected a nonnegative integer token count")
    return x


def strict(pairs):
    result = dict(pairs)
    must(len(result) == len(pairs), "duplicate field")
    return result


def shape(obj, required, optional=()):
    must(isinstance(obj, dict) and set(required) <= obj.keys() <= set(required) | set(optional),
         "check the schema and keep only the documented fields")


def decode(usage, schema, split):
    base = ["input_tokens", "output_tokens"]
    if schema == "responses":
        shape(usage, base + ["input_tokens_details"], ["total_tokens"])
        detail = usage["input_tokens_details"]
        shape(detail, ["cached_tokens", "cache_write_tokens"], ["cache_write_tokens_details"])
        by_ttl = detail.get("cache_write_tokens_details", {})
        read = scalar(detail["cached_tokens"])
        write = scalar(detail["cache_write_tokens"])
        prompt = scalar(usage["input_tokens"])
        fresh = prompt - read - write
        must(fresh >= 0, "reads plus writes exceed the input total")
        if "total_tokens" in usage:
            must(scalar(usage["total_tokens"]) == prompt + scalar(usage["output_tokens"]),
                 "total_tokens disagrees with input plus output")
    elif schema == "messages":
        shape(usage, base + ["cache_read_input_tokens", "cache_creation_input_tokens"], ["cache_creation"])
        by_ttl = usage.get("cache_creation", {})
        read = scalar(usage["cache_read_input_tokens"])
        write = scalar(usage["cache_creation_input_tokens"])
        fresh = scalar(usage["input_tokens"])
    else:
        raise Review("unknown usage schema")
    values = {"input": fresh, "read": read, "output": scalar(usage["output_tokens"])}
    first, second, short, long = LIFETIMES[schema]
    if by_ttl != {}:
        shape(by_ttl, [first, second])
        a, b = scalar(by_ttl[first]), scalar(by_ttl[second])
        must(a + b == write, "write lifetimes must sum to total writes")
        if split:
            return {**values, short: a, long: b}
    elif split:
        # A known positive subtotal is still informative. Do not turn missing
        # child measurements into zero. No write means both children are zero.
        return {**values, short: None if write else 0, long: None if write else 0}
    return {**values, "write": write}


def outline(file, schema):
    reader = csv.reader(file, strict=True)
    must(next(reader, []) == ["pool", "currency", "meter", "tokens", "cost"], "check the bill header")
    pools = {}
    legal = {"input", "read", "output", "write", *LIFETIMES[schema][2:]}
    for n, row in enumerate(reader, 2):
        must(n <= 5001 and len(row) == 5, "check the number of bill rows and columns")
        pool, _, name, qty, _ = [s.strip() for s in row]
        meters = pools.setdefault(alias(pool), {})
        must(name not in meters and name in legal, "unknown or duplicate meter in bill")
        must(re.fullmatch("[1-9][0-9]{0,17}", qty), "use positive whole billed tokens")
        meters[name] = int(qty)
    must(0 < len(pools) <= 200 and len(set(k.lower() for k in pools)) == len(pools),
         "check pool aliases and count")
    for group in pools.values():
        must(not ("write" in group and set(group).intersection(LIFETIMES[schema][2:])),
             "keep the parent write meter or the two price buckets")
    return pools


def convert(stream, pools, schema):
    ticks, has_split = set(), {}
    totals, known, parts = Counter(), {}, Counter()
    lifetime = set(LIFETIMES[schema][2:])
    for rownum, line in enumerate(stream, 1):
        try:
            must(len(line) < 8192 and rownum <= 500000, "split into smaller local files")
            item = json.loads(line, object_pairs_hook=strict)
            shape(item, ["pool", "event", "team", "usage"])
            pool, team, event = [alias(item[k]) for k in ("pool", "team", "event")]
            must(pool in pools, "unexpected pool")
            key = (pool, team)
            must((pool, event) not in ticks, "repeated event in one pool")
            ticks.add((pool, event))
            group = pools[pool]
            split = bool(lifetime.intersection(group))
            values = decode(item["usage"], schema, split)
            if split and sum(x or 0 for m, x in values.items() if m in lifetime):
                must(has_split.setdefault(key, True), "some write lifetimes are missing within a team")
            if None in values.values():
                u = item["usage"]
                wt = (u["input_tokens_details"]["cache_write_tokens"] if schema == "responses"
                      else u["cache_creation_input_tokens"])
                pieces = {m for m in lifetime if m in group}
                if len(pieces) == 1:
                    # All writes in this pool have one eligible price tier.
                    for m in lifetime:
                        values[m] = wt if m in pieces else 0
                else:
                    must(has_split.setdefault(key, False) is False,
                         "some write lifetimes are missing within a team")
                    totals[key] += wt
            for m, x in values.items():
                must(m in group or x == 0, "a nonzero reading has no matching meter")
                if x is not None:
                    totals[key] += x
                if m not in group:
                    continue
                cell = (pool, team, m)
                old = known.get(cell, 0)
                known[cell] = old + x if old is not None and x is not None else None
            must(totals[key] < 10**18, "split a very large usage pool")
        except Review as e:
            raise Review(f"usage line {rownum} · {e}") from None
        except (ValueError, RecursionError):
            raise Review(f"usage line {rownum} · expected a valid JSON object") from None
    must(ticks, "empty usage file")
    fields = sorted({m for group in pools.values() for m in group})
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["pool", "team", "tokens", *fields])
    for (pool, team), qty in sorted(totals.items()):
        parts[pool] += qty
        writer.writerow([pool, team, qty, *(known.get((pool, team, m)) for m in fields)])
    for pool, group in pools.items():
        names = [t for p, t in totals if p == pool]
        must(len(names) <= 100 and len({s.lower() for s in names}) == len(names),
             "check team count and case")
        delta = parts[pool] - sum(group.values())
        must(delta == 0, f"usage minus billed tokens in a pool = {delta:+}")
        for m, expected in group.items():
            observed = [known[pool, t, m] for t in names]
            subtotal = sum(z for z in observed if z is not None)
            must(subtotal <= expected and (None in observed or subtotal == expected),
                 f"check meter {m} against the invoice")
    must(sum(len(pools[p]) for p, _ in totals) <= 20000 and len(totals) <= 5000,
         "split the usage data into fewer cells")
    return out.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("usage", type=Path)
    p.add_argument("bill", type=Path)
    p.add_argument("--schema", choices=list(LIFETIMES), required=True)
    p.add_argument("--out", type=Path, required=True, help="new CSV file for B")
    args = p.parse_args()
    try:
        for path, cap in ((args.usage, 256000000), (args.bill, 4500000)):
            must(path.is_file() and path.stat().st_size <= cap, "check input files and sizes")
        with args.bill.open("r", encoding="utf-8-sig", newline="") as file:
            pools = outline(file, args.schema)
        with args.usage.open("r", encoding="utf-8-sig") as file:
            text = convert(file, pools, args.schema)
        with args.out.open("x", encoding="utf-8", newline="") as dest:
            dest.write(text)
        print("Prepared team counts. Run the checker with the same bill before using them.")
        return 0
    except Review as e:
        print("Stopped.", e, file=sys.stderr)
    except (OSError, ValueError, csv.Error):
        print("Stopped. Check UTF-8, file sizes and the new output name.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
