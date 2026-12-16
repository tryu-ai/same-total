"""Offline counter checks for the two illustrative provider formats."""
from pathlib import Path
import io
import json
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
S = BASE / "samples"
sys.path.insert(0, str(BASE))
from usage import Review, convert, decode, outline  # noqa: E402


def testdata(name):
    return (S / name).read_text(encoding="utf-8")


def example(schema):
    return json.loads(testdata(schema + ".ndjson").splitlines()[0])


def make(rows, meters, mode="responses"):
    return convert(io.StringIO("\n".join(map(json.dumps, rows))), {"Trial": meters}, mode)


class Counters(unittest.TestCase):
    def test_equivalent(self):
        for mode in ("responses", "messages"):
            pools = outline(io.StringIO(testdata("usage-bill.csv")), mode)
            actual = convert(io.StringIO(testdata(mode + ".ndjson")), pools, mode)
            self.assertEqual(actual, "pool,team,tokens,input,output,read,write\n"
                                     "Trial,A,17000,6000,2000,2000,7000\n"
                                     "Trial,B,28000,4000,3000,20000,1000\n")

    def test_split(self):
        a = example("responses")
        a["usage"]["input_tokens_details"]["cache_write_tokens_details"] = {
            "ttl_30m_tokens": 4000, "ttl_12h_tokens": 3000
        }
        b = example("messages")
        b["usage"]["cache_creation"] = {
            "ephemeral_5m_input_tokens": 4000, "ephemeral_1h_input_tokens": 3000
        }
        for row, s, f, l in [(a, "responses", "write30m", "write12h"), (b, "messages", "write5m", "write1h")]:
            self.assertEqual(decode(row["usage"], s, True),
                             {"input": 6000, "read": 2000, "output": 2000, f: 4000, l: 3000})
            self.assertEqual(decode(row["usage"], s, False)["write"], 7000)
            m = {f: 4000, l: 3000, "input": 6000, "output": 2000, "read": 2000}
            self.assertIn("Trial,A,17000", make([row], m, s))
            self.assertIn("2000,,\n", make([example(s)], m, s))
            with self.assertRaises(Review):
                make([row, {**example(s), "event": "again"}], {k: 2 * v for k, v in m.items()}, s)
        b["usage"]["cache_creation"]["ephemeral_5m_input_tokens"] = 1
        with self.assertRaises(Review):
            decode(b["usage"], "messages", False)

    def test_reject(self):
        a = example("responses")
        m = {"input": 6000, "output": 2000, "read": 2000, "write": 7000}
        for row in ({**a, "raw": "blocked"}, {**a, "team": "@team"},
                    {**a, "usage": {"input_tokens": 0}}, example("messages")):
            with self.assertRaises(Review):
                make([row], m)
        for field in (-1, "123", 1.25, False, 10**20):
            with self.assertRaises(Review):
                make([{**a, "usage": {**a["usage"], "output_tokens": field}}], m)
        with self.assertRaises(Review):
            make([a, a], {k: v * 2 for k, v in m.items()})
        with self.assertRaises(Review):
            make([a], {**m, "input": 6001})
        with self.assertRaises(Review):
            make([a], {**m, "input": 6001, "output": 1999})
        with self.assertRaises(Review):
            convert(io.StringIO('{"team":"P","team":"X"}'), {}, "messages")
        details = a["usage"]["input_tokens_details"]
        details["cached_tokens"] = 123456
        with self.assertRaises(Review):
            decode(a["usage"], "responses", True)
        del details["cache_write_tokens"]
        with self.assertRaises(Review):
            decode(a["usage"], "responses", False)


if __name__ == "__main__":
    unittest.main()
