"""Describe weekly active labels, sessions and fixed-price requests.

There is no model switch in this calculation. Labels stay in memory.
Run from this directory, passing the same raw folder as replay.py.
"""

from __future__ import annotations
import argparse
import csv
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import pyarrow.parquet as pq

from fetch import LOCK, ROOT, check

RATES = {"R": ((20, 80), (20, 80), (60, 240)), "A": ((8, 20), (24, 200), (48, 480))}
TYPES = ("base", "size")
MONEY = 10_000_000
LABEL_KEYS = ("active", "sessions", "calls", "A", "R")
COLUMNS = ["user_id"] + [
    "requests.list.element.provider_tokens." + k
    for k in ("prompt", "completion", "cached")
]


def grouped(path):
    # A retained outer row is one session. Only three count fields are imported.
    groups = {key: defaultdict(Counter) for key in TYPES}
    labels = set()
    nrows = 0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=128, columns=COLUMNS):
        assert batch.schema.names == ["user_id", "requests"]
        for account, requests in zip(
            batch.column(0).to_pylist(), batch.column(1).to_pylist(), strict=True
        ):
            assert isinstance(account, str) and account.strip()
            labels.add(account)
            nrows += 1
            used = set()
            for rec in requests or []:
                t = (rec or {}).get("provider_tokens") or {}
                x, y, c = map(t.get, ("prompt", "completion", "cached"))
                if not (
                    type(x) is int and type(y) is int and 0 < x <= 1_000_000 and y >= 0
                ):
                    continue
                band = (x > 128_000) + (x > 256_000)
                for tier in TYPES:
                    if tier == "size" and (
                        x > 990_000 or y > 32_768 or x + y > 1_000_000
                    ):
                        continue
                    u = groups[tier][account]
                    if tier not in used:
                        u["sessions"] += 1
                        used.add(tier)
                    u["calls"] += 1
                    u["in"] += x
                    u["out"] += y
                    u["reported"] += int(c is not None)
                    if type(c) is int and 0 <= c <= x:
                        u["with_cache_field"] += 1
                        u["cache_field_inputs"] += x
                        u["reported_cached"] += c
                    for plan, v in RATES.items():
                        a, b = v[band]
                        u[plan] += a * x + b * y
    return labels, nrows, groups


def totals(group, plan, keep=None, drop=False):
    if keep is None:
        keep = set(group)
    if drop:
        largest = max(group[u][plan] for u in keep)
        keep = {u for u in keep if group[u][plan] < largest}
    result = Counter()
    for u in keep:
        result.update(group[u])
    return dict(
        active=len(keep),
        sessions=result["sessions"],
        calls=result["calls"],
        e7=result[plan],
    )


def sign(a, b):
    return (a > b) - (a < b)


def changes(a, b):
    if not a["active"] or not b["active"]:
        return None
    x, y = a["e7"], b["e7"]
    out = {k: sign(y * a[k], x * b[k]) for k in ("active", "sessions", "calls")}
    out["total"] = sign(y, x)
    assert all(a[k] > 0 and b[k] > 0 for k in ("calls", "active", "sessions", "e7"))
    return out


def compare(a, b, plan, drop=False):
    return changes(totals(a, plan, drop=drop), totals(b, plan, drop=drop))


def conflicts(items, x, y):
    valid = [r for r in items if r is not None]
    counts = dict(n=len(valid), opposite=0, down_up=0, up_down=0, same=0, tie=0)
    for r in valid:
        a, b = r[x], r[y]
        if a * b < 0:
            counts["opposite"] += 1
            counts["down_up" if a < 0 else "up_down"] += 1
        else:
            counts["tie" if a * b == 0 else "same"] += 1
    assert counts["n"] == counts["opposite"] + counts["same"] + counts["tie"]
    return counts


