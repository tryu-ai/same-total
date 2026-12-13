"""In-memory examples contain invented local aliases and no business records."""

import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from project import FormatError, project


class Projection(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.a = self.root / "in-a.csv"
        self.b = self.root / "in-b.csv"
        self.out = self.root / "paired"
        self.head = "note,currency,net,balance_transaction_id,automatic_payout_id\n"
        self.body = '"extra,\nfield",usd,-1.02,txn_test,po_test\n'
        self.a.write_text("\ufeff" + self.head + self.body)
        self.b.write_text(self.head + "discard,eur,1,txn_alt,po_test\n" + self.body)

    def test_project(self):
        project(self.a, self.b, self.out)
        txt = (self.out / "A.csv").read_text()
        self.assertNotIn("extra", txt)
        self.assertNotIn("test", txt)
        self.assertEqual(txt.splitlines()[1], "P1,T1,usd,-1.02")
        self.assertEqual(
            (self.out / "B.csv").read_text().splitlines()[1:],
            ["P1,T2,eur,1", "P1,T1,usd,-1.02"],
        )
        self.assertRaises(FormatError, project, self.a, self.b, self.out)
        self.assertEqual((self.out / "A.csv").read_text(), txt)

    def test_no_partial_outputs_on_parse_errors(self):
        for bad in [
            "",
            self.head,
            self.head.replace("note", "net") + self.body,
            self.head + self.body.replace("usd", "US"),
            self.head + self.body.replace("po_test", ""),
            self.head + self.body.replace("-1.02", "=1"),
            self.head + self.body.replace("txn_test", "+x"),
            self.head + "x,y\n",
        ]:
            self.b.write_text(bad)
            self.assertRaises(
                (FormatError, csv.Error), project, self.a, self.b, self.out
            )
            self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
