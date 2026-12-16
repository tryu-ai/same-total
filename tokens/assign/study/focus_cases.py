"""Verify the local files of a pinned FOCUS checkout. No download or credentials."""
from decimal import Decimal
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import focus  # noqa: E402


def summary(folder):
    pinned = json.loads((HERE / "source.json").read_bytes())
    rows = []
    for rel, digest in pinned["files"].items():
        path = folder / rel
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"Check the version of {Path(rel).name}")
        source = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))
        assert all(r["BillingCurrency"] == "USD" for r in source)
        result = {"file": path.name, "records": len(source)}
        for basis in ("billed", "effective"):
            bills, links, deferred = focus.convert(path, basis)
            assert len(bills) + len(deferred) == len(source)
            assert sum(b[-1] for b in bills) + sum(d[-1] for d in deferred) == sum(
                Decimal(row[focus.BASIS[basis]]) for row in source
            )
            ids = [a[0] for a in links + deferred]
            assert sorted(ids) == list(range(2, len(source) + 2))
            for b, link in zip(bills, links, strict=True):
                row = source[link[0] - 2]
                assert row["ConsumedUnit"] == "Tokens" and row["ChargeCategory"] == "Usage"
                assert (b[3], b[4]) == (Decimal(row["ConsumedQuantity"]), Decimal(row[focus.BASIS[basis]]))
            result["token_records"] = len(bills)
            result["pools"] = len({z[0] for z in bills})
            result["token_" + basis + "_usd"] = str(sum(z[-1] for z in bills))
            result["aside_" + basis + "_usd"] = str(sum(z[-1] for z in deferred))
            if path.name == "cached_tokens_via_csp_marketplace.csv":
                assert len(source) == 2
                assert all(source[0][k] and source[0][k] == source[1][k]
                           for k in ("PrincipalId", "CredentialId", "ChargePeriodStart", "ChargePeriodEnd"))
                assert bills == [
                    ("G001", "USD", "read", 50000000, Decimal("10")),
                    ("G001", "USD", "write", 15000000, Decimal("37.5")),
                ]
                trial = focus.encode("pool,currency,meter,tokens,cost", bills).replace("G001,", "May,")
                assert trial == (HERE.parent / "samples/bill.csv").read_text(encoding="utf-8")
        rows.append(result)
    return rows


if __name__ == "__main__":
    print(json.dumps(summary(Path(sys.argv[1])), indent=2))
