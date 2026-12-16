# Preparing local inputs

The [browser tool](index.html) and `node check.cjs A.csv B.csv` use the same two tables. Put disjoint events into one pool only when they share a currency, eligibility, window, service, credential scope and cost basis. Assign a new alias for another period or contract. Verify token units and identities against the source. No tool can infer when your logs were sampled or a negotiated credit applies.

## A · Meter totals

```csv
pool,currency,meter,tokens,cost
May,USD,read,50000000,10.00
May,USD,write,15000000,37.50
```

- UTF-8 with or without BOM, comma-separated, one row per meter per pool. No commas, quotes or newlines inside values. A simple pair of quotes around a field is accepted. Use period decimal points, whole ungrouped token counts and no leading zeros. Up to 18 integer digits, plus up to 12 fractional digits on costs. Quantities ending in .0 are also accepted by the checker. Use whole digits for the usage adapter.
- One three-letter uppercase currency within each pool. The cost is the entire nonnegative meter amount in major currency units. A positive token count can carry a zero charge. Separate corrections, negative credits, purchases, storage, tax, subscriptions and raw requests. Preserve paid retries. Counts used to choose a tier can differ from counts charged at that tier. Separate distinct effective rates first.
- Use short case-consistent aliases starting with a Latin letter or Han character. Continue with those characters, ASCII digits, hyphens or underscores. Maximum 40 characters. Avoid the five column names, `team`, `true`, `false` and `null`, including case variants. Use no names, real account IDs, keys, sensitive tags or prompts.
- The checker accepts up to 5,000 data lines and 1.5 million characters per file, 200 pools, 24 meters and 100 teams in each, 64 optional columns in B and 20,000 team × meter cells overall.

## B · Team totals and exact cells

```csv
pool,team,tokens,write
May,A,15000000,12000000
May,B,50000000,
```

Every pool must occur on both sides. One row per team within a pool. The count includes every component, even when separately specified. Extra headers must match meter aliases exactly. A blank leaves a variable free. A zero pins zero. Leave cells blank when their column belongs only to other pools. Restrict ineligible pairs by specifying zero or making separate pools. Each meter's quantity and charge must be divisible linearly by individual tokens. Use a different model for indivisible bundles, caps or joint discounts.

The team totals must add up exactly. If a bucket is missing, identify it before running a split. Compensating errors can still balance. An attribution to a credential holder may be inappropriate for a shared gateway.

## FOCUS example adapter

Use `python3 focus.py export.csv --basis effective --out new-directory`. The command creates a new directory and refuses to overwrite. Review the following files.

- `bill.csv` uses local pool names in first-seen order. They are not stable between exports. Do not join another file by these generated numbers.
- `links.csv` maps CSV record numbers, with header as 1, to pool and meter aliases. Check the mapping against the original before matching team totals. Credential and principal presence indicators do not resolve who benefited.
- `apart.csv` lists other units and non-usage records separately with their amounts and selected cost basis. Keep these costs visible. An empty token report stops instead of emitting a zero bill.

The adapter targets the [pinned 1.5 examples](study/source.json). It needs `BillingAccountId`, `BillingCurrency`, `ChargeCategory`, `ChargeClass`, `ChargeFrequency`, `ChargePeriodStart`, `ChargePeriodEnd`, `ConsumedQuantity`, `ConsumedUnit`, `ServiceProviderName`, `SkuId`, `SkuMeter`, `SkuPriceDetails` and the chosen `EffectiveCost` or `BilledCost`. It expects usage-based token rows with a textual model ID in the price details. See the complete `METERS` table and `SCOPE` tuple in [focus.py](focus.py). Identical scope, SKU and price IDs trigger review. No corrections. Unknown token meters stop. The tool does not assess provider conformance. Use up to 64 MB and 100,000 records within the output limits.

In the example files, abbreviations map input, output, read and write to separate columns. Multiple rows sharing a meter alias get a suffix. Before using the optional usage adapter, verify the exact lifetime or rate assigned to each suffixed meter and rename it only if the evidence supports the mapping. Distinct aliases do not imply known billing terms. In particular an input row without a cache action needs a manual check for inclusive counts.

## Two counter formats

[usage.py](usage.py) reads sanitized newline-delimited JSON. Give each record exactly four keys. Use `pool` and `team` aliases, a unique `event` alias per pool, and a `usage` object with only the listed data. Each row can describe one completed attempt or one disjoint block of attempts with the same price interpretation. Never add cumulative streaming updates to a final record. Use integers, including explicit zeros. Input limit 256 MB, 500,000 records, fewer than 8,192 characters per line. Grouping separate models by the same alias will invalidate the result.

| Meter in A | [Responses](https://developers.openai.com/api/docs/guides/prompt-caching) | [Messages](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) |
|---|---|---|
| `input` | `input_tokens` minus read and write | `input_tokens` |
| `read` | `input_tokens_details.cached_tokens` | `cache_read_input_tokens` |
| `write` | `input_tokens_details.cache_write_tokens` | `cache_creation_input_tokens` |
| `output` | `output_tokens` | `output_tokens` |

- The four base counters are required even if a zero meter is absent from A. If a required count is missing in an older schema, verify its meaning first. Do not assume zero. Responses can also supply `total_tokens` for a consistency check. Reasoning subtotals, per-modality counters and extra metadata are excluded. Use only when the four categories exhaust this cost scope.
- If writes have one agreed price, use `write`. If they have different prices, replace that meter in A with `write30m` and `write12h` for Responses, or `write5m` and `write1h` for Messages. The former uses `input_tokens_details.cache_write_tokens_details` with `ttl_30m_tokens` and `ttl_12h_tokens`. The latter uses `cache_creation` with `ephemeral_5m_input_tokens` and `ephemeral_1h_input_tokens`. The two children must sum to their parent.
- With two billed lifetimes and no lifetime breakdown for a team's writes, the two cells stay blank. The row total still accounts for those writes. With only one eligible lifetime in the bill, all writes are assigned to that tier. Mixed presence of positive lifetime details within a team stops for review. If a team has readings for only some events, preserve those constraints in separate matched pools or get complete readings first.
- The adapter checks unit totals. Run the main checker to verify the complete matrix and cost fields. Separate checks do not establish the accuracy of a source log.

## Taking the result to a colleague

The volume policy assigns total cost times the team's fraction of total quantity. Each minimum and maximum is computed separately. Displayed rounding can leave penny differences. If the amount is small, inspect the exact rational JSON. CSV exports are rounded to 12 decimals. The JSON row and column order is fixed by the inputs. `null` identifies a free cell. To reproduce a specific pair, run `node check.cjs bill.csv teams.csv May A`. Exports preserve aliases, quantities and costs. Keep them in the same access boundary as your inputs.
