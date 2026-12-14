"""Post-plan bounds, holding the number of cached input tokens fixed per week."""

import argparse
import csv
import json
from pathlib import Path


def envelope(week, rate):
    # A single weekly integer token budget rounded to nearest, half up.
    u, v, w = week["bands"]
    left = u[1] + v[1]
    right = w[1]
    total = left + right
    h = (2 * total * rate + 100) // 200
    minimum_long = max(0, h - left)
    maximum_long = min(right, h)
    assert minimum_long <= maximum_long
    r = week["prices"]["R"]["actual"]

    def cost(long_hits):
        # From scratch using both published implicit-hit rates
        new = (left - (h - long_hits)) * 20 + (h - long_hits) * 4
        new += (right - long_hits) * 60 + long_hits * 12
        new += 80 * (u[2] + v[2]) + 240 * w[2]
        assert new == r - 16 * (h - long_hits) - 48 * long_hits
        return new

    high = cost(minimum_long)
    low = cost(maximum_long)
    assert high >= low
    return [h, minimum_long, maximum_long, high, low]


def run(results, output):
    d = json.loads((results / "results.json").read_text(encoding="utf-8"))
    with (output / "cache.csv").open("w", encoding="utf-8", newline="") as file:
        write = csv.writer(file, lineterminator="\n")
        write.writerow(
            [
                "scope",
                "weekly_percent",
                "hits",
                "min_long_hits",
                "max_long_hits",
                "max_cost_e7",
                "min_cost_e7",
                "old_cost_e7",
                "min_long_hits_no_increase",
            ]
        )
        for scope in ("outer", "including_nested"):
            for subset in ("base", "size_check"):
                a = d[scope + "_sum"][subset]["prices"]["A"]["actual"]
                r = d[scope + "_sum"][subset]["prices"]["R"]["actual"]
                for rate in range(101):
                    values = [envelope(g[subset], rate) for g in d[scope].values()]
                    h, small, large, high, low = [sum(k) for k in zip(*values)]
                    assert (
                        high == r - 16 * h - 32 * small
                        and low == r - 16 * h - 32 * large
                    )
                    wanted = max(small, (r - 16 * h - a + 31) // 32)
                    answer = wanted if wanted <= large else "unreachable"
                    if answer != "unreachable":
                        assert r - 16 * h - 32 * wanted <= a
                        assert wanted == small or r - 16 * h - 32 * (wanted - 1) > a
                    if rate == 20:
                        print(
                            scope,
                            subset,
                            h,
                            small,
                            large,
                            answer,
                            [(v / a - 1) * 100 for v in (high, low)],
                        )
                    write.writerow(
                        [
                            scope + "_" + subset,
                            rate,
                            h,
                            small,
                            large,
                            high,
                            low,
                            a,
                            answer,
                        ]
                    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    run(args.results, args.output)
