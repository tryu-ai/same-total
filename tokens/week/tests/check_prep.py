"""Run with python3 tests/check_prep.py. All records here are invented."""

from __future__ import annotations
from contextlib import redirect_stdout, redirect_stderr
import datetime
import io
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import prep

START = datetime.date(2026, 9, 14)
DATA = ROOT / "examples"
DEMO_IDS = (10, 11, 12, 13)


def sample():
    for day in range(14):
        for user in DEMO_IDS:
            if user == 13 and day < 7:
                continue
            if user in (10, 11, 12) and day >= 7 and day % 3 == 2:
                continue
            # Extra fields are intentionally ignored, including the login.
            yield dict(
                enterprise_id="99",
                organization_id="11",
                day=(START + datetime.timedelta(days=day)).isoformat(),
                user_id=user,
                user_login=f"invented_{user}",
                ai_credits_used=0
                if user == 13
                else (1 + day % 7) * (1 + (day >= 7)) * 0.125,
                user_initiated_interaction_count=(day + user) % 3,
            )


def dump(rows):
    return "\n".join(json.dumps(row, separators=(",", ":")) for row in rows) + "\n"


class Check(unittest.TestCase):
    def setUp(self):
        self.tm = tempfile.TemporaryDirectory()
        self.folder = Path(self.tm.name)
        self.f = self.folder / "filename-not-for-output.ndjson"
        self.g = self.folder / "again.ndjson"

    def tearDown(self):
        self.tm.cleanup()

    def run_case(self, args, valid=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = prep.main([str(i) for i in args])
        self.assertEqual(code, 0 if valid else 2)
        self.assertNotIn("invented_", out.getvalue() + err.getvalue())
        self.assertNotIn(str(self.folder), out.getvalue() + err.getvalue())
        self.assertNotIn("filename-not-for-output", out.getvalue() + err.getvalue())
        if not valid:
            self.assertEqual(out.getvalue(), "")
            self.assertTrue(err.getvalue())
        else:
            self.assertEqual(err.getvalue(), "")
        return out.getvalue()

    def sheet(self, files=None, valid=False):
        return self.run_case(
            ["copilot", START.isoformat(), *(files if files else [self.f])], valid
        )

    def test_sample(self):
        c = self.run_case(["calls", DATA / "first.csv", DATA / "second.csv"], True)
        self.assertEqual(c, (DATA / "money.csv").read_text())
        self.assertEqual(
            c.splitlines()[1:],
            [
                "money,first,5,249,200",
                "money,second,10,368,240",
                "money,both_first,4,224,182",
                "money,both_second,4,295,205",
            ],
        )
        self.assertEqual(dump(sample()), (DATA / "sample.ndjson").read_text())
        z = self.sheet([DATA / "sample.ndjson"], True)
        self.assertEqual(z, (DATA / "credits.csv").read_text())
        self.assertEqual(
            z.splitlines()[1:],
            [
                "credits,first,3,21,10.5",
                "credits,second,4,22,15.75",
                "credits,both_first,3,21,10.5",
                "credits,both_second,3,15,15.75",
            ],
        )

    def test_multi(self):
        data = list(sample())
        expected = (DATA / "credits.csv").read_text()
        self.f.write_text(dump(data[::2]))
        self.g.write_text("\ufeff" + dump(data[1::2]))
        self.assertEqual(self.sheet([self.f, self.g], True), expected)
        self.sheet([self.f, self.g, self.g])
        more = data + [
            dict(data[0], day=(START + datetime.timedelta(days=15)).isoformat())
        ]
        self.f.write_text(dump(more))
        self.sheet()
        for row in more:
            row.update(
                report_start_day=START.isoformat(),
                report_end_day=(START + datetime.timedelta(days=27)).isoformat(),
            )
        self.f.write_text(dump(more))
        self.assertEqual(self.sheet(valid=True), expected)
        del more[2]["report_end_day"]
        self.f.write_text(dump(more))
        self.sheet()

    def test_incomplete(self):
        items = list(sample())
        for extra in (
            {"user_id": 0},
            {"user_id": True},
            {"user_id": "1"},
            {"day": "2026-10-50"},
            {"day": "bad"},
            {"enterprise_id": "77"},
            {"organization_id": None},
            {"team_id": 1},
            {"ai_credits_used": None},
            {"ai_credits_used": False},
            {"ai_credits_used": -0.03},
            {"ai_credits_used": 1.2345678901234},
            {"ai_credits_used": float("inf")},
            {"user_id": 2**64},
            {"day_totals": []},
            {"report_start_day": "2026-09-14", "report_end_day": "2026-10-01"},
        ):
            data = items[:-1] + [dict(items[-1], **extra)]
            self.f.write_text(dump(data))
            self.sheet()
        for data in (
            items[3:],
            [],
            items + [items[-1]],
            [{"download_links": ["https://example.invalid/"]}],
        ):
            self.f.write_text(dump(data))
            self.sheet()
        for body in (
            "{}",
            dump(items).replace(
                '{"enterprise_id"', '{"user_id":777,"enterprise_id"', 1
            ),
            json.dumps(items),
            dump(items).replace('"ai_credits_used"', '"missing"'),
            "\n" + dump(items),
        ):
            self.f.write_text(body)
            self.sheet()
        self.f.write_bytes(b"\xff")
        self.sheet()
        self.sheet([self.g])

    def test_invalid(self):
        self.run_case(["calls"])
        for x in [
            "",
            "x,1,10\nx,9,8",
            "x,01,9",
            "x,+1,9",
            "x,0,5",
            "@n,1,2",
            "=SUM(),2,1",
            "u,10,1e-4",
            "u,1,2.0000000000009",
            "u,1,1.0,0",
            "u,099811,0",
            "u,1,-0",
            "u,1,1000000000001",
            "acct,8,9\nx2,2,1000000000000",
            "a,1,0\n\n",
            "q,1,0\r\r\n",
        ]:
            self.f.write_bytes(("tag,calls,amount\n" + x).encode())
            self.run_case(["calls", self.f, DATA / "first.csv"])

    def test_precision_no_overlap(self):
        self.f.write_bytes(
            b"\xef\xbb\xbftag,calls,amount\r\na0,1,0.000000000001\r\nA0,1,0\r\n"
        )
        self.g.write_text("tag,calls,amount\nb,1,1000000000000\n")
        v = self.run_case(["calls", self.f, self.g], True)
        self.assertEqual(
            v.splitlines()[1:],
            [
                "money,first,2,2,0.000000000001",
                "money,second,1,1,1000000000000",
                "money,both_first,0,0,0",
                "money,both_second,0,0,0",
            ],
        )

    def test_many(self):
        rnd = random.Random(20261214)
        for _ in range(600):
            groups = []
            for side in range(2):
                values = {
                    u: (rnd.randint(1, 399), rnd.randint(0, 1000000))
                    for u in rnd.sample(range(50), rnd.randint(1, 50))
                }
                groups.append(values)
            a, b = groups
            rows = prep.summary("money", a, b).splitlines()[1:]
            for j, row in enumerate(rows):
                g = (a, b)[j % 2]
                needed = [
                    u for u in range(50) if u in g and (j < 2 or (u in a and u in b))
                ]
                _, _, count, calls, amount = row.split(",")
                self.assertEqual(
                    (int(count), int(calls), round(float(amount) * 10**12)),
                    (
                        len(needed),
                        sum(g[u][0] for u in needed),
                        sum(g[u][1] for u in needed),
                    ),
                )


if __name__ == "__main__":
    unittest.main()