def compare_weeks(weeks, groups, price):
    allweeks = [totals(g, price) for g in groups]
    allchanges = [compare(a, b, price) for a, b in zip(groups, groups[1:])]
    dropped = [compare(a, b, price, True) for a, b in zip(groups, groups[1:])]
    pairs = []
    matched = []
    vsall = []
    for j, (a, b) in enumerate(zip(groups, groups[1:])):
        persist = set(a).intersection(b)
        report = None
        signs = None
        if len(persist) >= 10:
            prior = totals(a, price, persist)
            following = totals(b, price, persist)
            signs = changes(prior, following)
            report = {"earlier": prior, "later": following, "signs": signs}
            vsall.append(
                dict(overall=allchanges[j]["active"], same_keys=signs["active"])
            )
        matched.append(signs)
        pairs.append(
            dict(
                earlier=weeks[j],
                later=weeks[j + 1],
                signs=allchanges[j],
                without_largest=dropped[j],
                common=report,
            )
        )
    return dict(
        weekly=allweeks,
        intervals=pairs,
        counts=dict(
            calls_active=conflicts(allchanges, "calls", "active"),
            calls_sessions=conflicts(allchanges, "calls", "sessions"),
            calls_total=conflicts(allchanges, "calls", "total"),
            drop_calls_active=conflicts(dropped, "calls", "active"),
            common_calls_active=conflicts(matched, "calls", "active"),
            overall_common=conflicts(vsall, "overall", "same_keys"),
        ),
    )


def analyze(raw):
    check(raw)
    weeks = [w["week"] for w in LOCK["weeks"]]
    assert weeks == sorted(set(weeks)) and len(weeks) == 16
    groupmap = {k: [] for k in TYPES}
    names = set()
    eligible = set()
    rows = 0
    cache = Counter()
    active_set_sizes = []
    with (ROOT / "workloads.csv").open(encoding="utf8") as f:
        ref = {r["period"]: r for r in csv.DictReader(f) if r["source"] == "outer"}
    for w in weeks:
        labels, n, groups = grouped(raw / (w + ".parquet"))
        names.update(labels)
        rows += n
        eligible.update(groups["base"])
        active_set_sizes.append(len(groups["base"]))
        for label in TYPES:
            groupmap[label].append(groups[label])
        s = Counter()
        for rec in groups["base"].values():
            s.update(rec)
        for j, k in (("calls", "requests"), ("in", "inputs"), ("out", "outputs")):
            assert s[j] == int(ref[w][k])
        for plan in RATES:
            assert s[plan] == Decimal(ref[w][plan + "_CNY"]) * MONEY
        cache.update(s)
    acc = {
        k: cache[k]
        for k in (
            "calls",
            "in",
            "reported",
            "with_cache_field",
            "cache_field_inputs",
            "reported_cached",
        )
    }
    out = dict(
        unit="1e-7 CNY",
        weeks=weeks,
        all_rows=rows,
        all_distinct_labels=len(names),
        retained_labels=len(eligible),
        labels_repeat=sum(active_set_sizes) > len(eligible),
        gateway_cache_field=acc,
    )
    if not out["labels_repeat"]:
        print("No repeated account labels. Matched analysis unavailable.")
    for t in TYPES:
        out[t] = {
            p: compare_weeks(weeks, groups, p)
            for p in RATES
            for groups in [groupmap[t]]
        }
    return out


def save(data, folder):
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "weeks.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )
    with (folder / "weeks.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "week",
                "filter",
                "fixed_price",
                "active_labels",
                "sessions",
                "requests",
                "CNY",
            ]
        )
        for t in TYPES:
            for p in RATES:
                for week, obj in zip(data["weeks"], data[t][p]["weekly"], strict=True):
                    writer.writerow(
                        [
                            week,
                            t,
                            p,
                            obj["active"],
                            obj["sessions"],
                            obj["calls"],
                            f"{Decimal(obj['e7']) / MONEY:.7f}",
                        ]
                    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("raw", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    a = cli.parse_args()
    result = analyze(a.raw)
    save(result, a.out)
    print({k: v for k, v in result.items() if k not in ("base", "size", "weeks")})
    for key in TYPES:
        for p in RATES:
            print(
                key,
                p,
                {
                    k: (v["opposite"], v["down_up"], v["n"])
                    for k, v in result[key][p]["counts"].items()
                },
            )
    for i, r in enumerate(result["base"]["R"]["intervals"]):
        if r["signs"]["calls"] * r["signs"]["active"] < 0:
            print(
                i,
                r["later"],
                r["signs"],
                r["without_largest"],
                (r["common"] or {}).get("signs"),
            )
