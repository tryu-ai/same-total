# Second and third scales

14 December 2026 in Beijing. We saw small development outcomes before this note. We have read medium and large manifest metadata only. No records, answer labels or results from the two larger tiers were used to choose the logic.

## Pilot correction

On the development set the first batch rule gave 990,060 proposed edges, none false. Yet 934 of the 981,316 proposed ledger groups were incomplete. Every one linked two lines of a three-line capture in a feed without gross amounts. The pilot only recognized suffixes -1 and -2. This failure survives a perfect pair precision check.

We now recognize a terminal hyphen and positive part number up to three digits for capture references at least ten characters long in this format. A bundle must be one unsuffixed line or contiguous parts from 1 through K, with K at least 2, no repeated part and no unresolved duplicate elsewhere in the observed group. We cannot identify a wholly missing tail of a series from numbering alone. Where signed gross values exist, the full sum must still agree. The residual stage never guesses fees to recover absent gross amounts. This revision gave 983,739 complete nonempty ledger groups under batch on small. The exercise is a design example. Different processors and formats require other rules.

## Freeze and tests

Freeze ledger.sql and bank.sql before retrieving the other tiers. Keep the rules in rules.md, updating suffix handling for the eager, hold, batch and residual methods as described above. Inputs, predictions, and scoring are separate phases. Use processor and entity as partition fields for memory only. Keep one independent prediction per pair and method. The full release has 999,005, 10,003,656 and 100,053,243 ledger rows on the three tiers. Both held-out scales come from the *same synthetic generator*.

For every method count all proposed edges and compare with the published links. Count an asserted link on an explicitly non-matchable item as unsupported even if it agrees with a hidden generator choice. Report unsupported edges, false edges against recorded links, distinct covered ledger groups, fully correct nonempty groups, incompletely correct groups, groups with any unsupported link, and withheld groups separately. For the header-to-bank test only evaluate present payout headers. The input is not sufficient to test reconstruction of missing batches by these rules. Compare the number of true links and identified groups covered, plus false matches. Report any rerun failures.

Retain the original decision rule for batch vs hold. Even one extra false edge fails the zero-additional-errors criterion. Do not substitute a different primary comparison after seeing outcomes. Stress tests inspired by the first results must be marked exploratory. No claims about a new state of the art, automatic posting, real books or dollar savings.
