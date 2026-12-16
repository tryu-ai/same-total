"""Extract token-only meter totals from a narrow subset of FOCUS 1.5 CSV.

Python 3.10+, standard library. Data stays on this machine. The source index
uses CSV record numbers, never account values, keys, file names or prompts.
Check links.csv against the original before pairing with any team totals.
"""

import argparse
import csv
import io
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

REQUIRED = {
    "BillingAccountId",
    "BillingCurrency",
    "ChargeCategory",
    "ChargeClass",
    "ChargeFrequency",
    "ChargePeriodStart",
    "ChargePeriodEnd",
    "ConsumedQuantity",
    "ConsumedUnit",
    "ServiceProviderName",
    "SkuId",
    "SkuMeter",
    "SkuPriceDetails",
}
# Every supplied field here is a boundary, never a fuzzy match.
SCOPE = (
    "BillingAccountId", "BillingCurrency", "BillingPeriodStart", "BillingPeriodEnd",
    "ChargePeriodStart", "ChargePeriodEnd", "InvoiceIssuerName", "InvoiceId",
    "ServiceProviderName", "HostProviderName", "ServiceName", "SubAccountId",
    "RegionId", "AvailabilityZone", "ResourceId", "PricingCategory",
    "PrincipalId", "CredentialId",
)
METERS = {
    ("Input Tokens", "Input", "Uncached"): "input",
    ("Input Tokens", "Input", None): "input",
    ("Output Tokens", "Output", None): "output",
    ("Cached Input Tokens", "Input", "Read"): "read",
    ("Cache Read Input Tokens", "Input", "Read"): "read",
    ("Cache Write Input Tokens", "Input", "Write"): "write",
}
BASIS = {"billed": "BilledCost", "effective": "EffectiveCost"}
NUM = re.compile(r"(?:0|[1-9]\d{0,17})(?:\.\d{1,12})?", re.ASCII)


class Review(Exception):
    pass


def strict_object(pairs):
    value = dict(pairs)
    if len(value) != len(pairs):
        raise Review("repeated JSON field")
    return value


def quantity(s, count=False):
    if not NUM.fullmatch(s):
        raise Review("expected a nonnegative decimal with up to 18 + 12 digits")
    value = Decimal(s)
    if count:
        if not value or value != int(value):
            raise Review("expected a positive whole number of tokens")
        return int(value)
    return value


def read(stream, basis):
    key = BASIS[basis]
    reader = csv.DictReader(stream, strict=True)
    names = reader.fieldnames or []
    if len(names) != len(set(names)) or not REQUIRED.union({key}).issubset(names):
        raise Review("check headers against the documented subset and selected cost basis")
    groups, meters, seen = {}, Counter(), set()
    bills, links, deferred = [], [], []
    for n, r in enumerate(reader, start=2):
        try:
            if n > 100001 or None in r or any(v is None for v in r.values()):
                raise Review("check row length and file size")
            category = r["ChargeCategory"]
            if r["ChargeClass"] or not re.fullmatch("[A-Z]{3}", r["BillingCurrency"]):
                raise Review("separate corrections and check currency first")
            if category != "Usage" or r["ConsumedUnit"] != "Tokens":
                reason = "non-token" if category == "Usage" else "non-usage"
                deferred.append((n, reason, r["BillingCurrency"], quantity(r[key])))
                continue
            if r["ChargeFrequency"] != "Usage-Based":
                raise Review("separate flat or recurring charges")
            for field in ("BillingAccountId", "ServiceProviderName", "SkuId",
                          "ChargePeriodStart", "ChargePeriodEnd"):
                if not r[field].strip():
                    raise Review("missing scope or SKU")
            try:
                details = json.loads(r["SkuPriceDetails"], object_pairs_hook=strict_object)
            except (ValueError, RecursionError):
                raise Review("expected a JSON object in SkuPriceDetails") from None
            if not isinstance(details, dict):
                raise Review("expected model details")
            model = details.get("ModelId")
            direction, action = details.get("TokenDirection"), details.get("TokenCacheAction")
            if not isinstance(model, str) or not model.strip():
                raise Review("missing ModelId")
            if not isinstance(direction, str) or not isinstance(action, (str, type(None))):
                raise Review("check token direction and cache action")
            alias = METERS.get((r["SkuMeter"], direction, action))
            if not alias:
                raise Review("map this meter, cache action and direction separately")
            scope = tuple(r.get(field, "") for field in SCOPE) + (model,)
            group = groups.setdefault(scope, f"G{len(groups) + 1:03d}")
            unique = (group, r["SkuId"], r.get("SkuPriceId", ""))
            if unique in seen:
                raise Review("repeated SKU and price in a pool, verify and aggregate first")
            seen.add(unique)
            meters[group, alias] += 1
            seq = meters[group, alias]
            meter = alias if seq == 1 else f"{alias}_{seq}"
            count = quantity(r["ConsumedQuantity"], True)
            cost = quantity(r[key])
            bills.append((group, r["BillingCurrency"], meter, count, cost))
            links.append((n, group, meter,
                          "yes" if r.get("CredentialId", "").strip() else "no",
                          "yes" if r.get("PrincipalId", "").strip() else "no"))
        except Review as e:
            raise Review(f"record {n} · {e}") from None
    if not bills:
        raise Review("no token usage rows found")
    size = Counter(b[0] for b in bills)
    if len(size) > 200 or len(bills) > 5000 or max(size.values()) > 24:
        raise Review("split the export into smaller scopes")
    return bills, links, deferred


def encode(fields, rows):
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(fields.split(","))
    for row in rows:
        writer.writerow(format(x, "f") if isinstance(x, Decimal) else x for x in row)
    return buf.getvalue()


def convert(path, basis):
    if not path.is_file() or path.stat().st_size > 64000000:
        raise Review("expected a local CSV file under 64 MB")
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return read(stream, basis)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--basis", choices=sorted(BASIS), required=True)
    parser.add_argument("--out", type=Path, required=True, help="new private directory")
    args = parser.parse_args()
    try:
        bills, links, deferred = convert(args.source, args.basis)
        headers = "record,reason,currency," + BASIS[args.basis]
        data = {
            "bill.csv": encode("pool,currency,meter,tokens,cost", bills),
            "links.csv": encode("record,pool,meter,credential_present,principal_present", links),
            "apart.csv": encode(headers, deferred),
        }
        args.out.mkdir(mode=0o700, exist_ok=False)
        for name, content in data.items():
            with (args.out / name).open("x", encoding="utf-8", newline="") as f:
                f.write(content)
        print(BASIS[args.basis], len(bills), "meter rows.", len(deferred), "rows set aside.")
        print("Check links.csv and apart.csv. Group IDs are local to this file.")
        print("Verify scopes, prices, exclusions and reconciliation before adding teams.")
        return 0
    except Review as e:
        print("Stopped.", e, file=sys.stderr)
    except (OSError, ValueError, csv.Error):
        print("Stopped. Check the CSV encoding, local files and new output directory.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
