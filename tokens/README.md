# Same 20% cache hit rate. Higher bill?

[Move the hits](https://tryu-ai.github.io/same-total/tokens/) · [Check my counts](https://tryu-ai.github.io/same-total/tokens/#check) · [Check a trial](https://tryu-ai.github.io/same-total/tokens/#pilot) · [中文](README.zh.md)

**[Who pays the $47.50?](https://tryu-ai.github.io/same-total/tokens/assign/)** The same 15M tokens could cost one team $3 or $37.50. [Check two CSVs](https://tryu-ai.github.io/same-total/tokens/assign/#checker) and find the missing counter. [Replay 16 weeks of public requests](https://tryu-ai.github.io/same-total/tokens/assign/#weeks).

**[Gemini 4 · Five correct. How many on time?](https://tryu-ai.github.io/same-total/tokens/switch/)**　One public Sudoku at 400 seconds. Server timestamps give 1 vs 3, the first completed polls give 1 vs 1. [Compare six paired tasks](https://tryu-ai.github.io/same-total/tokens/switch/#demo-10000) · [Check your own](https://tryu-ai.github.io/same-total/tokens/switch/#check) · [Sources and limits](switch/README.md)

**[Gemini 4 · Same hit rate. Should both write?](https://tryu-ai.github.io/same-total/tokens/cache/)**　A hypothetical change to prefix sharing flips the coding result from −6.91% to +3.99%. [Check two columns](https://tryu-ai.github.io/same-total/tokens/cache/#check) · [Replay and limits](cache/README.md)

**[Pricier calls. A cheaper week?](https://tryu-ai.github.io/same-total/tokens/week/)**　On a 16-week trace, modeled cost per call and per active account diverged in 5 of 15 comparisons. [Hold accounts fixed](https://tryu-ai.github.io/same-total/tokens/week/#both) · [Check four rows](https://tryu-ai.github.io/same-total/tokens/week/#check) · [Prepare Copilot credits offline](week/README.md)

Applying two Qwen price schedules to the same public lengths, a hypothetical 20% weekly input hit rate can mean a **12.78% increase** or a **5.46% decrease**. The missing number is how many implicit cache hits came from calls with more than 256,000 input tokens.

[![Price bounds when the same number of hits is assigned to shorter or longer requests](preview.png)](https://tryu-ai.github.io/same-total/tokens/)

## The migration

The [November 30 notice](https://www.aliyun.com/notice/118917) lists `qwen-plus-2025-12-01` for retirement and recommends `qwen3.7-plus`. See the [current schedule](https://help.aliyun.com/zh/model-studio/model-depreciation). New sales are scheduled to end December 30, 2026 and service March 1, 2027. Confirm the deployment, region and effective dates. This independent exercise uses mainland China prices only.

[Rates checked December 14, 2026](https://help.aliyun.com/zh/model-studio/model-pricing). North China 2 (Beijing), real-time non-thinking, CNY per million tokens. One K in this table is 1,000. Each call's **entire input** selects one rate pair for its input and output.

| Total input per call | Old input / output | Replacement input / output | Replacement implicit hit |
|---|---:|---:|---:|
| 1 through 128,000 | 0.8 / 2 | 2 / 8 | 0.4 |
| 128,001 through 256,000 | 2.4 / 20 | 2 / 8 | 0.4 |
| 256,001 through 1,000,000 | 4.8 / 48 | 6 / 24 | 1.2 |

The [old snapshot](https://help.aliyun.com/zh/model-studio/qwen-plus) differs from the rolling alias in cache support. If your old service had cache hits or discounts, enter the verified input and output charges for the exact same calls instead. See the [replacement rates](https://help.aliyun.com/zh/model-studio/qwen3-7-plus), [cache policy](https://help.aliyun.com/zh/model-studio/context-cache) and [billing details](https://help.aliyun.com/zh/model-studio/bill-query-and-cost-management). Price reductions and implicit cache rates are separate scenarios. Explicit writes, batch, plans, free allowances, credits, tool fees, tax and invoice rounding are outside this calculator.

## Use it offline

1. Open [index.html](index.html) on your device. Swap the two example answers. Both length histograms remain unchanged. Pairing 12,000 output tokens with the longer input changes which fee is lower. This is a constructed example.
2. Use one row per billed call, including retries and zero-output calls. Restrict the period, region, model and mode to comparable records. Use total input including cached tokens. Paste or load only `prompt_tokens,completion_tokens` as shown in [boundary.csv](examples/boundary.csv). The browser accepts at most 4 MB and 200,000 rows. No prompts, IDs or keys. Opening a hosted page contacts its host. The calculator loads locally, with no background connections, uploads or telemetry.
3. For large logs, run `python3 summarize.py examples/boundary.csv > bands.csv` with Python 3.11 or later. Paste [the resulting three rows](examples/summary.csv). The script also accepts a dash for standard input. It expects an exact header, UTF-8 and plain unsigned decimal integers with no quotes, extra columns, leading zeros or thousands separators. Bad rows stop the calculation. Keep zero rows for empty bands. Arithmetic limits are 1 to 1,000,000 inputs, 0 to 1,000,000 outputs and up to one billion requests per summary. Verify actual per-call model limits separately.
4. For a list-price cache scenario, supply the new model's total number of implicit hits. Leave the long-input share blank to see the range, or enter the subset of hits on inputs over 256,000. The three-row export includes only per-band call, input and output totals. Cache counts, prices and raw rows are excluded. The printed check includes aggregate amounts and settings. Treat these files as sensitive.
5. Test the same tasks with the same acceptance rule under both models. Include every attempt and tool fee. Compare cost per pass, inspect newly failed tasks and check how much extra review would consume the saving. The 100-task trial example is fictional.

Three rows suffice for these boundaries. New boundaries require regrouping the individual lengths. Retain authorized source records separately. This tool cannot reconstruct a missing cache split.

## What happened in 16 weeks

At fixed lengths and no cache, the rough estimate uses one band chosen by the mean input of each week. The reference selects a band per request. Each column compares its own summed replacement fees with its own summed old fees, before rounding. The P case applies a hypothetical flat 20% reduction to replacement prices only. Verify any promotion against your account.

| New schedule | From weekly means | From individual calls | Weeks with reversed direction |
|---|---:|---:|---:|
| R at list | −13.09% | +22.27% | 9 / 16 |
| P at 80% of list | −30.48% | −2.18% | 0 / 16 |

Across the included outer requests, old list cost is ¥703,907.56. Replacement list cost is ¥860,693.61. Break-even is 81.78% of replacement list. Replacing 1,000 with 1,024 for K assigns 20,902 requests to a different band. Neither fees nor model performance were observed. Re-tokenization, extra reasoning, outputs, retries, actions and quality can all change on a real migration.

- The [FreeInference release](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1) covers May 17 through September 5, 2026. A total of 12,002 outer sessions contained 1,186,582 top-level requests. Four failed the count filter, and 325 exceeded the price schedule. We retain 1,186,253 requests, including 4,363 with zero outputs. Adding 35,617 nested requests gives 8 direction errors at list. Restricting input to 990,000, output to 32,768 and total to one million leaves 1,186,065 outer requests and 9 direction errors.
- All 269,681 calls in the [four Qwen-Bailian traces](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912) fell in the lowest band. The mean was sufficient there. Within each FreeInference week, changing the output pairing alone never reversed the list ordering. Neither sample estimates market prevalence.
- The cache exercise is a post-plan sensitivity, separate from the no-cache comparison. For each week, round that week's input total times 20% to an integer. Allocate the resulting hits to one side of the 256,000 boundary first, up to the available input capacity. If `H` counts all hits and `L` counts hits above the boundary, the replacement list fee falls by `(1.6 H + 3.2 L) / 1,000,000` CNY. At least 28,109,060,951 of 41,773,159,626 hits need to come from longer inputs to avoid a cost increase. Bounds ignore actual prefix reuse, eligibility, expiry and serving constraints. The local calculator uses a single period, while the opening example applies separate weekly limits.
- The [first plan](study/plan.md) compares A with B, an alternative historical schedule. The [additional plan](study/migration.md) adds R, the actual suggested replacement, and P before cost calculations. The two hashes are local checksums. One service over time cannot stand in for independent buyers.

## Reproduce the counts

The browser and the small CSV reducer require no package installation. For the separate study, Python 3.11+, curl, PyArrow and DuckDB are needed. The fetcher checks pinned source revisions and file identities before analysis. Allow approximately 450 MB for the 52 public files. Use an empty input directory outside the public package.

```sh
python3 -m venv ../study-env
. ../study-env/bin/activate
python3 -m pip install -r study/requirements.txt
python3 study/fetch.py ../public-traces
python3 study/replay.py ../public-traces ../recomputed
python3 study/verify.py ../public-traces ../recomputed
python3 study/cache.py ../recomputed ../recomputed
cmp study/results.json ../recomputed/results.json
cmp study/workloads.csv ../recomputed/workloads.csv
cmp study/cache.csv ../recomputed/cache.csv
```

The main analysis projects only prompt and completion counts and their nesting in the public viewer. For each week, the top-level session count matches its manifest. Across all weeks, the number of requests including children matches the publisher's processed count of 1,222,199. DuckDB queries the public inputs again, including nested requests, independently of the Python traversal. The verifier also checks the permutation bounds using 165,564 small assignments.

- [Workload totals](study/workloads.csv) are CNY. `A` is the old snapshot, `B` uses the separate `qwen3.5-plus-2026-02-15` rate schedule, `R` is the suggested replacement and `P` is R at 80%. `mean` uses one band for the whole week or comparison trace. The sums of weekly estimates preserve week boundaries.
- [Full tables](study/results.json) use integer units of 0.0000001 CNY. The `actual` field names the **per-request arithmetic** at the listed rates. There is no measured bill. `bands` holds calls, input and output per input band. `delta` subtracts the second named fee from the first. `low` and `high` are the rearrangement bounds. `lower_equal_higher` groups calls by whether R costs less than, the same as, or more than A.
- [Cache bounds](study/cache.csv) use the same integer cost units for columns ending in `_e7`. `min_long_hits_no_increase` is the minimum feasible long-input hit count for the new fee to be at most the old fee. `unreachable` means even the most favorable allocation costs more.

Rebuild the pages with `python3 build.py`, or check them with `python3 build.py --check`. Run `python3 tests/summary.py` and `node tests/fees.cjs` for arithmetic. Optional browser tests use Playwright for Python with a local Chromium build. Run `python3 tests/browser.py` or add `--channel chrome` to use an installed Chrome.

## Attribution

Weekly and band counts are derived by filtering and aggregating provider lengths from William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang (2026). [Dataset](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1) · [A Large-Scale Characterization of Human-Driven Agentic Workloads](https://arxiv.org/abs/2612.11778) · [A Year in LLM Serving](https://arxiv.org/abs/2608.13573) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Qwen-Bailian comparison traces use Apache 2.0. No individual traces are redistributed. Original code uses [Apache 2.0](../LICENSE). See the [credits](../NOTICE). No endorsement is implied.
