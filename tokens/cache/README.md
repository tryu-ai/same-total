# Both read 25% from cache. Should both write?

[Try the two bills](https://tryu-ai.github.io/same-total/tokens/cache/) · [Agent replay](https://tryu-ai.github.io/same-total/tokens/cache/#study) · [Change the sharing scope](https://tryu-ai.github.io/same-total/tokens/cache/#pool) · [Check your CSVs](https://tryu-ai.github.io/same-total/tokens/cache/#check) · [中文](README.zh.md)

[![Two pairs of calls show the same token counts. New writes save 5% in one and add 24.59% in the other.](preview.png)](https://tryu-ai.github.io/same-total/tokens/cache/)

**A switch can stop new writes while old prefixes remain readable.** For an input budget, count how many reads depend on those writes.

## A worked counterexample

In both invented workloads, two requests each use 16,384 input tokens. With writes on, the first reads zero and the second reads 8,192. Assume all 24,576 unread tokens are newly written to cache. For A the second call reuses the first call's prefix, starting cold. For B its prefix is different and already available from another request in the same project. Hold that other request fixed and outside both totals.

| Per pair in base-price token equivalents | Writes on | Writes off | On vs off |
|---|---:|---:|---:|
| [A · no reads survive](https://tryu-ai.github.io/same-total/tokens/cache/#cold-case) | 31,129.6 | 32,768 | −5.00% |
| [B · all reads survive](https://tryu-ai.github.io/same-total/tokens/cache/#warm-case) | 31,129.6 | 24,985.6 | +24.59% |

This is a constructed decision, not a measured change to a bill. The upcoming rates and control are from the [December 11 Gemini Developer API announcement](https://ai.google.dev/gemini-api/docs/changelog) and [caching guide](https://ai.google.dev/gemini-api/docs/caching), checked December 14, 2026. **Scheduled for January 12, 2027**, subject to change.

- On Gemini 4, eligible writes are scheduled to cost 1.25× base input. Automatic caching remains the default. Reads remain 0.05×. Other input is 1×. The default minimum window for discounted reads after a write is five minutes. A longer lifetime and actual eligibility depend on implementation.
- For Interactions, `cache_control={"mode": "off"}` suppresses writes for that turn when the change takes effect. It is not inherited. Setting `store=False` separately concerns conversation storage. Do not treat either as a universal privacy guarantee.
- The announced change excludes Batch for now. The page uses [paid Standard prices](https://ai.google.dev/gemini-api/docs/pricing) for Carbon, Neon and Hydrogen of $4, $3 and $1.50 per million base input tokens. Excludes earlier generations, Vertex AI, subscriptions, output, tools, storage, negotiated rates, taxes and credits.

### The break-even line

Hold the same input volume I and price. Let R be reads with writes enabled, S reads with writes off, W newly written tokens. Each input token is counted once. Multiply by the base rate per token to convert to money.

```text
on   = I − 0.95R + 0.25W
off  = I − 0.95S
gap  = 0.25W − 0.95(R − S)
save with writes on if 19(R − S) > 5W
```

At 24,576 writes you need 6,468 additional reads for a strict saving. With R fixed at 8,192 the last saving point is S = 1,724. The next whole token flips the sign. This is arithmetic. A particular cache may use larger blocks. The familiar 5/24 hit fraction only gives equality in the special case S = 0 and I = R + W. Existing reads and untouched input can break that shortcut.

## Use two columns locally

[Open the page](index.html) from disk in a modern browser. No key, account, trackers, libraries or automatic requests after load. To keep everything offline, stay in the saved file. External links and language changes navigate. The summary and print sheet expose aggregate costs and settings. Check headers and footers before sharing a PDF.

1. Use one numeric `input,cached` CSV per run. The write-enabled file is required. A matched second file for writes off is optional. Keep a single model, service tier and price. Include every text call, including retries. Use total input including reads and its cached subset. Never paste prompts, keys or identifying columns. [Interactions usage](https://ai.google.dev/api/interactions) shows `total_input_tokens` and `total_cached_tokens`. [GenerateContent](https://ai.google.dev/api/generate-content) uses `promptTokenCount` and `cachedContentTokenCount`. Confirm the meter on your own setup. Do not infer paid writes from a read count.
2. Pair calls by task and order before reducing to counts. An isolated replay needs equivalent starting conditions. One arm can warm the other. Verify actual versions, timing, routing, acceptance and all cost fields independently. Equal lengths alone do not verify identity. If behavior or volume changed, use a separate end-to-end comparison, e.g. [cost per accepted task](../switch/README.md).
3. Enter a write count only if you can support it or want an explicit assumption. Otherwise the estimate uses zero through the unread input on calls of at least 4,096 tokens. This is a ceiling, **not** measured admission. For manual totals with no ceiling, all unread input is a conservative cap. Without an off run we range S from zero to R. You can enter observed S greater than R. Wide bounds intentionally allow combinations that may never occur. Confirm unmeasured costs before acting.

Use the fixed header, UTF-8, no spaces, quotes, signs, leading zeros or extra fields. Each file is at most 4,000,000 bytes and 200,000 calls. Input 1–2,000,000 tokens per row. Cached 0–input. This scenario rejects positive reads on inputs below 4,096. These guardrails do not certify context length or pricing. A deliberately disabled-write run can still read data. Use permitted data and scopes only.

```sh
python3 review.py examples/twins.csv
python3 review.py examples/twins.csv --off examples/cold-off.csv --writes 24576
python3 review.py examples/twins.csv --off examples/warm-off.csv --writes 24576
```

The CLI uses Python 3.11+ without packages. The JSON fields ending in `20` are integer twentieths of a base-price token. A two-element range is inclusive. Divide by 20 and multiply by USD per million divided by one million. A negative gap favors writes. Percentages compare against the alternative named in each view. The no-premium reference holds R constant. It cannot predict a change in hit rate after new retention rules.

## Can waiting for one repeated prefix help?

This is a simulation on **other models'** traffic. We changed input accounting and replayed a policy, without sending requests to any model provider. One scope here means a session in the first study or a connected parent tree in the second. Within a session the replay further isolates each provider and model. Four policies start cold. Default admits every eligible unread suffix. Wait admits only if an earlier request in the time window already had a matching prefix, even if that request did not write. Known last skips only each route's final write, which requires hindsight in many applications. Cold never writes. Hits refresh. All figures below use a 4,096-token minimum match, a 300-second lookback from **strictly earlier** availability, an ideal cache and full 16-token blocks.

| Workload | Calls | Default vs cold | Wait vs default | Cheaper / costlier / tied scopes for Wait |
|---|---:|---:|---:|---:|
| FreeInference | 1,186,582 | −89.33% | +25.02% | 309 / 11,653 / 40 |
| Qwen-Bailian chat | 43,058 | −11.13% | +4.43% | 2,600 / 1,404 / 19,097 |
| Coding | 43,011 | −1.02% | −6.91% | 12,950 / 2,112 / 11,344 |
| Reasoning | 10,812 | +2.81% | −8.88% | 2,191 / 216 / 7,205 |
| API automation | 172,800 | +3.78% | −3.64% | 3,216 / 0 / 169,584 |

- [Main plan](study/plan.md) · [119-file manifest](study/sources.json) · [results](study/results.json). 12,002 sessions in 16 weekly releases. No single-request sessions. 8,708 have 20 or more calls. All 1,186,582 outer requests were kept. The source drops partial o200k_base blocks. IDs are local to a week. We never join across sessions. Reconstructed traffic can split sessions. We use completion timestamps and 202,923,084,000 block tokens in all settings. This differs from provider token counts used by the separate [Qwen price exercise](../README.md).
- Wait reduces writes by 1,104,495,568 tokens (11.52%) but loses 5,995,210,416 reads. Modeled input cost rises in every week. Wait vs Default rises by 34.64% at 60 seconds, 16.46% at 900 seconds and 25.23% with a minimum of 8,192 at 300 seconds. Known last reduces writes by 372,906,736 tokens at the primary setting and lowers input cost by just 0.43%.
- [Follow-up plan](study/followup.md) · [second results](study/transfer.json). Added after seeing the main results and the lack of singletons. Four different Qwen-Bailian windows. We dropped incomplete final blocks. Completion time is unavailable. Main assumption is five seconds from arrival to availability, with zero and 30 seconds as alternatives. Every API row is a root, preventing tree-level hits by construction. For coding, waiting becomes 3.99% **more** expensive if all trees hypothetically share one cache. This is a scope sensitivity check. Real boundaries and permissions are unknown.
- Omitted outputs, cache capacity and actual eligibility can dominate real decisions. These are locally hashed exploratory plans without external registration. No model accuracy, throughput, adoption or realized savings measured.

## Reproduction

Run from `tokens/cache`. Keep raw inputs outside the project. For the large optional study, use Python 3.14, NumPy (tested with 2.5.5) and a fresh output directory. The compressed FreeInference inputs total about 437 MB. They expand to about 108 GB, streamed. The second check decodes four complete files and can use substantially more memory. The Qwen-Bailian inputs use the sibling [pinned trace manifest](../study/sources.json).

```sh
python3 build.py --check
python3 tests/check.py                  # also Node 20+
python3 tests/browser.py                # Playwright Chromium, optionally --channel chrome
python3 tests/cover.py                  # optional previews

python3 study/fetch.py /data/prefixes
python3 study/replay.py /data/prefixes /data/counters
python3 study/aggregate.py /data/counters
python3 tests/independent.py /data/prefixes /data/counters
python3 ../study/fetch.py /data/comparison
python3 study/transfer.py /data/comparison
python3 tests/check_transfer.py /data/comparison
```

The sibling fetcher also obtains its own weekly inputs. For this follow-up only the four Qwen JSONL files are used. The first independent implementation replays all policies on four full files (92 sessions, 7,274 calls), plus timing and boundary fixtures. The second rebuilds undirected components and uses tuple comparison and binary search to verify all 16 Qwen settings. Names ending in `_r` and `_w` count simulated reads and writes. Each `cost20` column uses the same integer scale as the local calculator.

## Sources

[FreeInference revision](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1), William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang (2026). [Paper](https://arxiv.org/abs/2612.11778) · [related paper](https://arxiv.org/abs/2608.13573). New aggregated policy comparisons under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Qwen-Bailian traces](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912), Apache 2.0. No original trace rows, prompt contents, block identifiers or account keys shipped. [Notice](../../NOTICE). Original project code Apache 2.0. Independent work without author or provider endorsement.
