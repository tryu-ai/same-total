# How much support is enough to resolve a duplicate?

Independent replication notes, 14 December 2026 in Beijing. Uses End Close’s [RecBench release 0.1.0](https://huggingface.co/datasets/end-close/recbench/blob/8cf65de21434a480cb3a499e3c39246c9e8b744a/README.md), synthetic data under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [All 292 aggregate rows](counts.csv) · [Changes and credit](NOTICE) · [Offline demo](https://tryu-ai.github.io/same-total/#study-en).

## What the experiment measures

Given a ledger entry, which settlement lines belong to it? For a visible payout, which bank entry belongs to it? A correct proposal must identify the **entire nonempty set of supported links**. The first question allows multiple settlement lines per transaction. Both tasks count withheld cases. We did not attempt reconstruction of unbundled payouts, the benchmark's full exception task, or automatic posting. We found the versioned data release but could not verify a matching public evaluator for this snapshot. This is independent scoring. Do not compare these results to an official leaderboard.

The separate four-column CSV utility assumes stable keys on two versions of one export. It does no probabilistic or heuristic matching. The synthetic experiment below assumes more fields, can abstain, and addresses a different task.

### Design history

1. Read the dataset description. Write a [scoping note](selection.md). Inspect small operational schemas and collision patterns, then write [rules](rules.md). Local notes and checksums document choices. They provide no independently verifiable preregistration.
2. Run a small pilot. [Original ledger SQL](pilot/ledger.sql) produced 990,060 proposed batch links, all supported. Of 981,316 ledger rows with a proposal, 934 were incomplete. These records had no gross values and the code recognized only the first two parts of a three-part capture.
3. Require observed suffixes 1 through K without gaps, or one unsuffixed record. Bundle only compatible rows. Where gross amounts exist, require them to sum exactly. Retest on small. Read [the correction and holdout plan](holdout.md). The small tier is development data.
4. Freeze [ledger.sql](ledger.sql), [bank.sql](bank.sql), the plans and retrieval code using [freeze.sha256](freeze.sha256). Run each larger tier on operational tables and hash the completed prediction manifest **before** retrieving its four answer tables. Both tiers use the same generator as small. Different scales and seeds do not establish external validity.
5. On large, the original partition writer exceeded its self-imposed 15 GB temporary disk ceiling before any ledger shard could run. Reducing concurrent writer sizes and using two threads for that step fixed the issue. We retained the complete bank shard after checking its hash and kept the same 96 ledger partitions. The matching SQL never changed. The Arrow and NumPy counter and artificial counterexamples were developed during follow-up, after development results were known.

Local hashes of prediction manifests recorded before the corresponding answers were downloaded follow. These receipts include elapsed time and physical file hashes and are not expected to match a fresh run. Verify [counts.csv](counts.csv) to compare the reproducible result.

```text
medium  0b5a08b962d075b1ac91bc5f91300de8d9b262dc260d593bb0f9cf93e0e7a3fc
large   672df3ce6e2b9582bb1b1205804d63b1ca6b45b4f5a7a272a0319226dfaa73eb
```

### Evidence available at prediction

Operational views are ledger, settlement lines, payout headers and bank statements. IDs that identify a row within one side are opaque. Partitioning and joins do not rank them. We do not use the file position, generator internals, seed or answer fields for matching. Full cross-source references are deliberately used, which is a strong feature of this generator.

- **Raw** joins on entity, processor, transaction role, currency and full processor reference. **Unique** keeps mutual singletons of that join.
- **Eager** recognizes part suffixes for captures. With no ledger processor reference it tries the exact merchant order reference. It accepts all compatible candidates at that stage.
- **Hold** and **batch** first compute compatible bundles with the part rules above. With a ledger processor reference, a present merchant reference must agree at least as a prefix. Without it, the order reference must agree in full. Accepted ledger and bundle matches must be one-to-one. Hold skips all recovered repeats.
- **Batch** may resolve repeated references when the relevant payload fields agree, exactly one copy has a batch ID, and that batch's signed net total, count, processor, entity, settlement currency and sales date match a supplied header. If a repeat is unresolved, the whole parent is held. A unique line need not have a batch. This assumes an informative batch assignment. It does not certify the header or assign a causal reason for duplicates.
- **Residual** adds narrowly constrained mutual singletons without ledger processor reference and with a known signed gross, matching currency, role, scope and at most one day difference. Merchant references must be missing or proper prefixes at this stage. This diagnostic recovered 700,877 more large-tier groups. Its precision may fail under repetitive pricing or missing observations in another distribution.
- **Bank** candidates match this dataset's processor account naming convention, currency, expected date, direction and signed amount. The four rules keep all, mutual singletons, unique full reference substrings, or those reference matches followed by remaining mutual singletons. The last step excludes any unresolved reference conflict. Missing payout headers are outside the input scope.

## Primary comparison

Apply a zero-extra-errors constraint comparing batch with hold. Feature only gains of at least one in a thousand ledger records in the absence of a separate cost case. Show the change in both review queue and total records.

| Scale | Ledger rows | Held by hold | Held by batch | Extra fully correct sets | Extra unsupported links | Relative queue change | Share of all rows recovered |
|---|---:|---:|---:|---:|---:|---:|---:|
| Small, revised | 999,005 | 17,956 | 15,266 | 2,690 | 0 | −14.98% | 0.269% |
| Medium | 10,003,656 | 181,135 | 152,973 | 28,162 | 0 | −15.55% | 0.282% |
| Large | 100,053,243 | 1,817,850 | 1,536,149 | 281,701 | 0 | −15.50% | 0.282% |

On large, the remaining 1,536,149 cases under batch consist of 1,012,366 missing-reference cases, 484 unresolved duplicates, 379,758 explicitly ambiguous items and 143,541 unmatched records. The last two categories cannot be treated as routine missed matches. The broader residual method leaves 835,272 cases. A shorter queue alone does not prove less effort.

Large also has 3,594,606 visible payout headers and 53,355 published payout links with no visible header. Of the visible cases, the all-candidates bank method proposed 3,744,812 pairs, 150,206 absent from the reference links and 150,207 unsupported under the stricter criterion. The anchored method proposed one link per visible header. All agree with the recorded choice. **One proposal concerns a payout labeled non-matchable**. We count that as unsupported. Full-reference-only abstained on 311,545 payouts, including this one.

### Checks and limits

- `proposed_links` counts distinct proposed pairs. `false_links` counts pairs absent from the published links. `unsupported_links` includes those plus any proposed true pair on a case labeled non-matchable. `supported_links / proposed_links` is link precision. A group is complete only with an exact nonempty supported set. Partial means a strict nonempty supported subset. Wrong groups have any unsupported proposal. Held means empty. The four counts partition the inputs.
- The pair threshold of 99.9% described in the data card is informative, not a decision to post. The pilot passed even with 934 missing parts. Comparative choices are constrained by the synthetic generator. No statistical claim about real error rates follows from observing zero wrong links.
- The independent counter uses the same verified inputs and prediction files. DuckDB partitions the second pass using a different hash and partition count. Arrow looks up each target's owner directly. NumPy counts supported and withheld rows by class. All 292 aggregate rows agree across four runs. Both counters share the same label definitions. This check cannot validate the benchmark itself.
- [Constructed tests](tests/test_rules.py) make the rule fail in two ways. Corrupt attribution between otherwise identical copies preserves the header's count and amount. A missing final capture with no independent expected gross or count can also look complete. The tests include changes to row order and opaque keys, conflicts, gaps and withheld cases. These are illustrative counterexamples, not estimates of how often they occur.
- The result is conditional on these reference conventions, exact arithmetic, date window, class labels and record availability. Real ingestion needs independent controls for provenance, currency semantics, posted status, reversals, transformations, delays and access permissions. No claim of saved labor, monetary loss prevented, audit sufficiency or financial advice.


## Reproduction

Tested with Python 3.14.6, DuckDB 2.0.1, NumPy 2.5.5, PyArrow 26.0.1, curl and Node 26.0.0. Use a version of Python supported by the pinned wheels. The app and built-in game need only a modern desktop browser. Start with the small tier. Keep the work directory distinct from both this repository and the data cache. Do not mirror the labels, raw data or per-row outputs.

```sh
python3 -m venv ../same-env
. ../same-env/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
node --test tests/check.cjs
python build.py --check

cache=../same-data
work=../same-runs
tier=small
python fetch.py "$cache" "$tier" ledger settlement_lines payouts bank_statements
python predict.py "$cache" "$tier" "$work" --pilot
python predict.py "$cache" "$tier" "$work"
python fetch.py "$cache" "$tier" truth_ledger_processor labels_ledger truth_payout_bank labels_payout
python grade.py "$cache" "$tier" "$work" --pilot
python grade.py "$cache" "$tier" "$work"
python verify.py "$cache" "$tier" "$work" --pilot
python verify.py "$cache" "$tier" "$work"
python study.py "$work"
```

For the larger scales, repeat for `tier=medium` and then `tier=large`, omitting all `--pilot` lines. The selected large files total 5.95 GB compressed. Allow substantial extra temporary space and memory. Tested on a 32 GB machine with more than 50 GB of free disk, without a GPU. Start from a fresh run folder after changing a dependency, implementation or partition count. Use a new folder to reproduce prediction from scratch. Completed shards and sources are hash-checked before reuse.

The published scores are the unsmoothed observed counts. `python study.py "$work"` compares completed reports with the appropriate rows of [counts.csv](counts.csv). To regenerate the entire file after all four runs use `python study.py "$work" --export`. Use `python study.py` to view the main comparison without any data download. Optional browser tests require Playwright (tested with 1.66.0) and Chrome. Run `python tests/browser.py`. Rebuilding the cover with `python tests/cover.py` also requires Pillow.
