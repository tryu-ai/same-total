# Additional comparison fixed before computing totals

The [November 30 notice](https://www.aliyun.com/notice/118917) lists `qwen-plus-2025-12-01` in the group scheduled to retire in all regions. Row 43 points to `qwen3.7-plus`. [Lifecycle documentation](https://help.aliyun.com/zh/model-studio/model-depreciation) gives 2026-12-30 for end of new sales and 2027-03-01 for scheduled shutdown, subject to change. These are separate events. We are adding the actual suggested replacement to the original two-tariff stress test. The original B was our choice and is not that recommendation.

The additional schedule R is based on the North China 2 (Beijing) standard real-time non-thinking list prices in the same rate table. Through 256,000 input tokens it is CNY 2 per million inputs and 8 per million outputs. For 256,001 to 1,000,000 inputs it is 6 and 24. Add a separate sensitivity of exactly 80% of R. An advertised promotion may end, vary by account or be superseded. It is not the base case. These are replayed lengths, not an actual migration quote. Do not combine free quotas, cached pricing or discounts with the base arithmetic.

Run the same comparisons with A minus R and B minus R. For every previous A to R transition, also group requests by whether the replacement makes an individual call cheaper, more expensive or unchanged. Report the signed total and offsetting gross movements. Keep unrounded integer units through aggregation. Separately count the difference caused by using the older first-tier rate or a binary interpretation of K. Keep the requested pairing bounds for A vs B. The R comparisons should distinguish the migration from a free choice to keep a retiring model.

Restrict the originally proposed size sensitivity to at most 990,000 input tokens, 32,768 outputs and at most 1,000,000 total. This is a common arithmetic test window, not a compatibility guarantee. Same group definitions as the first plan.

Written after inspecting the price sheets, release manifest counts and projected schema but before evaluating the workload totals. Local hashes are not timestamp certificates.
