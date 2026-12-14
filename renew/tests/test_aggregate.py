"""Run from the renew directory with python3 -m unittest discover -s tests."""

import statistics
import unittest
from pathlib import Path
from random import Random
from aggregate import fold, Invalid, HEADER


class Totals(unittest.TestCase):
    def test_zero_buyers_retained(self):
        with (Path(__file__).parents[1] / "example.csv").open() as f:
            t, c = fold(f)
        for (label, n, s, sd), values in [(t, [8, 0, -1, -2]), (c, [11, 3, 0, 0])]:
            self.assertEqual(n, 4)
            self.assertAlmostEqual(float(s), sum(values))
            self.assertAlmostEqual(float(sd), statistics.stdev(values), places=6)

    def test_zero_spread_is_not_an_error_in_export(self):
        r = [HEADER] + [f"{i},{arm},0,0,0,0" for i, arm in enumerate("TTCC")]
        self.assertEqual(fold(r)[1], ("C", 2, "0.00", "0.000000"))

    def test_bad_rows_and_leaks(self):
        records = [
            HEADER,
            "unit1,T,0,0,1,0",
            "unit2,T,5,1,0,0",
            "unit3,C,0,0,0,0",
            "unit4,C,0,0,0,0",
        ]
        for row in [
            "unit1,C,1,0,0,0",
            "not valid,0,0,0,0,1",
            "private,T,0,1,0,0",
            "private,T,0,0,0.001,0",
            "private,t,0,0,0,0",
            "private,T,=5,0,0,0",
            "private,C,0,0,0,-1",
            "",
            "private,C,0,0,0,",
            "unit6,C,0,0,0,0,0",
        ]:
            with self.subTest(row=row):
                with self.assertRaises(Invalid) as e:
                    fold(records + [row])
                self.assertNotIn("private", str(e.exception))
                self.assertNotIn("unit1", str(e.exception))
        for bad in [[], records[1:], records[:4]]:
            with self.assertRaises(Invalid):
                fold(bad)

    def test_rounding_and_variance(self):
        rng = Random(20261214)
        for n in (2, 10, 500, 15000):
            rows = [HEADER]
            sample = {"T": [], "C": []}
            for arm in "TC":
                for k in range(n):
                    g = rng.randrange(0, 100000)
                    vals = [
                        g,
                        rng.randrange(g + 1),
                        rng.randrange(4000),
                        rng.randrange(3000),
                    ]
                    rows.append(
                        f"{arm}{k},{arm}," + ",".join(f"{x / 100:.2f}" for x in vals)
                    )
                    sample[arm].append(g - sum(vals[1:]))
            for arm, count, s, sd in fold(rows):
                self.assertEqual(count, n)
                self.assertEqual(round(float(s) * 100), sum(sample[arm]))
                self.assertAlmostEqual(
                    float(sd), statistics.stdev(sample[arm]) / 100, places=6
                )


if __name__ == "__main__":
    unittest.main()
