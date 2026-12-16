# Same Total

**Both exports say 3 entries and $92.50. Did the same transactions get paid?**

[Play four rounds](https://tryu-ai.github.io/same-total/#en) · [Check two CSVs](https://tryu-ai.github.io/same-total/#check-en) · [Explore 100M synthetic rows](https://tryu-ai.github.io/same-total/#study-en) · [中文](README.zh.md)

**[Who pays the $47.50?](https://tryu-ai.github.io/same-total/tokens/assign/)** The same 15M tokens could cost one team $3 or $37.50. [Check two CSVs](https://tryu-ai.github.io/same-total/tokens/assign/#checker) and find the missing counter. [Replay 16 weeks of public requests](https://tryu-ai.github.io/same-total/tokens/assign/#weeks).

**[Gemini 4 · Five correct. How many on time?](https://tryu-ai.github.io/same-total/tokens/switch/)**　One public Sudoku at 400 seconds. Server timestamps give 1 vs 3, the first completed polls give 1 vs 1. [Compare six paired tasks](https://tryu-ai.github.io/same-total/tokens/switch/#demo-10000) · [Check your own](https://tryu-ai.github.io/same-total/tokens/switch/#check) · [Sources and limits](tokens/switch/README.md)

**[Gemini 4 · Same hit rate. Should both write?](https://tryu-ai.github.io/same-total/tokens/cache/)**　A hypothetical change to prefix sharing flips the coding result from −6.91% to +3.99%. [Check two columns](https://tryu-ai.github.io/same-total/tokens/cache/#check) · [Replay and limits](tokens/cache/README.md)

**[Pricier calls. A cheaper week?](https://tryu-ai.github.io/same-total/tokens/week/)**　On a 16-week trace, modeled cost per call and per active account diverged in 5 of 15 comparisons. [Hold accounts fixed](https://tryu-ai.github.io/same-total/tokens/week/#both) · [Check four rows](https://tryu-ai.github.io/same-total/tokens/week/#check) · [Prepare Copilot credits offline](tokens/week/README.md)

**[Same 20% cache hit rate. Higher bill?](https://tryu-ai.github.io/same-total/tokens/)**　Reprice 16 weeks of public request lengths. A hypothetical cache allocation moves the modeled change from +12.78% to −5.46% at fixed weekly hit totals. [Check three rows](https://tryu-ai.github.io/same-total/tokens/#check) · [Methods and limits](tokens/README.md)

**[Before you renew](https://tryu-ai.github.io/same-total/renew/)**　Both totals say 350. Find the two rows that differ, switch to post-refund fees, then check the extra sales needed to break even. Print a review offline. [Methods](renew/README.md)

[![Two payout exports, equal totals but one transaction ID changes](preview.png)](https://tryu-ai.github.io/same-total/)

## Try it first

Download [index.html](https://raw.githubusercontent.com/tryu-ai/same-total/main/index.html) and open the saved file in a modern browser, including offline. No dependencies, account or server. Try [A](example-a.csv) and [B](example-b.csv). Four of six payout and currency groups keep the same count and net, yet their members or amounts change. A second pair of equal payments can even hide a cross-payout swap from a per-ID sum.

The tool is for **two versions of the same automatic payout detail**, such as before and after a transformation in a reporting pipeline. Use one account and identical scope, stable transaction IDs and one row per balance movement. A bank export, accounting journal with split postings, order list, manual or instant payout is outside this comparison. This cannot tell which file is right or detect a shared upstream error.

## Run a regression check

```sh
node same-total.cjs example-a.csv example-a.csv
node same-total.cjs example-a.csv example-b.csv
node same-total.cjs example-a.csv example-b.csv --rows
```

The last two commands deliberately exit **1** for differences. **0** means unique identical pairs only, **2** means rejected input or a read error. Default output is a JSON summary. `--rows` prints exception groups with line numbers, starting at 2, without amounts, source IDs or file names. It covers all exceptions even if a filter is selected in the browser. The command reads files and prints to stdout. No API credentials or network calls.

| Column | Meaning |
|---|---|
| `automatic_payout_id` | Payout key shared by every row in one batch |
| `balance_transaction_id` | Unique balance movement ID. Never substitute an order number |
| `currency` | Three ASCII letters, compared in uppercase. No conversion |
| `net` | Signed major currency units. Use 12.50, 0 or -4. No thousands separators, exponent, leading plus or extra whitespace |

The [Stripe itemized payout reconciliation report v7](https://docs.stripe.com/reports/payout-reconciliation) is the field reference. Use exactly these four headers in any order. Both ID fields are case-sensitive and start with an ASCII letter or digit, up to 96 letters, digits, hyphens or underscores. Net is fixed point with at most 18 integer digits and 8 fractional digits, compared with BigInt. UTF-8 comma-delimited CSV, LF or CRLF, one line per record, no blank values, 100,000 records and 12 MiB per side. Entire input is refused on invalid structure. The projection does not validate actual currency codes or the provider's economic interpretation.

If your authorized input files have other columns, make a restricted local copy first. The optional Python helper drops the extra fields and applies a consistent alias to each ID in both files in one pass.

```sh
python3 project.py before.csv after.csv new-folder
node same-total.cjs new-folder/A.csv new-folder/B.csv --rows
```

Use a **new private folder** for every pair. The helper accepts standard UTF-8 comma CSVs with exactly one of each required header and up to 128 MiB of input per side. Its outputs retain amounts and row order. Work on a trusted offline device with redacted data. Aliases and row numbers remain sensitive. Review line numbers refer to the four-column files, not physical lines in an original multi-line export. Never attach business files to an issue.

## How to read a finding

1. Quarantine the whole movement ID if either side repeats it. Do not pick the first match.
2. For unique keys, compare payout, currency and exact amount. Separate one-sided IDs and changes to more than one field.
3. Independently compare the **multiset** of IDs and amounts within each payout and currency. Equal net and row count with a changed multiset is a hidden difference. Identical duplicate rows on both sides still need review and are not counted as a change.
4. Check the source before taking action. No money moves. No records are posted or removed. An agreement under these four fields does not establish accounting correctness.

For feedback, a small **invented** counterexample and the expected outcome are enough. Leave out real IDs, amounts, organizations, people and credentials.

## Separate matching experiment

We also asked how often simple rules should withhold a link when stable keys are missing or duplicated. The research uses additional fields and different rules from the CSV check. On End Close’s synthetic RecBench v0.1.0, 100,053,243 ledger rows gave the following counts.

| Ledger rule | Entirely correct sets | Rows with any unsupported link | No proposal |
|---|---:|---:|---:|
| All normalized candidates | 98,235,393 | 282,185 | 1,535,665 |
| Hold repeated references | 98,235,393 | 0 | 1,817,850 |
| Check the batch before resolving a repeat | 98,517,094 | 0 | 1,536,149 |
| Also try narrow residual matches | 99,217,971 | 0 | 835,272 |

The primary comparison recovered 281,701 full sets over holding repeats. The queue shrank by 15.50%, which is 0.282% of **all** rows. A constructed wrong-pointer example breaks this rule. In the separate bank task, one proposed link agrees with the generator but lacks support. The pilot missed 934 parts while returning zero false links. No customer savings, production accuracy or official benchmark score inferred.

[Reproduce the experiment and see limitations](STUDY.md) · [All counts](counts.csv) · [Data revision](https://huggingface.co/datasets/end-close/recbench/tree/8cf65de21434a480cb3a499e3c39246c9e8b744a)

## Test and reuse

```sh
node --test tests/check.cjs
python3 build.py --check
python3 study.py
```

The first command includes 600 seeded comparisons against a direct multiset check. The other two use only the standard library. Rebuild the self-contained page with `python3 build.py`. Additional tests are in the study notes.

Original work is licensed under [Apache 2.0](LICENSE). Derived research counts credit End Close (2026), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [NOTICE](NOTICE). Independent work developed with AI assistance. No affiliation with the named services.
