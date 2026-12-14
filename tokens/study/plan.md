# Does a prompt histogram tell you which tariff costs less?

Written on 2026-12-14 before computing the costs or counts by price band. This local checksum records the plan used. It has no independent timestamp. We inspected the data dictionaries, first file schema and session count, storage sizes and published prices. This is a descriptive arithmetic exercise.

## Two fixed fee schedules

Use the [Alibaba Cloud Model Studio rate table](https://help.aliyun.com/zh/model-studio/model-pricing), North China 2 (Beijing), Qwen Plus family, standard real-time, non-thinking, no discounts, no separate cached rate. Treat each provider-reported input length as the pricing length and charge completion tokens at the corresponding output price. No batch, contract, tax, credits or rounding per request. No model is run. Never interpret this as a reconstruction of a bill or a model recommendation.

All prices are CNY per million tokens. K means 1,000 in this tariff. Input decides the rates of the whole request.

| Total input, upper endpoint included | A input | A output | B input | B output |
|---|---:|---:|---:|---:|
| 1 to 128,000 | 0.8 | 2 | 0.8 | 4.8 |
| 128,001 to 256,000 | 2.4 | 20 | 2 | 12 |
| 256,001 to 1,000,000 | 4.8 | 48 | 4 | 24 |

A uses `qwen-plus-2025-12-01` and B uses `qwen3.5-plus-2026-02-15`. Only the schedule is transferred. Re-tokenization, feasibility, response lengths, step count, success and quality could all differ on a rerun. No deployment recommendation follows from the arithmetic.

## Inputs and unit

1. All 16 weekly [FreeInference trace viewer files](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1/viewer/traces) from May 17 to September 5, 2026. Match the number of outer sessions to each weekly manifest. For the primary analysis take requests in the outer session list only. Use nested subagent requests as a separate sensitivity check, subject to field availability. Project only the two integers `provider_tokens.prompt` and `provider_tokens.completion` from request structs. Do not publish individual rows. These are weeks of one service, not 16 independent companies. Credit William Nixon, Muxin Tian, Yunjia Zheng, Haryadi S. Gunawi and Juncheng Yang. [Study](https://arxiv.org/abs/2612.11778) and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
2. All four [Qwen-Bailian production-derived traces](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912), trace A, trace B, thinking and coder, as separate comparison workloads. Project `input_length` and `output_length` only. The label "thinking" describes its origin, not the price schedule. Apache 2.0. Do not pool these four samples with the first dataset.
3. Retain positive integer inputs through 1,000,000 and nonnegative integer outputs. Report dropped counts by reason. Retain zero outputs. This is a stress test of price arithmetic within published bands, not proof that every request can run. Also describe results with conservative caps on input plus output and output alone.

## Measurements fixed in advance

- Within each week or trace, compute the two exact charges by adding request-level costs. Use integer tenths of CNY per million tokens. Cross-check with grouped counts and sums of input and output by price band. Compare with a single tier selected using the overall mean input length, including what happens if the selected tariff changes. Report the counts of strict reversals, ties and unchanged choices. Report how much more the other tariff would have cost under the fixed trace. Include null and small differences.
- Separate the premium due to repricing the entire prompt and the premium due to repricing all output, relative to the lowest band. Evaluate the effect of misreading 128K and 256K as 128 × 1,024 and 256 × 1,024.
- Keep all input counts and all output counts unchanged as two multisets. For each group, reorder outputs only. Compute the sharp purely arithmetic range of A minus B by pairing sorted output lengths with sorted output price differences, once in each direction. Report how often zero is strictly inside. This does not assume the reassigned answers are feasible. The remaining inputs are unchanged. Check the bound by enumeration on small vectors.
- Report pooled FreeInference counts and charges. For that aggregate retain weekly boundaries when adding the permutation bounds. Count weeks equally for the reversal denominator and give a pooled cost rather than averaging percentages. Compare the results to the four other loads separately. A single counterexample, including a synthetic one, suffices to reject sufficiency of a mean or two unpaired histograms. Avoid inferring demand, causality, prevalence, annual spend or buyer savings.
- Deliverable for a buyer with recurring repricing needs: a small offline calculator, a lossless band summary for the fixed schedules and an exact check on synthetic inputs. Build it only if the comparison or a real reporting limitation justifies it. Any new profiles or analyses will be marked separately.
