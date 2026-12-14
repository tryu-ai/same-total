"""Test the price interval, data limits and cross-language consistency without a network."""

from pathlib import Path
from tempfile import TemporaryDirectory
import json
import random
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import review  # noqa: E402


def js(mode, batch):
    code = (
        (ROOT / "src/model.js").read_text()
        + r"""
const values=JSON.parse(require("fs").readFileSync(0,"utf8"));
console.log(JSON.stringify(values.map(([a,b])=>{
  try{
    if(process.argv[1]==="project")return compareCache.project(a,b);
    return compareCache.combine(compareCache.read(a), b==null?null:compareCache.read(b));
  }catch(e){return null}
})));"""
    )
    p = subprocess.run(
        ["node", "-e", code, mode],
        input=json.dumps(batch),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(p.stdout)


def check(name):
    return review.records(ROOT / "examples" / (name + ".csv"))


class TestBounds(unittest.TestCase):
    def test_cases(self):
        a = review.summarize(check("twins"), check("cold-off"))
        b = review.summarize(check("twins"), check("warm-off"))
        self.assertEqual(a, dict(b, off_reads=0))
        lo = review.project(a, 24576)
        hi = review.project(b, 24576)
        self.assertEqual(lo["on20"], [622592, 622592])
        self.assertEqual(lo["off20"], [655360, 655360])
        self.assertEqual(hi["off20"], [499712, 499712])
        self.assertEqual(lo["extra_reads_for_strict_saving"], 6468)
        self.assertEqual(lo["direction"], "on")
        self.assertEqual(hi["direction"], "off")
        self.assertEqual(review.project(a)["direction"], "on")
        self.assertEqual(review.project(b)["direction"], "off_or_equal")
        self.assertEqual(
            review.project(dict(a, off_reads=None))["direction"], "depends"
        )
        self.assertEqual(
            review.project(dict(a, off_reads=1724), 24576)["direction"], "on"
        )
        self.assertEqual(
            review.project(dict(a, off_reads=1725), 24576)["direction"], "off"
        )
        self.assertEqual(
            review.project(dict(b, off_reads=8187), 19)["direction"], "equal"
        )
        self.assertEqual(
            review.project(dict(b, off_reads=8187), 19)[
                "extra_reads_for_strict_saving"
            ],
            6,
        )
        self.assertRaises(ValueError, review.project, a, 24577)
        self.assertRaises(ValueError, review.project, a, -1)
        self.assertRaises(ValueError, review.project, dict(b, off_reads=32769), None)

    def test_parse(self):
        text = (ROOT / "examples/twins.csv").read_text()
        head = "input,cached\n"
        valid = [
            (text, None),
            (text, text),
            (text.strip(), "\ufeff" + text.replace("\n", "\r\n")),
            (head + "4095,0\n4096,1", None),
            (head + "2000000,2000000", None),
        ]
        bad = [
            (head + q, None)
            for q in (
                "",
                "=1,0",
                "5000,-1",
                " 12,0",
                "0,0",
                "1,0\n\n",
                "1,00",
                "4095,32",
                "1,1",
                "10000,10001",
                "1,0,0",
                "2000001,0",
                "2,0.0",
                "1,0\n" * 200001,
                "9" * 4000001,
            )
        ]
        bad += [
            ("INPUT,cached\n200,0", None),
            (text, text.strip()[:-4]),
            (text, head + "16384,0\n"),
            (text, text.replace("16384", "16385")),
        ]
        values = []
        with TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "a.csv", Path(tmp) / "b.csv"
            for left, right in valid + bad:
                a.write_bytes(left.encode())
                if right is not None:
                    b.write_bytes(right.encode())
                try:
                    record = review.summarize(
                        review.records(a), None if right is None else review.records(b)
                    )
                except ValueError:
                    record = None
                values.append(record)
        self.assertTrue(all(values[: len(valid)]))
        self.assertEqual(values[len(valid) :], [None] * len(bad))
        self.assertEqual(js("parse", valid + bad), values)

    def test_full_interval(self):
        rng = random.Random(1122027)
        cases = []
        expected = []
        for ix in range(6000):
            i = rng.randint(1, 400000000000)
            r = rng.randint(0, i)
            cap = rng.randint(0, i - r)
            w = None if ix % 2 else rng.randint(0, cap)
            s = None if ix % 4 < 2 else rng.randint(0, i)
            if ix < 800:
                i = 8192
                r = rng.randint(0, 20)
                cap = rng.randint(0, 20)
                s = None if ix % 4 < 2 else rng.randint(0, 20)
                w = None if ix % 2 else rng.randint(0, cap)
            tx = dict(input=i, reads=r, write_cap=cap, off_reads=s)
            out = review.project(tx, w)
            cases.append((tx, w))
            expected.append(out)

            def points(x, u):
                if x is not None:
                    return [x]
                return list(range(u + 1)) if u <= 20 else [0, u // 2, u]

            # Rebuild the two bills as a sum over read/write/plain categories.
            gaps = [
                r + 25 * write + 20 * (i - r - write) - (left + 20 * (i - left))
                for write in points(w, cap)
                for left in points(s, r)
            ]
            self.assertEqual(out["on_minus_off20"], [min(gaps), max(gaps)])
            if s is not None and r >= s:
                top = out["max_writes_for_no_increase"]
                self.assertTrue(5 * top <= 19 * (r - s) < 5 * (top + 1))
        self.assertEqual(js("project", cases), expected)

    def test_study(self):
        x = json.loads((ROOT / "study/results.json").read_text())
        y = json.loads((ROOT / "study/transfer.json").read_text())
        self.assertEqual(x["size"]["1"]["sessions"], 0)
        self.assertEqual(len(x["week"]), 16)
        for week in x["week"].values():
            self.assertGreater(week["wait_cost20"], week["default_cost20"])
        for v in x["settings"].values():
            self.assertEqual(v["requests"], 1186582)
            for m in ("wait", "default", "last"):
                self.assertEqual(
                    v[m + "_cost20"],
                    20 * v["input"] - 19 * v[m + "_r"] + 5 * v[m + "_w"],
                )
        self.assertEqual(sum(d["info"]["rows"] for d in y.values()), 269681)
        self.assertGreater(
            y["coder"]["pool5"]["wait_cost20"], y["coder"]["pool5"]["default_cost20"]
        )
        self.assertLess(
            y["coder"]["tree5"]["wait_cost20"], y["coder"]["tree5"]["default_cost20"]
        )


if __name__ == "__main__":
    unittest.main()
