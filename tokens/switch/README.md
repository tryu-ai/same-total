# Five correct. How many on time?

[Move the deadline](https://tryu-ai.github.io/same-total/tokens/switch/) · [Server time](https://tryu-ai.github.io/same-total/tokens/switch/#update-400) · [Six paired tasks](https://tryu-ai.github.io/same-total/tokens/switch/#demo-10000) · [Local CSV](https://tryu-ai.github.io/same-total/tokens/switch/#check) · [中文](README.zh.md)

[![Two ways to time the same ten answers](preview.png)](https://tryu-ai.github.io/same-total/tokens/switch/)

On one Sudoku, Argon and Carbon each succeeded five times. At 400 seconds, the server timestamp gives 1 vs 3 on time. The first poll that found a completed result gives 1 vs 1. Move to 420 seconds and both clocks show 2 vs 3. That is the whole point of asking **when the result becomes useful**.

[Google's release notes](https://ai.google.dev/gemini-api/docs/changelog) say requests to `gemini-4-argon` automatically route to `gemini-4-carbon` from December 15, 2026. Save earlier Argon observations. Running the two names after the change cannot establish an old-model baseline. Keep the resolved model/version, date, acceptance criteria, thought settings, output cap and deadline alongside your own measurements. See the [migration guide](https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon#migrate-from-gemini-4-argon).

## Start with what you delivered

Use the [standalone HTML](index.html) in a modern browser, offline if desired. No libraries, API keys, analytics or data transfer. External links and language changes navigate to other pages. Use the full project if you want linked files offline.

1. With the [invented retry example](examples/attempts.csv), all paid calls cost 5.46% less in the second group. At 10 seconds the cost for each on-time pass rises 26.06%. At 12 seconds both groups deliver 4 of 6. The first group alone delivers tasks 2 and 6. The second alone delivers 4 and 5. Click the task-number panel to see why the tie matters.
2. Choose a cutoff **before** looking at your own outcomes. Number the same tasks on both sides. Run your own acceptance checks. A correct late answer still gets `ok=1`. Every billed attempt contributes cost. Only the first accepted attempt, if on time, counts as a delivery. The tool reclassifies saved attempts. Altering real timeout or retry behavior needs a new test.
3. Download an aggregate JSON report or print it locally. The optional on-screen mismatch list shows up to 50 numbers per group. Neither export contains those numbers, prompts, file names or original rows. Both exports include sensitive business totals. Check browser headers and footers before saving a PDF.

```text
run,task,attempt,elapsed_ms,input,cached,output,thinking,ok
before,1,1,5600,8192,4096,650,600,1
after,1,1,4500,8192,4096,530,500,1
```

UTF-8 CSV with exact header, no quotes, blanks, extra fields, signs, leading zeros or thousands separators. Up to 4,000,000 bytes and 100,000 attempts. Use `before` or `after`, a local numeric ordinal 1–99,999,999, consecutive attempt numbers from 1 to 1,000, and cumulative elapsed time 0–86,400,000 ms from the first dispatch **including retries and waiting**. Keep each task's attempts in order, stop at acceptance. Nondecreasing times, no parallel retries. Use 1–2,000,000 input tokens including cache reads, 0–2,000,000 for each other token field per attempt. Output excludes thinking. A passing answer requires at least one output token. `ok` is 1 for accepted and 0 for any failure. Limits protect arithmetic and do not validate actual context lengths.

Each side must have exactly the same task numbers. The page cannot detect missing attempts, a shared omission, incorrect prices, content quality or changed versions. Unpriced failures need investigation. Do not replace unknown usage with zeros. Do not paste raw transcripts, keys, sensitive IDs or full responses. For a separate [144-prompt reasoning set](https://github.com/tryu-ai/one-more-number/blob/main/bench/requests.jsonl), use the file's one-based line numbers as ordinals in both runs. Keep its [paired reasoning score](https://tryu-ai.github.io/one-more-number/lab/#score) separate.

## Prepare numeric records locally

Python 3.11+, standard library. Copy the structure of [these invented objects](examples/attempts.ndjson). Each line has `run, task, attempt, elapsed_ms, ok` and exactly one six-field usage object. Both spellings are shown for converter coverage. In a real comparison keep the API and service tier fixed. Use measured, reconciled text counts only.

```sh
python3 prep.py examples/attempts.ndjson > paired.csv
python3 prep.py examples/attempts.ndjson --deadline-ms 10000
```

| Meaning | [Interactions](https://ai.google.dev/api/interactions) · usage | [GenerateContent](https://ai.google.dev/api/generate-content) · usageMetadata |
|---|---|---|
| Total input, **including** reads | total_input_tokens | promptTokenCount |
| Read subset | total_cached_tokens | cachedContentTokenCount |
| Non-thought output | total_output_tokens | candidatesTokenCount |
| Thought | total_thought_tokens | thoughtsTokenCount |
| Tool use, must equal 0 | total_tool_use_tokens | toolUsePromptTokenCount |
| Cross-check | total_tokens | totalTokenCount |

The bridge accepts a strict numeric projection. It does not parse full provider responses. Verify that input includes reads for your specific meter, and that the total equals input plus non-thought output plus thought. Confirm missing counters from a reliable source before filling them. Tool calls, streaming duplicates, per-turn running totals, mixed tiers, modalities, discounted traffic, credits, taxes and contract adjustments are outside the exercise.

### Pricing and thresholds

Use the [December 14 Standard prices](https://ai.google.dev/gemini-api/docs/pricing) in USD per million tokens for both models. November introductory prices ended November 30. This calculation does not incorporate the [January 12, 2027 write premium](https://ai.google.dev/gemini-api/docs/caching).

```text
USD = [4 × (input − cached) + 0.20 × cached + 20 × (output + thinking)] / 1,000,000
unit cost = total spend on all attempts / tasks accepted by the deadline
required B deliveries = ceil(spend B × delivered A / spend A)
```

`total_units` and `thinking_units` divide by 10,000,000 to give USD. The script uses integers until display. A side with zero deliveries has undefined unit cost. Without any deliveries in A, no break-even target exists. The target holds both bills fixed and says nothing about whether those deliveries are achievable.

## Reproduce the public example

The [pinned MIT study by gnana70](https://github.com/gnana70/gemini-4-carbon-sudoku-test/tree/2bcf78f8a0d7dab5d4dc1fffb2ca9487533e0492) used background Interactions at high thinking on November 10. See the [source license](LICENSE-source), [hash manifest](source.json) and [derived numeric records](observed.json). We independently solved the unique 24-clue grid, verified every response against all units and givens, checked the token identities and original rounded estimates, and applied December list prices. No paid calls were made here. No raw responses or interaction identifiers are shipped.

| 5 runs | Input | Visible | Thought | Median update / poll | Repriced USD |
|---|---:|---:|---:|---:|---:|
| Argon | 223,373 | 470 | 239,801 | 492.6 / 503.1 s | 5.698912 |
| Carbon | 222,599 | 470 | 234,283 | 394.2 / 414.8 s | 5.585456 |

**Post hoc illustration.** 400 seconds was chosen after inspecting this one puzzle. Across 900 overlapping integer cutoffs from 1 to 900 seconds, at least one count differs between clocks at 110 cutoffs. The complete intervals are in the page. The two times measure submission to the server update and submission to the first completed poll. The first crosses clocks with a whole-second server timestamp. The latter includes polling behavior. Neither identifies model-only latency. The observations are repeated attempts on one prompt. There are no paired regressions here. As a counterexample, [Plotly](https://plotly.com/blog/gemini-4-carbon-plotly-data-analytics-bench/) reports a slower Carbon median on 43 analytics tasks. Neither study can predict a new workflow.

```sh
python3 study.py /path/to/pinned-data --fetch   # optional public downloads, checks SHA-256
python3 study.py /path/to/pinned-data           # replay without network
python3 build.py --check
python3 tests/check.py                         # also needs Node.js 20+
python3 tests/browser.py                       # Playwright and Chromium
python3 tests/cover.py                         # regenerate previews
```

Run inside `tokens/switch`. If your Chromium channel is Chrome, add `--channel chrome` to the browser commands. [Project notice](../../NOTICE). Independent work, no endorsement.
