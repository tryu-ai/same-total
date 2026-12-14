# Do cheaper calls predict a cheaper week?

Follow-up, 14 December 2026. This is a dated local plan, without an external timestamp. The earlier fixed-length pricing study has exposed weekly request totals, aggregate lengths and costs by tariff. The trace card describes 267 accounts and the authors have already studied caching. I have inspected the table schema, not calculated the account, per-session or adjacent-week tests below. Motivation is a [November 18 report by Airbnb and AWS](https://aws.amazon.com/blogs/machine-learning/how-airbnb-uses-cost-per-task-to-operate-coding-agents-on-amazon-bedrock/) on the difference between an evaluation and usage in production.

## Primary comparison

Use the same pinned 16-week release and outer requests as in the pricing study. Include only the original valid pairs. An active account label has at least one retained call that week. A session is an outer row with at least one retained call. One session can contain many tasks. An account label need not be a person. Never export labels, dates finer than weeks, paths or individual activity. Report all 15 adjacent intervals in order, no arbitrary split.

Keep the same R list-price schedule on both weeks. No cache, no discount. This isolates the arithmetic of length, mix and activity without an actual price or product change. Primary count: how often does the direction of spend per retained request differ from the direction of spend per weekly active label? Separate ties. Also count a drop in the first with a rise in the second. This is a description of the trace. It does not prove these statistical rates will hold for a different sample, future users or actual cloud invoices.

## Secondary checks

- Count the corresponding direction conflicts for cost per session and total weekly spend. Repeat with A. Repeat both tariffs under the prior size check. Use cross products for comparisons. Verify the old A and R totals week by week against workloads.csv, independently recompute from the input with SQL.
- Check whether the retained account keys occur in more than one week. Where there are at least ten labels in common, compare cost per active label on each week vs the mean on the intersection, including request counts. Omit the matched result for smaller intersections. Report the number of eligible comparisons and any sign changes. Labels alone cannot identify natural people, task difficulty or work completed.
- Recalculate primary counts after dropping the most expensive account of each week. If tied, drop all highest. If grouping fails or no active accounts remain, report it instead of guessing.
- On recorded provider token fields, count how often the optional cached number is present and lies in [0,prompt], report coverage. Do not infer discount rates or eligibility in Qwen from cache use on this gateway.
- Only if at least two primary conflicts and at least one remain under the alternative A tariff, make a user-facing interactive example. Select the first full R conflict chronologically. Show whether the direction also holds on matched keys. Never present this as two tested models. Separately use a synthetic budget scenario when offering planning math. A decision about actual user value also needs quality and output data that the trace cannot supply.
