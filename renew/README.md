# Before you renew

[Check fees](https://tryu-ai.github.io/same-total/renew/) · [Break even](https://tryu-ai.github.io/same-total/renew/#bill) · [Use a holdout](https://tryu-ai.github.io/same-total/renew/#split) · [中文](README.zh.md) · [Same Total](../README.md)

[![The billed and calculated totals both say 350. One charge is high by 10 and another low by 10.](preview.png)](https://tryu-ai.github.io/same-total/renew/)

Four invented orders. One refund of 1,000. Three questions before paying for another period of a sales tool.

1. **Did the bill follow the rule?** At 3.5% of each sale before refunds, totals agree at 350. Row two is 10 high and row three is 10 low. Under an after-refund rule the total falls to 315. Check differences against the actual agreement.
2. **How much of the attributed business had to be new?** Keep the billed commission at 350. Add a 250 subscription. At a 25% contribution margin the tool needs 2,400 in additional sales. That takes at least 26.67% of the 9,000 retained. At 20% the shortfall is 150. At 40% the surplus is 300.
3. **Did it get there?** The invoice cannot tell us what people would have bought without the service. In the separate randomized example, change the spread while keeping both totals and group sizes fixed. The projected change stays at +700. Only the narrower interval clears zero.

## Use one worksheet at a time

Save [the single English HTML file](https://raw.githubusercontent.com/tryu-ai/same-total/main/renew/index.html) as HTML and open it offline in a modern browser. Only use prepared numbers. This page does not transmit or persist inputs. Following links and switching languages navigate away. Changing language resets your numbers. Browsers, extensions, clipboards, downloads and print jobs may keep records. Use a local copy to keep access logs off the host. Keep real contracts, identifiers, orders and screenshots out of public issues.

**Check fees.** Use one closed period and one currency. Paste three nonnegative amounts per eligible order, starting with the sale before refunds, then matched refund and billed commission. Use commas or tabs, no header, no IDs, no currency signs, no digit grouping. Use no more than two decimal places. Resolve tax treatment and discounts first. Multiply the selected base by the percentage, round half up to cents per order, then apply an optional per-order cap. Zero means no cap. Limits are 20,000 lines, one million characters and one billion per total. Export only the differing row numbers and amounts. The worksheet cannot check missing or duplicate orders, attribution windows, free tiers, credits, graduated fees, monthly rounding, exchange rates or split payments. Check eligibility and the agreement first.

**Break even.** Copy three totals once, including billed commission even if it differs from the formula. Copying a custom bill clears the remaining assumptions. Use the costs avoidable for a comparable period. For each additional unit of net sales, the margin should already cover goods and variable fulfillment. Leave out commission, subscription and additional operating costs entered separately. Multiply the assumed new share by retained attributed sales and the margin, then subtract the three costs. Required sales and share round up. The fee ceiling rounds down. Above 100% means even all retained sales would fall short under those assumptions. There is no percentage if nothing was retained. The model omits substitution, repeat purchases, spillovers, support savings and price changes.

**Use a holdout.** Start from all independent randomized units including non-buyers and negative outcomes. Define contribution per assigned unit as retained sales less variable costs and per-order fees. For one planned comparison, enter each group's size, total contribution and sample standard deviation. Fixed costs go in exactly once. The projection assumes a stable population mix, treatment effect, prices and costs. This worksheet is independent of the first two.

```text
difference = mean with service − holdout mean
estimate = future eligible units × difference − incremental fixed cost
approximate 95% interval = estimate ± 1.96 × future units × √(sT²/nT + sC²/nC)
```

This large-sample normal approximation describes sampling uncertainty in a mean. It does not predict future cash variation. Changing the group inputs clears the example confirmations on the first edit. Missing checks, zero spread, observed or expected arm sizes below 500, or an unexpected allocation block the projection. For planned treatment share p, total N and observed treatment count n, flag `(n−Np)²/(Np(1−p))` at about 10.828 with one degree of freedom. See [Microsoft's guide to sample ratio mismatch](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/). The size cutoff is only a screen. Rare sales, outliers, interference, repeated looks, selection, clusters and multiple offers require separate analysis. Never delete rows to force a balance. Limits are 100 million per count, one billion per monetary input in absolute value and ten million per SD with at most six decimal places. Display rounding is separate from the comparisons.

## Reproduce

```sh
python3 aggregate.py example.csv
python3 build.py --check
python3 -m unittest discover -s tests
node tests/check.cjs
```

Python 3.11+ standard library and Node 20+. For optional browser checks with Playwright and Chrome, run `python3 tests/browser.py --channel chrome`. Use `python3 build.py` to rebuild both self-contained pages.

[Example rows](example.csv) deliberately fall below the sample size screen. Aggregate each assigned unit across the entire window into one line. Use arbitrary unique local codes and omit all personal information. The header is `unit,arm,sales,refunds,variable_costs,fees`. T means service on, C means holdout. Inputs are nonnegative. Net outcomes can be negative. Duplicate codes across either arm, unknown groups, malformed amounts and missing columns stop the utility. It returns only a count, sum and sample standard deviation (n−1 denominator) per arm. Start from a complete assignment list. An order export cannot recover people who never bought.

## A separate historical check

[Kevin Hillstrom's 2008 randomized email study](https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html?m=0) tracked 64,000 customers for two weeks. We summed cents and divided by the respective counts. For no email, men's merchandise and women's merchandise, group sizes were 21,306, 21,307 and 21,387, total spend was $13,908.33, $30,311.69 and $23,038.11, and buyer counts were 122, 267 and 189. The women's email had higher spend per buyer. The men's email had greater incremental spend per assigned customer ($0.7698 versus $0.4244 above the holdout). Compare the [author's follow-up](https://blog.minethatdata.com/2026/11/an-entire-bs-in-statistics-rendered.html) and [file checksum](https://github.com/tensorflow/datasets/blob/master/tensorflow_datasets/recommendation/hillstrom/checksums.tsv).

The historical test measured neither these costs nor AI sales assistance. All three interactive examples are invented. No study records are redistributed. Independently verify the inputs and assumptions before acting. No accounts or settlements are modified.
