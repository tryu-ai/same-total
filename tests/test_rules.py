"""Made-up records only. Known counterexamples are kept as passing regression tests."""

import hashlib
from pathlib import Path
import random
import unittest
import duckdb

D = Path(__file__).resolve().parents[1]


def event(ref="capture101", amount=1000, account="shop", day="2026-01-06", order="O"):
    return ("acquirer", account, "charge", "CAD", day, amount, ref, order)


def item(ref="capture101", gross=1000, net=975, batch="p", order="O", fee=25):
    return (
        "acquirer",
        "shop",
        "capture",
        "CAD",
        "2026-01-06",
        gross,
        order,
        ref,
        fee,
        net,
        1,
        "CAD",
        batch,
    )


def ledger(events, lines, headers, scramble=None, pilot=False):
    def alias(key):
        if scramble is None:
            return key
        return hashlib.sha256((str(scramble) + key).encode()).hexdigest()[:20]

    lut = {alias(k): k for k in list(events) + list(lines)}
    with duckdb.connect(config={"threads": 1}) as db:
        db.execute("""
          CREATE TABLE read_ledger(txn_id VARCHAR, processor VARCHAR,entity_id VARCHAR,
            type VARCHAR,currency VARCHAR,created_at DATE,amount_minor BIGINT,
            processor_ref VARCHAR,order_id VARCHAR);
          CREATE TABLE read_lines(line_id VARCHAR,processor VARCHAR,entity_id VARCHAR,
            line_type VARCHAR,gross_currency VARCHAR,sales_date DATE,gross_amount_minor BIGINT,
            merchant_ref VARCHAR,processor_txn_ref VARCHAR,fee_amount_minor BIGINT,
            net_amount_minor BIGINT,fx_rate INTEGER,settle_currency VARCHAR,payout_id VARCHAR);
          CREATE TABLE read_payouts(payout_id VARCHAR,line_count BIGINT,amount_minor BIGINT,
            processor VARCHAR,entity_id VARCHAR,settle_currency VARCHAR,sales_date DATE);
        """)
        for table, source in [("read_ledger", events), ("read_lines", lines)]:
            rows = [(alias(k), *v) for k, v in source.items()]
            if scramble is not None:
                random.Random(scramble).shuffle(rows)
            db.executemany(
                "INSERT INTO "
                + table
                + " VALUES ("
                + ",".join(["?"] * len(rows[0]))
                + ")",
                rows,
            )
        if headers:
            db.executemany(
                "INSERT INTO read_payouts VALUES (?,?,?,'acquirer','shop','CAD','2026-01-06')",
                headers,
            )
        db.execute(((D / "pilot" if pilot else D) / "ledger.sql").read_text())
        edges = db.execute("SELECT * FROM edges").fetchall()
        return {
            k: {(lut[x], lut[y]) for x, y, m in edges if m & k}
            for k in [1, 2, 4, 8, 16, 32]
        }


