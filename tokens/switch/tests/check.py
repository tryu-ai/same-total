"""Check the public summaries and cross-check Python against JS. Run from any directory."""

import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import prep  # noqa: E402
import study  # noqa: E402


def batch(raw):
    script = (HERE / "src/logic.js").read_text()
    program = (
        script
        + r"""
const fs = require('fs');
const values = JSON.parse(fs.readFileSync(0,'utf8'));
const reports=values.map(([s,ms])=>{
  try {
    return ledger.compare(ledger.totals(ledger.parse(s),'elapsed_ms'),ms,true);
  } catch(e){return null;}
});
console.log(JSON.stringify(reports));
"""
    )
    result = subprocess.run(
        ["node", "-e", program],
        input=json.dumps(raw),
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    return json.loads(result.stdout)


class Tests(unittest.TestCase):
    def test_sudoku(self):
        trace = json.loads((HERE / "observed.json").read_text())
        rows = trace["data"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(study.make(rows), trace)
        self.assertEqual(
            [x["usd_micros"] for x in trace["totals"].values()], [5698912, 5585456]
        )
        for r in rows:
            self.assertEqual(
                r["usd_micros"], r["input"] * 4 + (r["thinking"] + 94) * 20
            )
            self.assertLess(r["update_ms"], r["elapsed_ms"])
        self.assertEqual(len(trace["sweep"]), 21)
        all_counts = [
            r["counts"] for r in trace["sweep"] for _ in range(r["start"], r["to"] + 1)
        ]
        self.assertEqual(len(all_counts), 900)
        self.assertEqual(sum(x[:2] != x[2:] for x in all_counts), 110)
        self.assertEqual(all_counts[399], [1, 3, 1, 1])
        self.assertEqual(all_counts[419], [2, 3, 2, 3])
        self.assertEqual(all_counts[899], [5, 5, 5, 5])

    def test_invented(self):
        rows = prep.read(HERE / "examples/attempts.ndjson")
        csv = (HERE / "examples/attempts.csv").read_text()
        self.assertEqual(prep.dump(rows), csv)
        result = prep.score(rows, 10000)
        self.assertEqual(result["before"]["total_units"], 3506584)
        self.assertEqual(result["after"]["total_units"], 3315240)
        self.assertEqual(result["after_needed_to_match_unit_cost"], 4)
        self.assertEqual(result["before_only"], 2)
        self.assertEqual(result["after_only"], 1)
        self.assertEqual(result["neither"], 1)
        self.assertEqual(prep.score(rows, 12000)["after_only"], 2)
        self.assertEqual(prep.score(rows, 19599)["after"]["delivered"], 5)
        self.assertEqual(prep.score(rows, 19600)["after"]["delivered"], 6)
        self.assertEqual(prep.score(rows, 1)["after_needed_to_match_unit_cost"], None)
        self.assertEqual(
            [result] * 3,
            batch(
                [
                    (t, 10000)
                    for t in (csv, "\ufeff" + csv.replace("\n", "\r\n"), csv.strip())
                ]
            ),
        )

    def test_reject(self):
        raw = json.loads(
            (HERE / "examples/attempts.ndjson").read_text().splitlines()[0]
        )
        for rm in prep.FIELDS["usage"]:
            bad = dict(raw, usage={k: v for k, v in raw["usage"].items() if k != rm})
            self.assertRaises(ValueError, prep.convert, bad)
        for bad in [
            dict(raw, x=0),
            {},
            [],
            dict(raw, usage=dict(raw["usage"], total_tokens=21)),
            dict(raw, usage=dict(raw["usage"], total_tool_use_tokens=1)),
            dict(raw, usage=dict(raw["usage"], total_tool_use_tokens=False)),
        ]:
            self.assertRaises(ValueError, prep.convert, bad)
        self.assertRaises(ValueError, prep.strict_object, [("q", 1), ("q", 2)])
        text = (HERE / "examples/attempts.csv").read_text()
        rows = prep.read(HERE / "examples/attempts.ndjson")
        tests = [
            text.replace("run", "Run"),
            text.replace(",1,", ",01,", 1),
            text.replace("before", "=1"),
            text.replace("before", " before"),
            text + "\n",
            text.replace(",1,", ",1.0,", 1),
            text.replace("run", "x,run"),
            text.replace("run", "«run»"),
            "1" * 4000001,
        ]
        for i, k, val in [
            (0, 1, 0),
            (0, 1, 200),
            (0, 0, "after"),
            (0, 2, 2),
            (0, 5, 8193),
            (0, 6, 0),
            (0, 3, 86400001),
            (0, 7, -1),
            (0, 8, 2),
            (7, 8, 1),
            (8, 2, 3),
            (8, 3, 301),
            (8, 6, 2000001),
        ]:
            buf = [r[:] for r in rows]
            buf[i][k] = val
            self.assertRaises(ValueError, prep.dump, buf)
            tests.append(
                prep.HEADER + "\n" + "\n".join(",".join(map(str, row)) for row in buf)
            )
        self.assertEqual(batch([(s, 50) for s in tests]), [None] * len(tests))

    def test_variation(self):
        rng = random.Random(38052)
        samples = []
        expected = []
        for _ in range(2500):
            workload = []
            truth = []
            n = rng.randrange(1, 11)
            ms = rng.randrange(1, 100001)
            for side in prep.RUNS:
                order = list(range(1, n + 1))
                rng.shuffle(order)
                cost = 0
                wins = set()
                for ident in order:
                    elapsed = 0
                    for j in range(1, 1 + rng.randrange(1, 5)):
                        a = rng.randint(1, 2000000)
                        c = rng.randrange(a + 1)
                        b = rng.randint(1, 2000000)
                        t = rng.randint(0, 2000000)
                        success = rng.randrange(2)
                        elapsed += rng.randrange(60000)
                        workload.append([side, ident, j, elapsed, a, c, b, t, success])
                        cost += 2 * (20 * a - 19 * c + 100 * (b + t))
                        if success and elapsed <= ms:
                            wins.add(ident)
                        if success:
                            break
                truth.append((cost, wins))
            result = prep.score(workload, ms)
            for i, k in enumerate(prep.RUNS):
                self.assertEqual(result[k]["total_units"], truth[i][0])
                self.assertEqual(result[k]["delivered"], len(truth[i][1]))
            self.assertEqual(result["both"], len(truth[0][1] & truth[1][1]))
            self.assertEqual(result["before_only"], len(truth[0][1] - truth[1][1]))
            need = result["after_needed_to_match_unit_cost"]
            if need is not None:
                goal = truth[1][0] * len(truth[0][1])
                self.assertTrue((need - 1) * truth[0][0] < goal <= need * truth[0][0])
            samples.append((prep.dump(workload), ms))
            expected.append(result)
        self.assertEqual(batch(samples), expected)


if __name__ == "__main__":
    unittest.main()
