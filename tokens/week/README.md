# Which average fell?

[Replay all 15 comparisons](https://tryu-ai.github.io/same-total/tokens/week/) · [Keep the same accounts](https://tryu-ai.github.io/same-total/tokens/week/#both) · [Check my totals](https://tryu-ai.github.io/same-total/tokens/week/#check) · [中文](README.zh.md)

[![First opposing pair. More per call and less per active account](preview.png)](https://tryu-ai.github.io/same-total/tokens/week/)

A weekly AI review can start with just four rows. Two cover all active accounts, and two track the accounts present in **both** weeks. The tool compares total usage cost, cost per unit and cost per account, shows which groups changed the total, and prints a one-page budget check. [Download the page](https://raw.githubusercontent.com/tryu-ai/same-total/main/tokens/week/index.html) to work offline. No installation or API access is needed for the calculator.

## Try one decision

Start with the weeks beginning June 14 and 21, 2026. Public request lengths are replayed at one fixed Beijing tariff, in CNY. Prices, account labels and windows are held to the same definition. These are simulated costs.

| Scope | Week one accounts | Week two accounts | Cost per account, week one | Week two | Change |
|---|---:|---:|---:|---:|---:|
| All active | 23 | 50 | 254.73 | 177.22 | −30.43% |
| In both | 19 | 19 | 305.84 | 324.63 | +6.14% |

Would you reduce the budget for returning accounts? The same 19 labels made 35,177 calls and then 40,854. Even though their cost per call fell 8.61%, their average spend increased. **Only 1 of 11** eligible comparisons reversed the direction of these two account averages. This example shows why it can help to check. It gives no estimate of prevalence for another team. [Airbnb and AWS](https://aws.amazon.com/blogs/machine-learning/how-airbnb-uses-cost-per-task-to-operate-coding-agents-on-amazon-bedrock/) describe a separate rollout where request volume and cost both moved. Our data contain no rollout.

## Bring only totals

Work with approved exports on a trusted machine. Review offline in a browser you control. The page reads an optional small **summary** CSV. It does not send, log or save inputs itself. Browser extensions, sync, print services and saved files are outside its control. Even aggregate rows can reveal individuals in small groups. Do not publish your rows here.

1. Use two complete, comparable seven-day periods, a stable account key, one scope, a single currency or a single credit measure. Count all attempts consistently. Without the shared group, uncheck the box and enter the two overall rows. The missing intersection cannot be inferred.
2. If you have local files, run [prep.py](prep.py) with Python 3.11+ and the standard library. Run the examples in this directory. Use new filenames for outputs. No API or credentials are involved.

```sh
python3 prep.py calls examples/first.csv examples/second.csv > my-calls.csv
cmp my-calls.csv examples/money.csv
python3 prep.py copilot 2026-09-14 examples/sample.ndjson > my-credits.csv
cmp my-credits.csv examples/credits.csv
```

3. Read the resulting CSV in the calculator. A changed membership can explain a falling average amid a rising total. Check adoption, the task mix and [cost per accepted task](https://tryu-ai.github.io/same-total/tokens/#pilot) before deciding value. Disappearance from a weekly report cannot establish churn.

**Calls** · Each weekly file uses the exact header `tag,calls,amount` and one unquoted row per active account. Use opaque case-sensitive alphanumeric tags of 1–64 characters. Hyphens and underscores are allowed after the first character. Each account must have one or more calls. Use nonnegative costs.

**GitHub Copilot** · Use one complete set of downloaded per-user daily NDJSON parts from a single enterprise or organization. Supply the first day of the desired 14-day window and all files after it. Use one `*-users-28-day` export or only the requested 14 daily `*-users-1-day` exports. If the data have no rows for a day the tool stops, even if that day really was idle. Missing shards with some rows every day can escape detection. Check the manifest, credit coverage and reporting timezone first.

The helper groups by numeric `user_id` and day within one `enterprise_id` and, when present, one `organization_id`. Only totals are written. Each reported user-day counts once even when `ai_credits_used` is zero. These are **reported account-days and AI credit consumption**. They cannot tell you prompt counts, licensed seats, billable overage, value delivered or money owed. Tested with invented records only. See [field definitions](https://docs.github.com/en/copilot/reference/copilot-usage-metrics/metrics-api-fields), [example schemas](https://docs.github.com/en/copilot/reference/copilot-usage-metrics/example-schema) and [report endpoints](https://docs.github.com/en/rest/copilot/copilot-usage-metrics).

**Limits** · Each call file or the combined NDJSON inputs are limited to 512 MiB, two million lines including headers, 8 MiB per line. Memory use scales with records. The browser accepts up to 2,048 bytes of UTF-8, the exact header `measure,group,accounts,units,amount` and rows in order as in [money.csv](examples/money.csv) or [credits.csv](examples/credits.csv). Both shared rows can be omitted. Use both as zeros to indicate a known empty intersection. Maximum count or amount 10¹², up to 12 decimal places for amounts, no sign, thousands separator, exponent or leading zeros. One account can contribute 1–7 account-days in a week.

## What moves the total?

- **Per account** equals units per account times amount per unit. Multiply ratios across weeks. Adding percent changes omits an interaction.
- **Membership** splits the total change into change for the same accounts, plus amount for labels present only in the second week, less amount for labels present only in the first.
- **Sequential comparison** changes account count first, units per account second, and amount per unit last. Another order can move interactions between components. Arithmetic uses scaled integers and cross-products before rounding.
- **Next week** holds week two's average unit amount and units per account fixed for the projected total. The volume ceiling divides the cap by that unit amount and rounds down, capped at seven account-days per planned account in credit mode. Zero unit cost leaves that ceiling undefined. No pricing tiers, entitlements, fixed charges or predictions of usage are added.

## How often do directions differ?

With 1,186,253 retained outer calls in 12,002 session rows and 267 account labels, compare the 15 adjacent pairs of 16 weeks from the [FreeInference release](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1). A label is active if it has at least one retained call in that week. Apply the **same** schedule to both sides. R uses `qwen3.7-plus`, A uses `qwen-plus-2025-12-01`. Use [Beijing real-time non-thinking rates](https://help.aliyun.com/zh/model-studio/model-pricing) checked December 14, 2026, without cache or discounts. [Filters and tariff amounts](../README.md) match the preceding replay.

| Quantity compared against cost per call | R | A |
|---|---:|---:|
| Weekly cost per active account | 5 / 15 | 6 / 15 |
| Same check after excluding each week's highest-spend label(s) | 3 / 15 | 4 / 15 |
| Cost per session | 2 / 15 | 1 / 15 |
| Total weekly amount | 5 / 15 | 4 / 15 |
| Cost per active account, restricted to 11 eligible pairs | 2 / 11 | 3 / 11 |
| Cost per shared account, restricting **both metrics** to shared labels | 1 / 11 | 0 / 11 |

At R, three of the five primary conflicts had cheaper calls and higher account averages. The first chronological conflict, May 24 to May 31, had the opposite pattern. That pair had fewer than ten shared labels, so the shared results are withheld. Requiring at least 1% or 5% movement on **both** metrics leaves 3 or 1 of the original 15 pairs at R. Those thresholds were added after inspection. The prior size filter retains the same conflict counts. The linked [analysis plan](../study/week-plan.md) was recorded locally after the earlier pricing study, before this account comparison. A checksum is not an independent timestamp.

The optional original-gateway cache field is present on 1,130,000 calls and valid on 1,129,996. It cannot establish cache eligibility under these tariffs. A label need not equal one human. Week boundaries can split sessions. Adjacent pairs share weeks. Lengths, task value, tokenization and behavior could change under a real model change. No quality, payment or causal effect was measured.

## Reproduce

From this directory, use Python 3.12+ for building and Node 20+ for arithmetic tests. Optional browser tests need Playwright and a local Chromium or `--channel chrome`. The second block uses the pinned [study dependencies](../study/requirements.txt). Choose fresh output directories outside the repository.

```sh
python3 build.py --check
python3 tests/check_prep.py
node tests/arithmetic.cjs
python3 tests/browser.py
```

```sh
python3 -m pip install -r ../study/requirements.txt
python3 ../study/fetch.py ../../../public-traces
python3 ../study/weeks.py ../../../public-traces --out ../../../weekly-replay
python3 ../study/audit_weeks.py ../../../public-traces --study ../../../weekly-replay
cmp ../study/weeks.csv ../../../weekly-replay/weeks.csv
cmp ../study/weeks.json ../../../weekly-replay/weeks.json
```

[Weekly totals](../study/weeks.csv) use CNY. The [full results](../study/weeks.json) use 10⁻⁷ CNY for `e7`. The separate DuckDB check reconstructs counts from public inputs. No account keys are exported.

Original code under [Apache 2.0](../../LICENSE). The adapted tables and replay figures are derived from FreeInference by William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang (2026), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [NOTICE](../../NOTICE) for sources and changes. This independent analysis is unaffiliated with the authors, GitHub and cloud providers.
