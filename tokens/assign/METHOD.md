# How the two allocations are found

For team `i` and meter `j`, let `x[i,j]` be a nonnegative integer. Its row must sum to the team count `q[i]` and its column must sum to billed quantity `c[j]`. An observed cell is an equality, including an observed zero. The rate `p[j]` is that meter's amount divided by its quantity. Given one team, minimize and maximize the dot product of its row with the rates.

This calculation assumes tokens can move independently wherever no exact count is supplied. It does not impose hidden per-request, bundle or eligibility constraints. The endpoints are attainable under this model. Real-world constraints may narrow the range. Endpoints for different teams do not generally coexist.

## Building a feasible table

1. Remove every fixed cell from its two margins. Forbid those edges. Reject negative margins and unequal totals.
2. Fill the remaining rows in sequence. For a chosen row and starting meter, use any free capacity there. When it is full, find a path to a meter that still has room. The path alternates between a meter, a different team holding movable units there, and another allowed meter. Move the largest feasible integer quantity along that path. The path preserves each prior team total. Breadth-first search can reroute earlier moves.
3. An unsatisfied row with no such path has no completion. If a completion existed, its difference from the current partial allocation would include an augmenting path from the unfilled row to unused capacity. This is the integral transportation problem with fixed cells removed.

## Getting the endpoints

Remove just the chosen team's movable row from a feasible table. Leave the other rows assigned. Try the chosen team's eligible meters from least to greatest price. Fill by the same augmenting paths. For the upper endpoint reverse the order.

One way to see optimality is to add a source into this one row and a sink after meters with spare capacity. Only the first step out of that row has cost. Any simple augmenting path avoids revisiting that row and so costs exactly the price of its starting meter. Reassignments of the other teams have cost zero. Each search uses the cheapest available path, including residual edges. Once a cheaper meter has no path to spare capacity, its reachable set has no spare capacity or outgoing residual edge. An augmentation starting elsewhere cannot pass through it on the way to free space. Thus it stays blocked.

Equivalently, every improvement to the final row would need a residual cycle taking a unit from a dearer meter to a cheaper one. Among other teams that would give a path from the cheaper meter to a later selected meter, contradicting the blocked set above. Ties may leave multiple equally priced allocations. We retain one witness per endpoint. A zero-width interval establishes the cost only.

Parsing uses integer token counts. Decimal charges are scaled by 10 to the twelfth power. The least common multiple of the meter quantities makes every rate an integer in a common monetary denominator. Costs, order, widths and ties are calculated with BigInt. No binary floating-point sorting or tolerance is needed. The volume policy additionally divides by the pool total.

## Which one reading to add

After removing fixed cells, consider the selected team's remaining quantity `q` and the residual capacities of its eligible meters. Ignore restrictions on other unfinished rows for the moment. If we learn the team's count in meter `j`, its contribution becomes fixed. The remaining quantity `y` to be placed in the other eligible meters lies between `max(0, q − c[j])` and `min(q, C)`, where `C` is their total residual capacity.

Let `D(y)` be the most expensive possible allocation of `y` units in those meters minus the cheapest allocation. Adding one unit changes the upper cost by the next dearest price and the lower cost by the next cheapest. The difference therefore has nonincreasing first differences. Taking the complement of a selection also gives `D(y) = D(C − y)`. The largest remaining width occurs at a feasible integer nearest half of `C`. Computing that one width per candidate suffices.

If other unfinished rows have no restrictions on residual units, every such selection can be completed, so this is the exact worst case. With other pinned cells, relaxing those restrictions can only increase the attainable width. Cap this bound at the current exact width. Recommend a cell only for a guaranteed decrease. For equal bounds choose the higher price, then the original order. With extra constraints, a different cell might do better in practice. The recommendation protects one team, and the replay in the article answers a separate question about historical allocation errors.

## Reproduction

Run from `tokens/assign`. Python 3.10+ and Node.js 20+ suffice for the tool. Test optional packages in an isolated environment. The examples use no private logs.

```sh
python3 build.py --check
node tests/brute.cjs
node tests/export.cjs
python3 tests/test_focus.py
python3 tests/test_usage.py
```

The independent small-table oracle enumerates complete integer matrices. The fixed seed generated 7,217 feasible and 1,193 infeasible cases. It checks 42,470 extrema and their full witnesses, including zeros, equal prices and pinned cells. For 9,648 recommendations it enumerates possible readings and verifies the guaranteed upper bound. The browser check uses Playwright with Chromium, Firefox and WebKit. Use `python3 tests/browser.py` after installing those engines, or pass `--channel chrome` for an existing Chrome. [Link previews](tests/cards.py) use the same HTML at a fixed size.

### FOCUS examples

Use the [pinned tree](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/tree/09d09ab07fbbb098eea09452222154c5d14eb407/specification/data) and preserve its paths in a local folder. The [manifest](study/source.json) includes SHA-256 hashes for all ten CSVs in the three AI example directories. Replace `FOCUS_ROOT` below with the local checkout root. No network is used by the script.

```sh
python3 study/focus_cases.py FOCUS_ROOT > cases-replayed.json
cmp study/cases.json cases-replayed.json
```

All 33 rows are accounted for in either basis, across 13 separate token groups. In one file the $500,000 commitment is a purchase. Usage rows show $0 billed and $50 effective. In a different file a $6 storage charge is measured in token-hours. These examples are independent and sometimes describe alternatives. Do not combine their dollar totals.

### Weekly traces

The [design](study/plan.md) explains the input filters, earlier exposure, denominator and controls. Use Python 3.11+ with PyArrow 26.0.1. Put the 16 weekly Parquet files from the [pinned viewer folder](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1/viewer/traces) in a local folder. The scripts verify them against the [existing source manifest](../study/sources.json). Replace `TRACE_ROOT` with that folder.

```sh
python3 study/replay.py TRACE_ROOT > trace-replayed.json
cmp study/trace.json trace-replayed.json
python3 tests/replay_audit.py TRACE_ROOT
```

The main replay uses exact fractions and counts half the absolute difference. The second implementation flattens the columns with Arrow, groups them independently and counts just the positive transfers using integer cross products. Both check all five price sets and all weeks. Only aggregate counts and modeled shares are published.
