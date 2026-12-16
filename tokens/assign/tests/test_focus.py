"""Synthetic rows only. Run with Python's unittest runner."""
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import focus  # noqa: E402


def base():
    # Placeholder strings let us detect any accidental copying of source values.
    r = {k: "DO_NOT_COPY" for k in focus.REQUIRED}
    r.update(BillingCurrency="USD", ChargeCategory="Usage", ChargeClass="",
             ChargeFrequency="Usage-Based", ConsumedQuantity="100.0", ConsumedUnit="Tokens",
             SkuMeter="Input Tokens", CredentialId="DO_NOT_COPY", PrincipalId="DO_NOT_COPY",
             SkuPriceDetails=json.dumps({"ModelId": "DO_NOT_COPY", "TokenDirection": "Input"}),
             EffectiveCost="10", BilledCost="0")
    return r


def make(*rows):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    out.seek(0)
    return out


class Extract(unittest.TestCase):
    def test_basis(self):
        for basis, cost in [("billed", 0), ("effective", 10)]:
            bills, links, apart = focus.read(make(base(), dict(base(), ChargeCategory="Purchase"),
                                                   dict(base(), ConsumedUnit="Token-Hours")), basis)
            self.assertEqual(len(apart), 2)
            self.assertEqual(bills[0][4], cost)
            self.assertEqual(links, [(2, "G001", "input", "yes", "yes")])
            self.assertNotIn("DO_NOT_COPY", str([bills, links, apart]))

    def test_boundaries(self):
        for key in ["ChargePeriodStart", "ChargePeriodEnd", "CredentialId", "PrincipalId",
                    "BillingAccountId", "ServiceProviderName"]:
            rows, _, _ = focus.read(make(base(), {**base(), key: "ALT"}), "billed")
            self.assertNotEqual(rows[0][0], rows[1][0])
        a, b = base(), base()
        b["SkuId"] = "b"
        rows, _, _ = focus.read(make(a, b), "billed")
        self.assertEqual([r[2] for r in rows], ["input", "input_2"])

    def test_unsafe(self):
        bad = [
            dict(ConsumedQuantity="500.1"), dict(ConsumedQuantity="0"), dict(EffectiveCost="-1"),
            dict(ChargeClass="Correction"), dict(EffectiveCost="NaN"), dict(SkuMeter="other"),
            dict(SkuPriceDetails="[]"), dict(SkuPriceDetails='{"a":"1","a":2}'),
            dict(BillingCurrency="=A1"), dict(ChargePeriodStart=""), dict(ChargeFrequency="Recurring"),
            dict(SkuPriceDetails='{"TokenDirection":"Output","ModelId":"a"}')
        ]
        for sub in bad:
            with self.subTest(sub=sub), self.assertRaises(focus.Review):
                focus.read(make(dict(base(), **sub)), "effective")
        with self.assertRaises(focus.Review):
            focus.read(make(base(), base()), "billed")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "fixture.csv"
            source.write_bytes(make(base()).getvalue().encode("utf-8-sig"))
            args = ["focus.py", str(source), "--basis", "effective", "--out", folder + "/test"]
            log = io.StringIO()
            with patch.object(sys, "argv", args), contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                self.assertEqual(focus.main(), 0)
                self.assertEqual(focus.main(), 2)
            saved = [f.read_text() for f in (Path(folder) / "test").iterdir()]
            self.assertEqual(len(saved), 3)
            self.assertNotIn("DO_NOT_COPY", log.getvalue() + str(saved))


if __name__ == "__main__":
    unittest.main()