class Stress(unittest.TestCase):
    def setUp(self):
        self.ev = {"charge-A": event()}
        self.lines = {"orig": item(), "copy": item(batch=None)}
        self.headers = [("p", 1, 975)]
        self.dt = {("charge-A", "orig")}

    def test_good_and_unverified(self):
        x = ledger(self.ev, self.lines, self.headers)
        self.assertEqual([len(x[i]) for i in (1, 2, 4, 8, 16, 32)], [2, 0, 2, 0, 1, 1])
        self.assertEqual(x[16], self.dt)
        for h in [[], [("p", 1, 976)], [("p", 2, 975)], self.headers * 2]:
            self.assertFalse(ledger(self.ev, self.lines, h)[16])

    def test_spurious_attribution_is_not_detected(self):
        # Batches look balanced in both worlds. Truth is fixed to orig.
        bad = ledger(self.ev, {"orig": item(batch=None), "copy": item()}, self.headers)
        self.assertEqual(bad[16], {("charge-A", "copy")})
        self.assertNotEqual(bad[16], self.dt)
        self.assertFalse(bad[8])

    def test_no_leak_from_opaque_keys_or_position(self):
        baseline = ledger(self.ev, self.lines, self.headers)
        for seed in range(7):
            self.assertEqual(
                baseline, ledger(self.ev, self.lines, self.headers, scramble=seed)
            )

    def test_conflicting_headers_or_payloads(self):
        both = {"orig": item(), "copy": item(batch="r")}
        self.assertFalse(ledger(self.ev, both, self.headers + [("r", 1, 975)])[16])
        for bad in [
            item(net=974, batch=None),
            item(fee=0, batch=None),
            item(order=None, batch=None),
            item(gross=None, batch=None),
        ]:
            self.assertFalse(
                ledger(self.ev, dict(orig=item(), copy=bad), self.headers)[16]
            )
        self.assertFalse(
            ledger(dict(self.ev, second=event()), self.lines, self.headers)[16]
        )

    def test_split_no_gross(self):
        lines = {
            f"l{i}": item(f"capture101-{i}", gross=None, batch=None, net=300)
            for i in (1, 2, 3)
        }
        pilot = ledger(self.ev, lines, [], pilot=True)
        final = ledger(self.ev, lines, [])
        self.assertEqual([len(pilot[16]), len(final[16])], [2, 3])
        self.assertFalse(ledger(self.ev, {"o": lines["l1"], "q": lines["l3"]}, [])[16])
        # Without an independent expected part count the absent last item is invisible.
        self.assertEqual(
            len(ledger(self.ev, {"o": lines["l1"], "q": lines["l2"]}, [])[16]), 2
        )

    def test_partial_amount(self):
        two = dict(
            a=item("capture101-1", gross=600, net=580),
            b=item("capture101-2", gross=399, net=394),
        )
        self.assertFalse(ledger(self.ev, two, [])[16])
        two["b"] = item("capture101-2", gross=400, net=395)
        self.assertEqual(len(ledger(self.ev, two, [])[16]), 2)

    def test_missing_reference(self):
        src = {"c": event(ref=None)}
        self.assertTrue(ledger(src, self.lines, self.headers)[16])
        isolated = dict(one=item(order=None))
        x = ledger(src, isolated, [])
        self.assertFalse(x[16])
        self.assertTrue(x[32])
        self.assertFalse(
            ledger(
                src, dict(one=item(order=None), two=item("capture102", order=None)), []
            )[32]
        )
        self.assertFalse(
            ledger({"c": event(ref=None, day="2026-01-09")}, isolated, [])[32]
        )

    def test_bank(self):
        with duckdb.connect(config={"threads": 1}) as db:
            db.execute("""
            CREATE TABLE read_payouts AS SELECT * FROM (VALUES
              ('a','x','EUR',DATE '2026-01-01',100,'wire-115'),
              ('b','x','EUR',DATE '2026-01-01',100,'wire-114'))
              t(payout_id,processor,settle_currency,expected_arrival_date,amount_minor,payout_ref);
            CREATE TABLE read_bank AS SELECT * FROM (VALUES
              ('unknown','OPS-X-EUR','EUR',DATE '2026-01-01',100,'credit',''),
              ('known','OPS-X-EUR','EUR',DATE '2026-01-01',100,'credit','payment wire-114'),
              ('bad','OPS-X-EUR','EUR',DATE '2026-01-01',100,'debit','payment wire-114'))
              t(stmt_line_id,bank_account,currency,value_date,amount_minor,direction,reference);
            """)
            db.execute((D / "bank.sql").read_text())
            self.assertEqual(
                set(db.execute("select * from edges").fetchall()),
                {
                    ("a", "unknown", 9),
                    ("b", "known", 13),
                    ("a", "known", 1),
                    ("b", "unknown", 1),
                },
            )


if __name__ == "__main__":
    unittest.main()
