# What should a team do with a paid cache write?

Local plan, 2026-12-14 UTC. The [December 11 Gemini API release note](https://ai.google.dev/gemini-api/docs/changelog) and [caching guide](https://ai.google.dev/gemini-api/docs/caching) describe upcoming rules. The [FreeInference release](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1) offers an unrelated shape of agent work. Earlier studies here already used its input and output lengths and account labels. We know those results. We read the schema and inspected the first line's shape and types. We have not evaluated a prefix policy on its block IDs. This plan will be hashed locally before doing that. This is exploratory work, without external registration.

## Decision

If new writes cost 1.25 units per input token and reads cost 0.05, when is it useful to disable writes? How different are answers by token and by session? Can a rule that waits for one repeated prefix help? Can a team which knows its last request in advance save anything, even on workloads with heavy reuse?

Use non-batch text inputs and a single unit price. An untouched token costs 1. Apply the 0.05 multiplier to reads and 1.25 to tokens newly written, with no double count. Turning writes off can still read cache entries. A session starts cold. Ignore taxes, outputs, discounts, tools, capacity and storage charges. This estimates a hypothetical relative input cost. No request is sent to any model provider.

## Fixed workload

Use all 119 compressed public day files in the 16 weekly releases (2026-05-17 to 2026-09-05), top-level requests only. Keep the source's week and outer session, ignore nested agents. Use no identity, content, ARG strings or actual cache counters for the analysis. Scope replay to the session, model and provider. No cross-user warming. Count only published complete 16-token blocks, in the dataset's o200k representation. Keep empty and short requests in the denominator. Require monotonically sortable numeric start and finish timestamps, lists of block identifiers, and both routing fields. Report malformed requests separately. Never impute them or borrow another session's prefix. Inconsistent timing is a reason to flag and recheck the row. Sort by start with source order for ties. Inspect no outcome until the plan is frozen.

## Replay conventions

We do not have Google's tokenizer, admission, eviction, routing or billing implementation. Simulate a transparent policy with a five-minute horizon. A previous request becomes available only after completion. Accept a previous event if its finish was strictly earlier than the new start and at most 300,000 ms ago. Use the longest contiguous available prefix shared from the beginning of the array. Match exact block identifiers. A hit must reach at least 4,096 tokens. A new write is possible only for a request at least that long. In the simulation a write fills the remaining suffix, even if shorter than the initial minimum. Keep every hit refreshed from completion. With writes disabled, only the part actually read can be refreshed. Store multiple candidates, unlimited capacity. Do not use the current request to match itself. Skip any incomplete tail block. Report the treatment of data quality issues.

Run these four rules independently, recalculating subsequent reads after each decision.

1. **Cold**. Disable writes for every request. No external reads.
2. **Default**. Write every eligible miss, including partial misses.
3. **Wait for repeat**. For this request, write only if an earlier eligible request in the same scope and horizon shares at least 4,096 tokens of prefix, even if that earlier request didn't write. This uses information that could be tracked at dispatch. We expect the rule to save some short, unique sessions but to sacrifice reads on two-call segments.
4. **Known last**. Default except the final request by start within each session and route. Read any warm prefix on that request as usual. This uses hindsight unless a workflow really tells you which call will be last. No claim that a model can predict that. This comparison puts a scale on an easily misunderstood switch.

Report primary results by input volume, by session (lower, equal, higher cost than Cold), and by week. For Wait compare against Default as well. For Known last report saved write tokens relative to Default. Use exact integer units (20 per input token). Report pooled counts and unweighted counts of sessions, including those with no eligible requests. Separate short (1 request, 2–4, 5–19) and longer (20+) sessions. For a robustness check change the horizon to 60 and 900 seconds, then raise the minimum matching and writing threshold to 8,192 at five minutes. These are counterfactuals only.

Verify a subset of complete public files including the first, middle and last weeks by a separate implementation. Check exact arithmetic on deliberate short examples. Release only aggregated measurements and synthetic examples. The dataset is not a random sample, is drawn from other models and may contain repeated users or unusual workloads. A published shared prefix is not a provider cache hit. No inference of real-world charges or attainable savings.
