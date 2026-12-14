"""Run after saving your own counts separately. Tests use examples only."""

from pathlib import Path
from io import StringIO
import unittest
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from summarize import aggregate, emit, BadRecord  # noqa: E402


class SummaryTest(unittest.TestCase):
    def test_marginals(self):
        for key in ["answer-on-short", "answer-on-long"]:
            with (BASE / "examples" / f"{key}.csv").open() as stream:
                m = aggregate(stream)
            self.assertEqual([sum(x) for x in zip(*m)], [2, 256001, 13000])

    def test_exact(self):
        a = StringIO()
        with (BASE / "examples" / "boundary.csv").open() as f:
            emit(aggregate(f), a)
        self.assertEqual(a.getvalue(), (BASE / "examples" / "summary.csv").read_text())
        self.assertEqual(
            aggregate(StringIO("\ufeffprompt_tokens,completion_tokens\r\n 5 , 0 \r\n"))[
                0
            ],
            [1, 5, 0],
        )

    def test_invalid(self):
        header = "prompt_tokens,completion_tokens\n"
        for s in [
            "text,more\n2,3",
            header,
            header + "0,2",
            header + "1,4\n1,=1",
            header + "1,02",
            header + "1,0,0",
            header + "1,1000001",
            header + "1," + "3" * 150,
        ]:
            with self.assertRaises(BadRecord):
                aggregate(StringIO(s))


if __name__ == "__main__":
    unittest.main()
