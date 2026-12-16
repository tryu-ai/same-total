# Which counter changes an allocation?

Dated 2026-12-16. This locks a new calculation before running the label-level comparisons below. The local SHA-256 has no independent timestamp. Earlier work on the same 16 weekly files counted labels and tokens and inspected the fields. In particular, the reported cache count was present and within the prompt count in 1,129,996 filtered calls and summed to 196,747,415,765. We know it is large. This is a descriptive sensitivity analysis. There is no holdout. Separate FOCUS 1.5 examples were inspected before writing the importer.

## Question

A shared gateway preserves each project's total tokens and the exact global totals for each of three prices in a week. If it also preserves one component by project, how close does a simple pooled allocation get to a complete replay? A pooled average can be a perfectly valid agreement. This tests its distance from the specified replay only.

## Inputs and policy

- Use all 16 weekly Parquet files from HarvardMadSys FreeInference at [f65ece8](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace/tree/f65ece8f88f53e3d4e86766b565b8bc3f79344b1), as fixed in [the existing manifest](../../study/sources.json). Credit and license in the [project notice](../../../NOTICE).
- Outer requests only. Read one anonymous label per session and three provider counts per request. Require integer prompt P in 1 to 1,000,000, integer completion O ≥ 0 and integer cached H in 0 to P. Discard missing counts, do not turn them into zeros. Count and report exclusions. Do not retain or publish individual records or labels.
- Each label acts like one project within a week. Ignore contract, provider, model, retries, time, TTL and real invoice boundaries. This creates a pooled pricing scenario. Assume P includes H. Define disjoint totals U = P − H, H and O. The data does not establish separate cache writes. Treat every H as a read.
- The primary hypothetical unit weights for (U, H, O) are (10, 1, 50). Repeat with (10, 1, 20), (10, 5, 50), (10, 10, 50) and (10, 10, 10). Flat price is a negative control. All prices are illustrative. No price lookup, prediction or actual spending inference.

## Estimands

For every week and policy, compute each label's exact linear cost. Compare four reporting policies. Total-only divides the entire weekly cost by quantity. The others record exactly one component by label, charge that part at its weight and divide the remaining pooled cost in proportion to that label's remaining quantity. Zero unmeasured quantity implies zero remaining cost. Each method conserves the same total. More information can still make a particular *approximation* worse.

Report half the sum of absolute deviations divided by the full replay cost. This measures what share of the modeled bill changes hands when replacing that allocation with the full replay. Count each transfer once. Pool numerators and denominators over weeks, keeping allocations within each week. Publish the 16 weekly fractions, aggregate shares and strict weekly comparisons before rounding. Identify the counter with the lowest pooled share, including ties. Test sensitivity to omitting each week once. Don't add individual interval widths. No currency, prevalence or causal claim follows.

Supplement with a second, independent check of the arithmetic. Keep all price sets even if the results are null. No significance tests or automatic extrapolation to other workloads.
