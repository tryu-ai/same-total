# Frozen question for the small pilot

End Close RecBench 0.1.0. We read the small input schemas, example fields, date offsets and aggregate collision counts before choosing these rules. No answer tables or labels have been opened. The initial outline is in selection.md. We will inspect small results, document changes, then freeze for separate tests on medium and, if practical, large. No official score, blind leaderboard or claim of real financial losses.

## Ledger to settlement

A pair means a ledger transaction and one processor settlement line. Partial captures may legitimately create multiple links. Score direct pairs against published links. Also count ledger rows where the entire nonempty predicted set equals the entire true set, the number with any prediction, the unmatched queue, and the number with a wrong or incomplete suggestion. Use every input ledger row in the denominator for coverage. Correct abstention is counted separately. IDs order no evidence. No netting across currencies.

1. **Raw.** Equality on processor, entity, transaction role, gross currency and full processor transaction reference. Keep all qualifying rows.
2. **Unique raw.** Keep the raw candidates only when both directions are unique.
3. **Eager.** Treat capture references with -1 and -2 suffixes as parts. Join on the parent reference. Where the ledger processor reference is missing, try a full merchant order reference. Keep all candidates, even duplicates.
4. **Hold.** Require a unique compatible bundle, plus one settlement row or both explicit capture parts, consistent scope and the ledger's signed amount whenever gross amounts are present. No duplicated references.
5. **Batch.** Same, also resolving duplicate processor line references only when the payload agrees, only one copy has a batch ID, and that batch is corroborated by a separate payout count, signed net sum and metadata. Hold groups that remain indistinguishable. Missing batch by itself never excludes a singleton.
6. **Residual.** After these high-evidence links, try the remaining ledger items without a reference. Only use compatible groups with no merchant reference or a proper prefix, known signed gross amount, matching scope and sales date within one UTC day. Both sides must have exactly one eligible candidate. No fee or conversion inference on absent gross amounts. No use of model training, private IDs as features, table order, seed or label information.

## Payout to statement

Evaluate the available payout headers only. Missing-report reconstruction and subset sums are outside this experiment. Make a separate count of true links whose payout has no supplied header. Match on processor account pattern, currency, expected date and signed amount. Compare all candidates, one-to-one only, full-reference matches with a unique counterpart and full-reference anchors followed by mutual singletons among remaining pairs. Suppress conflicts. Include missing deposit references in the denominator. Score at the pair and full-payout levels.

## Decision

Use pair precision ≥ 99.9% as a descriptive constraint from the public card. Never call this a deployment guarantee. Among methods compare fully correct coverage, wrong links in absolute numbers and review volume. Primary: batch vs hold. A helpful result must recover additional fully correct ledger rows without increasing the number of incorrect links in that comparison. Show whether the extra residual stage trades mistakes for coverage. Record differences for each scale separately. An improvement below 1 in 1,000 ledger items is too small to feature as a general workflow change, absent separate evidence of high per-error cost. Never equate held-back rows with verified savings.
