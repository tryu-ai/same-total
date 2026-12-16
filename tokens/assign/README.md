# Who pays the $47.50?

[Try the receipt](https://tryu-ai.github.io/same-total/tokens/assign/) · [Check two tables](https://tryu-ai.github.io/same-total/tokens/assign/#checker) · [Replay 16 weeks](https://tryu-ai.github.io/same-total/tokens/assign/#weeks) · [中文](README.zh.md)

[![A $47.50 cache bill can assign $3 or $37.50 to the team using 15 million tokens.](preview.png)](https://tryu-ai.github.io/same-total/tokens/assign/)

Two rows in a [FOCUS 1.5 example](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/blob/09d09ab07fbbb098eea09452222154c5d14eb407/specification/data/ai_model_billing/cached_tokens_via_csp_marketplace.csv) share one principal and credential. Reading 50 million tokens costs $10. Writing 15 million costs $37.50. Imagine two teams behind this gateway. A used 15 million tokens and B used 50 million. All the totals agree in each of these cases.

| A's writes | A's reads | A pays | B pays | Who pays more? |
|---:|---:|---:|---:|:---|
| 0 | 15M | $3.00 | $44.50 | B |
| 12M | 3M | $30.60 | $16.90 | A |
| 15M | 0 | $37.50 | $10.00 | A |

A volume policy would give A $10.96. For a meter-by-meter split A pays $3 plus $2.30 for every million writes it used. A single counter resolves the whole question. The [requester](https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec/blob/09d09ab07fbbb098eea09452222154c5d14eb407/specification/appendix/requester_attribution.md) and the beneficiary can differ.

## Check your numbers in a minute

1. Open the [checker](https://tryu-ai.github.io/same-total/tokens/assign/#checker). For a disconnected copy, download [index.html](index.html) and open the file. No installation, key or sign-in.
2. Try **Missing calls**. A gap of one token stops the calculation. Try **Totals only**, enter `12000000` under **A · write** and undo. Next try **Three teams** to see the effect of a reading that belongs to another team.
3. Replace A with [one charge per meter](samples/bill.csv) and B with [one total per team](samples/teams.csv). Optional meter columns in B hold exact counts. Blank means unknown. Zero means known zero. [One extra count](samples/detail.csv) pins this example.
4. Select a team. Read both complete tables. The CSV contains separate ranges for each team. The JSON contains the selected team's two feasible allocations, with exact numerator and denominator. Keep exports private. Only share made-up examples publicly.

A pool is a matched population, period, credential scope, model, eligibility and currency. Use stable aliases. Hold one cost basis fixed. Split price tiers first. Each bucket's total is divided linearly across its tokens. A flat contract fee, taxes, rebates, cache storage, failed attempts without a bill, and prepaid purchases need separate treatment. Check retries, sampling, late arrivals and time zones. Equal totals do not establish complete coverage. Agreement on a conventional split may be enough. These bounds address an itemized split under the stated assumptions.

### Repeat from the command line

Node.js 20+ and Python 3.10+ use their standard libraries for the checker and adapters. The scripts read local files. The browser and Node use the same [calculation](src/ledger.js).

```sh
node check.cjs samples/bill.csv samples/teams.csv
node check.cjs samples/bill.csv samples/teams.csv May A
python3 usage.py samples/responses.ndjson samples/usage-bill.csv --schema responses --out from-a.csv
python3 usage.py samples/messages.ndjson samples/usage-bill.csv --schema messages --out from-b.csv
cmp from-a.csv from-b.csv
node check.cjs samples/usage-bill.csv from-a.csv
```

Both **synthetic** streams normalize to the same two rows. A consumed 17,000 tokens, B consumed 28,000. In this illustrative tariff A's $0.2495 exceeds B's $0.2225. [Input requirements, lifetime fields and FOCUS conversion](FILES.md).

### Which counter helps in practice?

We replayed 1,129,996 public outer calls in the [FreeInference trace](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1). One anonymous label stands in for a project for a week. This deliberately mixes models and accounts. Assume reported reads are part of the prompt. The three categories are prompt less reads, reads and completion. We ignore separately billed writes, storage and other charges here. The two-row FOCUS example is a separate exercise.

Each method splits the same cost within each week. If a component is known, charge that part exactly and divide the remaining pool by remaining token count. Compare each result with charging all three components exactly. Add the absolute differences across all 928 label-weeks, divide by two to count each transfer once, then divide by the full replay cost.

| Hypothetical unit prices, uncached / read / output | Only total | Also uncached | Also read | Also output |
|---|---:|---:|---:|---:|
| 10 / 1 / 50 | 5.82% | 2.33% | **2.07%** | 4.41% |
| 10 / 1 / 20 | 5.15% | 0.96% | **0.55%** | 4.69% |
| 10 / 5 / 50 | 1.01% | 0.55% | **0.53%** | 0.63% |
| 10 / 10 / 50 | 0.25% | 0.25% | 0.27% | **0.00%** |
| 10 / 10 / 10 | 0% | 0% | 0% | 0% |

Under 10 / 1 / 50, tracking reads came closest in ten weeks. It also won overall after leaving out any one week. Tracking output made this particular approximation worse in two weeks. Your rates can reverse the ordering. With no cache discount the output count suffices. The percentages describe modeled dollars that change hands. There is no change to the bill total, and there are no observed payments or savings. The **checker** separately minimizes the worst remaining width for a team, without assuming its historical mix.

From 1,186,582 outer calls we excluded 329 with missing or out-of-scope lengths and 56,257 with absent or unusable cache counts. Each retained prompt has 1 to 1,000,000 tokens. Only nonnegative integer completions and cache counts up to the prompt are used. This workload is unusually cache-heavy. The [plan](study/plan.md) records earlier exposure to these data. [Complete results](study/trace.json) · [second calculation](tests/replay_audit.py) · [method, proof and tests](METHOD.md).

### Credits

FOCUS 1.5 illustrative bill and aggregates © Joint Development Foundation Projects, LLC, FinOps Open Cost and Usage Specification (FOCUS) Series and its contributors. The study adapts counts from William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang (2026). Both are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We shortened the sample, added fictional teams, filtered counts, regrouped measurements and applied hypothetical prices. See [NOTICE](../../NOTICE) for sources and changes. Independent project. Original code uses [Apache 2.0](../../LICENSE).
