# ScholarChain evaluation (Phase 16)

This document reports the seven evaluation groups of Phase 16.
It is offline: every figure comes from data and records kept up to Phase 16.
It computes no new number.
Each table or number group names its source.
Each group separates measured facts, interpretation, missing data and negative results.
"Recorded" marks a value copied from an earlier record and not recomputed.
CST is UTC-6.

Review state: a first trace check of this document ran
([review report](agent-runs/phase-16/review-report.md)).
It returned REQUEST_CHANGES: 0 CRITICAL, 0 MAJOR, 5 MINOR and 3 NIT.
The one repair round for those findings is applied here.
The re-check result belongs in `review-report-02.md` in the same folder.
This document states no re-check outcome.

Completeness check (Phase 17, no number recomputed): methods, raw-result pointers,
tables, uncertainty statements and threats to validity are present.
**Plots are largely missing:** the only plots are two SVG files of sampled Neptune
capacity for experiment B,
[collection 1](../experiments/derived/neptune-b-emr-burst-exp-20261129t161731z.svg)
and
[collection 2](../experiments/derived/neptune-b-emr-burst-exp-20261130t041558z.svg).
This document embeds neither, and there is no plot for any other group.
Uncertainty is given for entity resolution (intervals) and agent first-pass acceptance;
performance has no interval, variability or baseline.

## Freeze of raw inputs

The raw inputs were frozen before conclusions were written.
The list is [frozen-raw.sha256](agent-runs/phase-16/frozen-raw.sha256).
It has 1463 lines.
Its SHA-256 is
`af33f5813cb787a4f334f5d730def0e4176652fbcbec85c16bb22bb77a00fd9d`.

The first 1314 lines are the Part 1 list.
Their SHA-256 is
`e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6`.
Part 2 appended 149 lines.
Sources: [step-00f](agent-runs/phase-16/step-00f-experiment-engineer-report.md) and
[step-00g](agent-runs/phase-16/step-00g-experiment-engineer-report.md).

The documentation task replayed these from the repository root.
All exited 0.

```bash
wc -l docs/agent-runs/phase-16/frozen-raw.sha256
sha256sum docs/agent-runs/phase-16/frozen-raw.sha256
head -n1314 docs/agent-runs/phase-16/frozen-raw.sha256 | sha256sum
timeout 570 sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256
```

### Limits of the freeze

- Lines with absolute paths can be checked only on this machine.
  They point to files in the main checkout and in this worktree, many of them ignored
  by git.
  Removing the worktree or a `target/` folder makes them fail.
  step-00g counts 15 such lines among the appended ones.
  step-00f counts 852 main-checkout files in the Part 1 list.
- Nine appended lines are Spark test XML files under `modules/spark/target/`.
  Any `sparkAnalytics` test run or `sbt check` overwrites them.
  A later failure of only those nine lines would come from that rewrite.
- Most frozen run outputs had no earlier hash.
  The freeze fixes their content only from the day it was made.
- Some cited inputs no longer existed at the Part 1 freeze, among them the original
  Phase 09 benchmark output.
  step-00f lists them.
- Source code is mostly pinned by commit and not by hash.
- Living documents are not frozen.
  The E3 script reads seven unlisted inputs: one git blob and six Phase 16 files that
  it pins by SHA-256
  ([agent report](agent-runs/phase-16/agent-report.md)).
- A matching hash shows that a file did not change.
  It does not show that the file is correct.

## Summary

| Group | State |
|---|---|
| 1 Entity resolution | Measured on a gold set with 13 known label errors |
| 2 Graph correctness | Measured on one local 25k run; two findings open |
| 3 Retrieval | MISSING DATA: experiment G never ran |
| 4 Answer quality | MISSING DATA: experiment G never ran |
| 5 Performance and elasticity | One failed run (experiment B); most items missing |
| 6 Agentic software factory | Counted up to a cutoff; hand-coded by one agent |
| 7 Reproducibility | Mixed; pipeline replay not demonstrated |

## Group 1: entity resolution

Sources: [er-metrics.json](../experiments/phase-16/results/er-metrics.json),
[er-tables.md](../experiments/phase-16/results/er-tables.md),
[step-01a](agent-runs/phase-16/step-01a-experiment-engineer-report.md).
Script: [er_eval.py](../experiments/phase-16/er_eval.py).

### Measured: sample

- The [gold file](../datasets/gold/er-gold-v1.csv) has 280 rows.
- Researcher rows: 153 MATCH, 13 NON_MATCH, 39 UNSURE.
  Work rows: 75 MATCH, 0 NON_MATCH.
- The decision run is `run-02cecabcf3e68312`, policy er-v1.
  Every gold pair has exactly one decision, with 0 endpoint or kind mismatches and
  0 duplicate pair IDs.
- 134 items compared with the Phase 05 evaluation gave 0 mismatches.

### Known NON_MATCH labelling errors

**All figures below include 13 labels that are known errors
(Phase 05 human decision 04).**
The record says all 13 researcher NON_MATCH labels were judged by "different chapter"
and not "different person", which was the wrong question for researcher pairs.
They include one pair with equal ORCID iDs.
The human did not relabel or rerun.

- As recorded, the 10 researcher false positives are likely not real errors of er-v1.
- Researcher and combined precision are therefore understated.
- The reject side is effectively unmeasured.
- The researcher set has no valid NON_MATCH label, and the work set has none.
- Of the 13, er-v1 accepted 10 and left 3 unresolved.
  Accepted by path: 4 DETERMINISTIC_BIBLIOGRAPHIC, 1 EXACT_ID, 5 PROBABILISTIC.
  The 3 unresolved are PROBABILISTIC.
- No label was changed.

### Measured: confusion matrix (labels as written)

Cells are ACCEPTED / REJECTED / UNRESOLVED / CONFLICT.
Sources: er-metrics.json (`measured.researcher` and `measured.work`, then
`all paths`, `confusion`) and step-01a.

| Kind | Label MATCH | Label NON_MATCH |
|---|---|---|
| researcher | 151 / 0 / 2 / 0 | 10 / 0 / 3 / 0 |
| work | 71 / 0 / 0 / 4 | 0 / 0 / 0 / 0 |

### Measured: metrics by matching path

Only MATCH and NON_MATCH rows count.
Precision is TP/(TP+FP).
Recall is TP over all MATCH labels.
Coverage is (TP+FP+TN+FN) over labeled.
Brackets are Wilson 95% intervals.
The F1 interval is a bootstrap over pairs (seed 20261129, 10,000 resamples).
EXACT = EXACT_ID, DET = DETERMINISTIC_BIBLIOGRAPHIC, PROB = PROBABILISTIC,
LLM = LLM_ADJUDICATED.
Source for the three tables: er-tables.md.

| Kind, path | n | TP/FP/TN/FN | Unresolved / conflict |
|---|---|---|---|
| researcher, all | 166 | 151/10/0/0 | 5 / 0 |
| researcher, EXACT | 33 | 32/1/0/0 | 0 / 0 |
| researcher, DET | 11 | 7/4/0/0 | 0 / 0 |
| researcher, PROB | 122 | 112/5/0/0 | 5 / 0 |
| work, all (all EXACT) | 75 | 71/0/0/0 | 0 / 4 |
| combined, all | 241 | 222/10/0/0 | 5 / 4 |
| combined, EXACT | 108 | 103/1/0/0 | 0 / 4 |
| combined, DET | 11 | 7/4/0/0 | 0 / 0 |
| combined, PROB | 122 | 112/5/0/0 | 5 / 0 |

| Kind, path | Precision | Recall | F1 |
|---|---|---|---|
| researcher, all | 0.938 [0.889, 0.966] | 0.987 [0.954, 0.996] | 0.962 [0.939, 0.981] |
| researcher, EXACT | 0.970 [0.847, 0.995] | 1.000 [0.893, 1.000] | 0.985 [0.952, 1.000] |
| researcher, DET | 0.636 [0.354, 0.848] | 1.000 [0.646, 1.000] | 0.778 [0.533, 0.952] |
| researcher, PROB | 0.957 [0.904, 0.982] | 0.982 [0.938, 0.995] | 0.970 [0.946, 0.988] |
| work, all | 1.000 [0.949, 1.000] | 0.947 [0.871, 0.979] | 0.973 [0.944, 0.993] |
| combined, all | 0.957 [0.922, 0.976] | 0.974 [0.944, 0.988] | 0.965 [0.946, 0.981] |
| combined, EXACT | 0.990 [0.948, 0.998] | 0.963 [0.908, 0.985] | 0.976 [0.951, 0.995] |
| combined, DET | 0.636 [0.354, 0.848] | 1.000 [0.646, 1.000] | 0.778 [0.533, 0.952] |
| combined, PROB | 0.957 [0.904, 0.982] | 0.982 [0.938, 0.995] | 0.970 [0.946, 0.988] |

| Kind, path | Coverage | Unresolved rate |
|---|---|---|
| researcher, all | 0.970 [0.931, 0.987] | 0.030 [0.013, 0.069] |
| researcher, EXACT | 1.000 [0.896, 1.000] | 0.000 [0.000, 0.104] |
| researcher, DET | 1.000 [0.741, 1.000] | 0.000 [0.000, 0.259] |
| researcher, PROB | 0.959 [0.908, 0.982] | 0.041 [0.018, 0.092] |
| work, all | 0.947 [0.871, 0.979] | 0.000 [0.000, 0.049] |
| combined, all | 0.963 [0.931, 0.980] | 0.021 [0.009, 0.048] |
| combined, EXACT | 0.963 [0.909, 0.986] | 0.000 [0.000, 0.034] |
| combined, DET | 1.000 [0.741, 1.000] | 0.000 [0.000, 0.259] |
| combined, PROB | 0.959 [0.908, 0.982] | 0.041 [0.018, 0.092] |

- LLM has 0 labeled pairs for every kind, so its metrics are n/a.
- Work pairs on DET and PROB also have 0 labeled pairs.
- No MATCH was rejected, so recall over decided pairs only is 1.000 for both kinds.
- Over the whole gold decision run the unresolved rate is 5/347 = 0.0144.

### Measured: runs without gold labels

These runs have no precision or recall.
LLM decisions are 0 in each.
Recounts equal each run's own counters.
Sources: er-metrics.json (`runs`) and step-01a; per-path counts are in er-tables.md.
Decision and unresolved totals are each run's `decisions` and `unresolvedAll` values.
Rates are those `unresolvedAll` values, rounded.
Accepted, rejected and conflict totals are the RESEARCHER value plus the WORK value
in `byKind`, `byOutcome`:

| Run | Accepted | Rejected | Conflict |
|---|---|---|---|
| gold | 267 + 71 = 338 | 0 + 0 = 0 | 0 + 4 = 4 |
| v1b | 48 + 0 = 48 | 0 + 0 = 0 | 0 + 0 = 0 |
| 25k | 108,154 + 14,251 = 122,405 | 770,827 + 693 = 771,520 | 1,970 + 21 = 1,991 |

For 100k the same sums are:

- accepted: 487,091 + 56,760 = 543,851;
- rejected: 3,918,324 + 10,236 = 3,928,560;
- conflict: 22,362 + 565 = 22,927.

| Run | Decisions | Accepted | Rejected |
|---|---|---|---|
| gold `run-02cecabcf3e68312` | 347 | 338 | 0 |
| v1b `run-b1098fbaba96c360` | 60 | 48 | 0 |
| 25k `run-cb5a0421c406737d` | 903,286 | 122,405 | 771,520 |
| 100k `run-85fd79957d197ffc` | 4,561,097 | 543,851 | 3,928,560 |

| Run | Unresolved | Conflict | Unresolved rate |
|---|---|---|---|
| gold | 5 | 4 | 0.0144 |
| v1b | 12 | 0 | 0.200 |
| 25k | 7,370 | 1,991 | 0.0082 |
| 100k | 65,759 | 22,927 | 0.0144 |

### Sensitivity views: not a measurement

These are hypothetical, and no label was changed.
Source: er-metrics.json and step-01a.

- Dropping the 13 known errors leaves 151 accepted MATCH rows and no negative.
  "151/151" would be true by construction and says nothing about false merges.
- If every UNSURE row were a non-match, researcher precision would be
  151/200 = 0.755.
- If every UNSURE row were a match, it would be 190/200 = 0.950.
  This view still counts the 10 known-error false positives.

### Interpretation

- The gold set shows that er-v1 accepted most labeled matches in this sample.
- It does not show how often er-v1 merges two different people or works.
- The metrics do not transfer to the 25k or 100k runs.
  Those runs use more paths and make many rejections that nobody labeled.

### Missing data and negative results

- No valid NON_MATCH label, and no work NON_MATCH.
- er-v1 rejected 0 pairs in the gold run.
- 39 UNSURE rows, all researcher pairs and all accepted, are in no metric.
- One labeller; no second labeller and no agreement figure.
- No LLM-adjudicated pair, so LLM adjudication is not evaluated.
- No gold labels for the v1b, 25k or 100k runs.
  v1b is unlabeled and unused (Phase 05 human decision 03).
- The queue is a stratified selection from 347 candidates of one small run.
  Metrics are not reweighted to a population.
- Pairs cluster by name and publication, so the intervals are likely too narrow.

## Group 2: graph correctness

Sources:
[step-01a](agent-runs/phase-16/step-01a-experiment-engineer-report.md),
[graph census](../experiments/phase-16/results/graph-census-25k.json),
[check log](../experiments/phase-16/results/graph-check.stdout.log),
[script](../experiments/phase-16/graph_check.py).

The target is the local Spark run `run-ccf619c509611f06` (spark-v4, 25k).
The census is a full read of its JSON-lines export by independent standard-library
code, so it has no confidence interval.
It is one run, with no run-to-run variability.
Parquet equality was not checked here.

### Measured: referential integrity

Source: graph census.

| Edge type | Edges resolved / edges |
|---|---|
| AUTHORED | 92,675 / 92,675 |
| COAUTHORED_WITH | 337,677 / 337,677 |
| AFFILIATED_WITH | 38,941 / 38,941 |
| HAS_TOPIC | 37,239 / 37,239 |
| PUBLISHED_IN | 37,167 / 37,167 |
| all | 543,699 / 543,699 |

Further results, from the graph census and step-01a.
The census holds per-window values, not all-window totals.
Each total is the sum over the windows 1950-2026, 2000-2009, 2010-2014 and 2015-2026,
in that order.
The 341,488 total is the `supportReferenceIntegrity` sum:
170,744 + 48,000 + 31,932 + 90,812 (numerators and denominators are equal).

- Supporting-work references resolving to Work nodes: 341,488 / 341,488.
- Metrics rows whose ID is not a Researcher node: 0 of 167,600.
- AUTHORED years differing from the Work year: 0 of 92,675.
- Coauthor-table rows with a matching graph edge: 337,677 / 337,677.

### Measured: duplicate and orphan rates

Source: graph census, as laid out in step-01a.

| Duplicate key | Duplicates / rows |
|---|---|
| node ID over the five labels | 0 / 118,960 |
| edge ID over all graph edges | 0 / 543,699 |
| logical edge, per edge type | 0 of each type's rows |
| coauthor table, edge ID within window | 0 / 337,677 |
| coauthor table, unordered pair within window | 0 / 337,677 |
| metrics, researcher within window | 0 / 167,600 |
| mention under two Researcher nodes | 0 / 136,266 |

This measures key duplicates only.
It does not measure two nodes that stand for one real person or paper.

| Label | Orphans / nodes |
|---|---|
| Researcher | 0 / 81,351 |
| Work | 0 / 25,020 |
| Topic | 0 / 1,945 |
| Venue | 0 / 5,326 |
| Institution | **849 / 5,318 (0.160)** |
| all | 849 / 118,960 (0.0071) |

- Not counted as orphans: 36 / 81,351 researchers have no coauthor edge in any window,
  which equals the recorded singletons of 1950-2026.
- Works without a topic: 12,607 / 25,020 (0.504).
  Works without a venue: 74 / 25,020.

### Measured: coauthor-edge support rate

- An edge row is supported if at least one existing supporting work has AUTHORED edges
  from both researchers and a year in the window.
- The support rate is **337,677 / 337,677 = 1.000** (step-01a; per window in the
  census).
- The three conditions also hold for 341,488 / 341,488 supporting references.
  In each window, the census values `supportReferenceIntegrity`,
  `supportReferenceBothAuthorsRate` and `supportReferenceInWindowRate` are the same
  four numbers summed above.

**One completeness result failed.**

- The first rule, written before the first run, says every pair with AUTHORED edges to
  one work should list that work as support.
  It does **not** hold.
- It gives 176,992 pair-work incidences, while the run records 170,744, a difference of
  6,248.
  This is the only mismatch in 26 comparisons with the recorded run.
- Pairs absent from the table: 6,020 (1950-2026), 3,775 (2000-2009),
  1,136 (2010-2014) and 1,201 (2015-2026).
- Existing edges with an incomplete support list: 11, 7, 1 and 2 by window.
  So 337,656 / 337,677 rows pass all checks (step-01a).
  This is the census `coauthorEdgeAllChecksRate` summed over the windows:
  168,566 + 47,279 + 31,667 + 90,144 = 337,656, of
  168,577 + 47,286 + 31,668 + 90,146 = 337,677.
  No table pair is unexpected.
- A second rule was added after the gap was seen (post hoc): a pair counts only if one
  source record lists a mention of each.
  It gives exactly 170,744 incidences, with 0 pairs missing and 0 extra.

### Measured: known small-graph tests

`sparkAnalytics/test` ran once in this worktree at commit `383004d`:
exit 0, 48 passed, 0 failed, 0 errors.
This was not `sbt check`.
Sources: [test log](../experiments/phase-16/results/sbt-sparkAnalytics-test.log),
[test summary](../experiments/phase-16/results/spark-known-graph-tests.json),
step-01a.
The documentation task did not replay it, because the run would overwrite frozen files.

| Property | Tests passed |
|---|---|
| degree and collaboration counts | 2 / 2 |
| component | 2 / 2 |
| path | 6 / 6 |
| community | 2 / 2 |
| bridge | 3 / 3 |
| k-core | 2 / 2 |

One test counts under both bridge and k-core.
Tests were assigned to properties by name.
The implementing role wrote these tests.
The Phase 06 gate note records that review 1 rechecked the expected values by hand.
Phase 16 did not recheck them.

### Measured: recomputed values on the real graph

Independent union-find, k-core peeling and counts matched every researcher row in
every window.
Source: graph census and step-01a.

| Window | Rows | Components | Largest | Max core, uncapped |
|---|---|---|---|---|
| 1950-2026 | 81,351 | 15,830 | 8,615 | 74 |
| 2000-2009 | 30,135 | 7,725 | 154 | 19 |
| 2010-2014 | 17,347 | 4,505 | 66 | 54 |
| 2015-2026 | 38,767 | 7,894 | 909 | 74 |

The exported core cap is 64; 75 researchers in 1950-2026 are at or above it.
Degree, publication count, weighted degree, component partition and capped coreness
matched.
The weighted-degree match is an observed equality, not checked against the spec's
formula.

**Not recomputed on the real graph:** communities, bridge score, participation
coefficient, cross-community edges, path evidence, distance statistics, total
coauthor occurrences, team measures and temporal comparisons.

### Measured: sampled provenance audit

Seed 20261129.
The population is all 337,677 coauthor edge rows of the four windows.
The supplement draws 50 rows with weight 2 or more and is not pooled into a population
estimate.
Each edge has 20 checks, from graph rows back to the three 25k sample source files.
Sources: [audit table](../experiments/phase-16/results/graph-provenance-audit.md),
[audit data](../experiments/phase-16/results/graph-provenance-audit.json),
step-01a.

| Stratum | Passed | Pass rate | Wilson 95% |
|---|---|---|---|
| simple random | **199 / 200** | 0.995 | [0.972, 0.999] |
| multi-publication supplement | 50 / 50 | 1.000 | [0.929, 1.000] |

- **The failed edge is kept:** `e:co:af8cb628d266792edc9be42e`, failed check
  `yearSupportedByASourceRecord`.
- The graph year is 2002.
  The records that traced the two authors say 2003.
  Another member record says 2002, so the year has source support, but not from this
  pair's trace.
  The check was not relaxed.
- Year disagreements of this kind were not counted over all edges.
- The sample hit none of the 21 incomplete-support rows; the census covers them.

### Open findings, carried to owners and not repaired in this phase

1. **Same-name researchers on one work.**
   Of the 6,248 incidences, 1,203 are pairs of distinct Researcher nodes with the same
   display name.
   Separately, 2,501 of 25,020 works have more researchers than the largest source team
   of any member record.
   The cause is not interpreted as a measured fact.
   The work order carries it to spark-engineer and entity-resolution-engineer
   ([STATUS.md](../STATUS.md)).
   step-01a also names documentation-engineer for disclosure.
2. **849 orphan Institution nodes.**
   The cause was not established.
   The recorded `affiliationRefsMissing` value (949) counts something else.
   STATUS.md says the orchestrator names the owner under
   [agents.md](agents.md); step-01a names spark-engineer.

### Interpretation (not measured)

- The coauthor graph appears to require co-listing in one source record.
- Merged works appear to hold the same person twice where ER did not merge mentions
  across sources.
  That would inflate researcher counts and publication lists.
  How often it is truly one person was not measured.
- AUTHORED and COAUTHORED_WITH are therefore not mutually complete.
- Whether the spec or [spark-jobs.md](spark-jobs.md) states this rule was not checked
  in the audit task.

### The run that was not recomputed

The Phase 06 local run `run-4903a4f9eabba786` has Parquet output only.
No Parquet reader was available, so no integrity, duplicate, orphan, support or audit
figure is claimed for it.
Recorded values from
[graph-recorded-runs.json](../experiments/phase-16/results/graph-recorded-runs.json):

- `run-4903a4f9eabba786`: SUCCEEDED, 77 invariants, 0 failures, 79 researchers,
  76 edges, 29 components, 4 of 120 paths.
- Its successor `run-769e0d672ecd3c19`: 94 invariants, 0 failures, 81 researchers,
  78 edges.

**It is superseded and had a recorded defect** (Phase 06 review 1, MAJOR-1):
unresolved and conflict pairs were merged through chains of accepted links.
All 77 invariants passed anyway.

### Negative results recorded for graph runs

These are recorded values, quoted through step-01a.
The 100k attempt and rerun facts below are **record only, with no retained output**.
Phase 16 computed none of them.
For the first two attempts, the one frozen file named by step-00f is the manifest of
`run-c4b35c788d05a93c`, which states no outcome.
The rerun `run-74832c9d4a53a2b0` is not in the freeze list.
Their original records are the
[Phase 08 report](agent-runs/phase-08/step-00-spark-engineer-report.md) and the
[Phase 08b report](agent-runs/phase-08b/step-01-spark-engineer-report.md).

- 100k attempt 1: out of memory.
  Attempt 2: killed at the 90-minute limit.
- 25k run `run-c73766e8001fce5a`: 1 of 110 invariants failed (components not
  converged), and 0 of 120 paths were found in every window.
- The fixed run `run-ccf619c509611f06`: 114 invariants, 0 failures; paths found over
  requested 85/85, 63/63, 52/52 and 78/78.
  Targets are now drawn as reachable, so "all found" does not measure reachability.
- 100k rerun (Phase 08b): out of memory, machine unresponsive about 10 hours, past a
  4-hour limit that the agent did not enforce.
  **No local 100k graph analytics exists.**
- 25k chain: 7 self-pairs dropped; 949 missing affiliation references;
  615 researcher clusters cut (888 accepted links refused); 4 work clusters cut
  (5 refused); 5,972 researchers flagged unresolved and 1,246 identity conflict.
- Hadoop 25k run: 6 OpenAlex records rejected; J07 conflict records 589 and duplicate
  records 84,845; 5 works without authors.

step-01a did not read every minor finding or every later record for graph problems.

### Missing data

- Any recomputed figure for `run-4903a4f9eabba786`.
- A local 100k graph.
- Labels for the 1,203 same-name pairs.
- Repeated Spark runs; the successive versions are not repeats.
- Integrity of the cloud stores, which no longer exist.
- Source checks beyond the three 25k sample files.
  The audit cannot tell whether source metadata is true or whether linked mentions are
  one person.

## Group 3: retrieval. MISSING DATA

Source: [step-01](agent-runs/phase-16/step-01-experiment-engineer-report.md).

### Measured

Nothing.
No retrieval was run, and no value of K is reported, because nothing was ranked.

- Experiment G (benchmark capture) never ran.
  It has a manifest and no raw run.
- Experiment E (retrieval modes) derives from G's capture, so it has no input.
- [missing.csv](../experiments/derived/missing.csv) records that G has no raw run.
  It has no separate run row for E.
- The derived G and E tables hold only header lines.
  That means no data, not zero.

### Missing data

| Required metric | graph-only | vector-only | fused |
|---|---|---|---|
| Recall at K | MISSING | MISSING | MISSING |
| Precision at K | MISSING | MISSING | MISSING |
| Mean reciprocal rank | MISSING | MISSING | MISSING |
| nDCG | MISSING | MISSING | MISSING |
| Mode comparison (experiment E) | MISSING | MISSING | MISSING |

- Every cell is missing because there is no retrieval output.
- With these labels, precision at K could only have been a lower bound.
- nDCG would also lack graded labels.
- **Optional OpenSearch comparison: MISSING.**
  OpenSearch was not implemented or deployed.

Relevance labels v1 are kept as an artifact:
**"not human-reviewed; unused, because no retrieval output exists"**.
Files: [labels](../tests/benchmark/relevance-labels-v1.json) and
[sheet](../tests/benchmark/relevance-labels-v1-review.md).
The artifact has 33 questions, 32 labelled and 1 excluded (bq-v1-12).
The labels are binary.
These counts describe the artifact and are not retrieval results.
Source: step-01 and
[step-02t](agent-runs/phase-16/step-02t-test-engineer-report.md).

### Interpretation and negative result

- This evaluation gives no evidence about retrieval quality in any mode.
- The recorded reason G did not run: the app was not deployed (budget), and the Neptune
  graph was very probably missing because experiment B failed.
  "Very probably missing" is an inference that rests partly on a live read that is not
  in raw data.
- No substitute is used.
  The Phase 09 offline benchmark, code tests, local runs and Phase 14 evidence are not
  retrieval metrics here.

## Group 4: answer quality. MISSING DATA

Source: [step-02](agent-runs/phase-16/step-02-experiment-engineer-report.md).

### Measured

Nothing.
G never ran, so there is no captured answer.
The app and observability stacks were never applied.
No store check ran, no LLM judged anything, and no answer was generated.

### Missing data

| Required item | Value |
|---|---|
| Claim support rate | MISSING DATA |
| Coauthor-edge validity | MISSING DATA |
| Graph-path validity | MISSING DATA |
| Supporting-publication validity | MISSING DATA |
| Identifier accuracy | MISSING DATA |
| Numerical accuracy | MISSING DATA |
| Contradiction rate | MISSING DATA |
| Abstention quality | MISSING DATA |
| Human rating: usefulness | MISSING DATA |
| Human rating: clarity | MISSING DATA |

None of these is zero, 0 percent or 100 percent.

- **There is no rating sheet**, by the human's Part 2 change of the plan.
  No sample was drawn and no seed was chosen.
- **The human rating is missing.**
  No rating exists.

### Interpretation and negative result

- No claim of grounded or correct deployed answers should rest on this evaluation.
- Tests with prepared inputs or test doubles show code behavior.
  They are not used here as answer-quality results.
- Measuring this group would need a deployed app with a loaded graph, an approved G run
  with cost sign-off, and a human rating.
  None is planned or approved.

## Group 5: performance and elasticity (experiment B only)

Sources:
[step-01](agent-runs/phase-16/step-01-experiment-engineer-report.md),
[g5-tables.md](../experiments/phase-16/results/g5-tables.md),
[g5-perf.json](../experiments/phase-16/results/g5-perf.json),
[g5_perf.py](../experiments/phase-16/g5_perf.py),
[raw runs](../experiments/b-emr-burst/raw/).

**One pipeline execution.**
No variability, no confidence interval and no baseline comparison exists.
Experiment A (baseline) did not run.
It was collected twice, and both collections are `failed`: A1
(`exp-20261129t161731z`, live watcher, AWS login expired) and B1
(`exp-20261130t041558z`, after the end, pipeline timed out).
They are not repetitions, and A1 is not experiment A.

The run used commit `383004d7aad4b7986af1f94cdd9b61e23453ade0`, us-east-2 and the
snapshot 2026-11-24 (100,000 DBLP records).

### Measured: durations

The execution was **TIMED_OUT**: 10:15:30.161 to 14:15:30.161 CST, 14,400.0 s,
equal to the cap.
Source: g5-tables.md; raw `describe-execution.json`, execution history and
`steps.json`.

| Stage | State s | EMR step s | Result |
|---|---|---|---|
| CreateCluster | 295.030 | - | done |
| HadoopIngest | 824.001 | 626.182 | step COMPLETED |
| EntityResolution | 859.026 | 828.122 | step COMPLETED |
| SparkAnalytics | 4155.804 | **4068.417** | step COMPLETED |
| ChooseNeptuneLoad | 0.000 | - | done |
| NeptuneBulkLoad | no exit; 8266.12 to stop | 8274.731 | step CANCELLED |
| load-dynamo, embedding enqueue | - | - | never ran |

- The Neptune load step started at 11:57:44.766 CST and ended at 14:15:39.497,
  9.336 s after the execution stopped.
- State exit minus step end was 196.844 s, 30.077 s and 86.911 s for the three
  completed steps.
  The cause is not recorded.

### Measured: scale-out 3 to 4

Source: raw `instances.json` and A1 `capacity-samples.jsonl`, through g5-tables.md.

| Record | Value |
|---|---|
| Last sample with 3 active instances | 10:26:45.082 CST |
| Fourth instance **creation time** | **10:26:59.991 CST** |
| First sample with 4 active (bracket 66.483 s) | 10:27:51.565 CST |
| Fourth instance **ready time** | **10:29:35.621 CST** |

- "10:26:59" is the creation time cut to whole seconds.
  It is neither the scaling decision nor the time the node became usable.
- "Active" includes provisioning and bootstrapping, so the 4 at 10:27:51 includes a
  node that was not ready.
- Creation to ready took **155.630 s**.
- The node was ready for **76.746 s** of the Hadoop step.
  Whether it ran any task is not recorded.
- **Not recorded:** the managed-scaling decision, the capacity request, requested or
  running counts per instance group, the new instance's group type, and pending work.
- The scaling policy allows 2 to 3 units with at most 2 core, not counting the primary.
  That the new instance is a task node is an inference from this cap.

### Measured: scale-in 4 to 3

| Record | Value |
|---|---|
| Last sample with 4 active instances | 11:58:02.882 CST |
| Fourth instance **end time**, "Instance group was resized." | **11:58:58.647 CST** |
| First sample with 3 active (bracket 67.755 s) | 11:59:10.637 CST |

- **Not recorded:** the time of the removal decision or request.
- Creation to end was 5518.656 s.
- The end came 161.517 s after the Spark step ended and 74.606 s after the Spark state
  exited.
  Neither interval is a scale-in delay.
- A1 has 125 good samples, 65.422 to 92.799 s apart; its line 126, showing
  0 instances, is a failed read and not a scale-in.
  The samples do not cover the end of the run.
- The other three instances ended 438.482 s after the execution stopped, with reason
  code `INSTANCE_FAILURE`, which is not interpreted.

### Failure causes: observed

Source: B1 step logs, `steps.json` and execution history, through step-01.

- `java.lang.OutOfMemoryError` in the Neptune loader client: 9 lines in stdout and
  4 in stderr (line counts, not distinct events).
- The 4 stderr lines include 2 JVM warnings of an OutOfMemoryError while dispatching
  SIGTERM, which are not additional to the 4; the other 2 are thread exceptions.
- No stdout or stderr line holds a load ID or total record count.
- The command stated a bound of 8100 s, but the step ran 8274.731 s, so the bound did
  not end it.
- The process exit code was 143.
- EMR shows the step CANCELLED, "Cancelled by user"; the history ends with
  `ExecutionTimedOut`.

### Failure causes: inferred or human-reported

- Inferred: the heap error is why the load did not progress.
  The server-side loader status is not shown.
- Inferred: Step Functions cancelled the step after the timeout.
  "Cancelled by user" is EMR's text and names no actor.
- Inferred: the SIGTERM warnings may explain why the 8100 s bound had no effect.
- Inferred: the Neptune graph was very probably not loaded.
  This rests partly on live metrics that are not in raw data.
- Inferred (Phase 15 findings): a longer cap would not have helped.
- Human-reported, not in raw: the cluster was seen WAITING and was terminated by phone
  at about 14:25.
  The raw instance end time is 14:22:48.643 CST, which is compatible but does not prove
  who ended it.

### Measured: errors in the batch run

Source: g5-perf.json.

| Item | Value |
|---|---|
| Pipeline executions timed out | 1 of 1 |
| EMR steps | 3 COMPLETED, 1 CANCELLED |
| MapReduce completion lines; failed lines | 10; 0 |
| Hadoop step killed attempts | 3 map, 5 reduce (81 and 28 launched) |
| Entity resolution step killed map attempts | 2 (26 maps, 8 reduces launched) |
| Failed shuffle counter lines; their sum | 10; 0 |
| OpenAlex records rejected | 19 |
| Spark | SUCCEEDED; 116 invariants, 0 failures |
| Collector error lines, A1 | 129 (126 from `list-instance-groups`) |
| Collector error lines, B1 | 3 |

Neither syslog prints a "failed map/reduce tasks" counter.
Spark task failures were not collected.
DynamoDB throttles and CloudWatch error metrics are missing.

### Cost estimate: not a bill

Source: g5-perf.json `cost`, with basis and limits from step-01.

| Item | USD | Basis |
|---|---|---|
| EMR for B | 2.674 | 13.8911 instance-hours x 0.1925 |
| Neptune capacity sample | 2.1764 | 13.535 NCU-hours x 0.1608 |
| Two interface endpoints | 0.242 | 2 x 0.01 per hour x about 12.1 h; not raw |
| Sum | 5.092 (about 5.09) | estimate for sc2 |

- Instance creation to end is not the billing definition.
  The extra instance is 0.2951 of the EMR figure.
- **The Neptune sample is not the cost of the execution.**
  It was read at 04:16:12.906Z.
  Its code window starts at 10:15:00Z, before sc2 was deployed (foundation applied
  15:39:05Z).
  It therefore covers whatever Neptune datapoints existed up to collection, including
  time before B.
  It is not "start of B to collection", and per-minute values are not in raw data.
- The endpoint price and hours are not from raw data.
  They come from the Phase 15 report and its review.
- **Excluded:** Neptune after the sample or missed by it, Neptune storage and I/O,
  endpoints outside those hours, EBS, S3, KMS, logs, Step Functions, data transfer
  and taxes.
  No Bedrock line is included: the adjudicator was off and the enqueue never ran.
- Prices were read on 2026-11-26 in Phase 12 and not rechecked.
- The B manifest bound was 4.75 USD; the sum covers more than B, so the two are not
  compared.
- That sc2 cost under 10 USD is suggested by the estimate but **not proven**.
- **Human-reported, not verified by any agent:** a management-account bill of
  16.11 USD plus unbilled usage; real spend of about 18 to 19 USD; about 6 USD left of
  25; sc2 budget alerts that did not work.
  The Phase 15 report's subtraction gives about 19 used.
  The final bill is not in the repository.

### Missing data

| Required item | Status | Why |
|---|---|---|
| Throughput | **MISSING** | D (query load) did not run |
| p50, p95, p99 latency | **MISSING** | D did not run |
| Request error rate | **MISSING** | no request load |
| Scaling delay | **MISSING** | trigger, decision and request times not recorded |
| Recovery time | **MISSING** | F did not run; B's failure was not injected |

- The 155.630 s creation-to-ready time is one instance's provisioning time and **not**
  the scaling delay.
- No ECS service was deployed, so there is no service scaling.
- Capacity requested over time is also missing.
- Experiment C (embedding backlog) did not run either.
- B's record counts and stage times are not turned into a throughput figure.
- A manual termination is not a recovery.

### Collector defects and cells not to quote

The frozen collector was not changed.
Source: step-01.

- `aws emr list-instance-groups` is rejected by the CLI, so group counts were never
  recorded.
- `aws emr describe-cluster` was denied for lack of `ListBootstrapActions`.
- CloudWatch: 30 series requested, 29 returned, all 29 empty; one throttle series was
  not returned; 16 returned names were never verified offline.
- **Likely time-zone defect:** the query window keeps a -06:00 offset but is formatted
  with a literal `Z`, so the built window ends before the execution starts.
  The code and strings are observed; the request sent to AWS is not stored.
  **It is not confirmed against AWS.**
- That this is why the series are empty is an inference; other causes are not excluded.
- The first live sample implies 93.0 NCU-minutes where a window from the execution
  start allows at most 32, so at least 61 come from outside it.
  step-01 puts this at about 0.16 USD.
  The formula is 61 / 60 x 0.1608 = about 0.16 USD, from the 61.0 NCU-minutes
  (`collectorWindowDefect`) and the 0.1608 NCU-hour price (`cost`) in g5-perf.json.
- The Neptune cost sum runs to collection time, not to execution end.
- Do not quote from [pipeline-cost.csv](../experiments/derived/pipeline-cost.csv):
  the A1 row's two 0.0 cost cells, the B1 row's 0 peak instances, or the B1 Neptune
  cost as the execution's cost.
  `peakNcu` 1.0 is a sampled value, not a true peak.
- The last good A1 sample (EMR 1.6802, Neptune 0.6298) is partial, and its Neptune
  value has the same window defect.
- Do not quote the two 0-instance rows of
  [pipeline-capacity.csv](../experiments/derived/pipeline-capacity.csv); its requested
  and running columns are empty.
- All good A1 samples read a maximum of 1.0 NCU.
  The 2.5 NCU peak, storage, CPU and DynamoDB counts in the Phase 15 findings come
  from a live read that is not in raw data.

### Interpretation

- B showed one EMR scale-out and one scale-in.
  Nothing shows that the fourth node changed any duration.
- The pipeline did not complete, so no end-to-end duration of a complete run exists.

## Group 6: agentic software factory

Sources: [agent report](agent-runs/phase-16/agent-report.md),
[E3 tables](../experiments/phase-16/results/e3-tables.md),
[E3 script](../experiments/phase-16/e3_tables.py),
[ledgers](../experiments/phase-16/e3/).

**Cutoff: the end of task P2-T4.**
The documentation task, review, repair, re-check and close are not counted.
Phase 16 is therefore incomplete in these counts, and no review of it had run by the
cutoff.
The Phase 16 run log is counted only to its line 91.

**Single coder.**
One agent hand-coded the ledgers, with no second pass and no agreement measure.
It belongs to the system being evaluated and rated its own role.
Guard blocks, interventions, rule breaches and curated problems are **lower bounds**.

### Measured: totals

Source: E3 tables section 6.0.

| Count | 01-14 | 15 | 16 to cutoff | All |
|---|---|---|---|---|
| BLOCKED-ON events | 12 | 1 | 0 | 13 |
| Real cross-owner writes recorded | 1 | 0 | 0 | 1 |
| Ownership ledger rows | 11 | 1 | 0 | 12 |
| Guard, hook, classifier blocks (lower bound) | 53 | 0 | 9 | 62 |
| Reviewer findings, unique | 262 | 14 | 0 | 276 |
| CRITICAL | 12 | 0 | 0 | 12 |
| MAJOR | 52 | 1 | 0 | 53 |
| MINOR | 158 | 13 | 0 | 171 |
| NIT | 40 | 0 | 0 | 40 |
| Repair rounds | 34 | 1 | 0 | 35 |
| Rounds beyond the work-order limit | 15 | 0 | 0 | 15 |
| Manual intervention rows (lower bound) | 73 | 15 | 2 | 90 |
| Tests, hooks and checks rows | 19 | 2 | 1 | 22 |
| Curated problem rows | 112 | 53 | 27 | 192 |

Phase 16 shows 0 findings because no review had run by the cutoff, not because it
passed one.
The later trace check and its findings are not in these counts.

### Measured: first-pass acceptance by agent

**Strict** means no repair task, no own BLOCKED-ON or FAILED report, and no finding of
any severity.
**No-rework** is the first two conditions.
**No-serious** is no CRITICAL or MAJOR finding and no FAILED report.
Phases 01 and 02 are excluded; Phase 16 has no work item.
Source: E3 tables section 6.1, which gives a Wilson interval for each cell.

| Agent | Strict | No-rework | No-serious |
|---|---|---|---|
| build-engineer | 3/4 | 3/4 | 4/4 |
| dataset-engineer | 1/2 | 1/2 | 2/2 |
| deploy-engineer | 0/2 | 0/2 | 2/2 |
| documentation-engineer | 4/13 | 5/13 | 12/13 |
| domain-engineer | 1/3 | 1/3 | 1/3 |
| entity-resolution-engineer | 2/3 | 2/3 | 3/3 |
| experiment-engineer | 0/1 | 1/1 | 1/1 |
| factory-engineer | 0/1 | 0/1 | 0/1 |
| hadoop-engineer | 1/3 | 2/3 | 2/3 |
| infra-engineer | 0/3 | 0/3 | 0/3 |
| rag-engineer | 1/5 | 1/5 | 3/5 |
| service-engineer | 1/4 | 1/4 | 3/4 |
| spark-engineer | 1/4 | 1/4 | 2/4 |
| storage-engineer | 1/4 | 1/4 | 3/4 |
| test-engineer | 0/4 | 2/4 | 4/4 |
| toolchain-engineer | 1/1 | 1/1 | 1/1 |

| All rateable | Count | Nominal Wilson 95% |
|---|---|---|
| strict, Phases 01-14 | 13/50 | [0.16, 0.40] |
| strict, Phase 15 | 4/7 | [0.25, 0.84] |
| strict, all | **17/57** | [0.20, 0.43] |
| no-rework, all | 22/57 | [0.27, 0.52] |
| no-serious, all | 43/57 | [0.63, 0.85] |
| strict, with Phase 01 and 02 items | 17/61 | [0.18, 0.40] |

3 rated items had no code review.
The documentation-engineer row rates the author of this document's role.

### Measured: BLOCKED-ON and ownership

- 13 BLOCKED-ON events: 12 from report status lines and 1 recorded only in the
  Phase 15 run log.
- Hand-coded causes: human input or credential 5, missing artifact of another agent 4,
  another agent's test or build 2, capacity 1, guard rule 1.
- Parsed report statuses: COMPLETE 270, BLOCKED-ON 12, FAILED 1, PARTIAL 2.
- **One real cross-owner write is recorded** (Phase 07): a format run rewrote two files
  of another owner, and the report said it had not.
  A reviewer caught it afterwards; no hook did.
- The Phase 15 ownership row is a process breach note: the orchestrator killed an
  `sbt check` that it had not verified was its own.
- Shell writes do not pass the ownership hook, so no record is not proof of none.

### Measured: guard blocks (lower bound: 62 blocks in 53 rows)

| Category (coder's) | Blocks |
|---|---|
| False positive | 43 |
| Unclassified | 7 |
| Block that enforced a rule | 5 |
| Classifier block | 2 |
| Guard-workaround attempt also blocked | 2 |
| Ownership block | 1 |
| Judged correct by the agent | 1 |
| Deliberate probe | 1 |

- Phase 15 shows no hook block in the searched records.
  Its hand-backs were not saved, and its gate note was not in the keyword search, so
  this is **not** evidence of zero.

### Measured: reviewer findings and repair rounds

- 292 ledger rows give 276 unique findings: 12 CRITICAL, 53 MAJOR, 171 MINOR, 40 NIT.
  15 are marked residual; 16 re-listed rows are not counted.
- The only mismatch with a review's stated total is review 04-R1.
- By primary owner (total, CRITICAL, MAJOR) the three largest are infra-engineer
  50, 1, 13; documentation-engineer 39, 0, 2; and factory-engineer 36, 11, 8.
  The full table is in E3 tables section 6.5.
- **Phase 15 left 13 of its 14 findings unrepaired.**
  The one repaired MAJOR (`deploy.sh` verify) was **not re-reviewed**.
- The five carried Part 1 MINOR findings: owner-tag redaction misses tags inside a JSON
  string; a query 404 counts in neither errors nor not-found; non-200 explain samples
  drop out with no missing-data row; one failed describe ends B's watcher; and a wrong
  profile name in an error message.
- None of the 8 MINOR corrections of the Phase 15 trace check was applied.
- That check could not verify the bill, the budget-alert failure, the WAITING
  observation, live reads or prices.
  It listed the Spark step durations as verified, and one was wrong.
- Repair rounds: 35, of which 15 were beyond the work-order limit.
  Per phase counts are in E3 tables section 6.6.

### Measured: manual interventions (lower bound: 90 rows)

- Types: decision 40, command 29, reference material 10, hand edit 10,
  gold labelling 1.
- Phase 15 (15 rows) includes the move to a second account, lowered cost limits,
  accepted worst-case costs, applies, terminating the WAITING cluster by phone
  (human-reported), gate edits, two teardowns and closing the phase as partial.
- Phase 16 (2 rows): the Part 1 split and the Part 2 changes.
- Commits, gate reviews and routine ratifications get no row.
- The records do not say who started the B pipeline or its later collection.

### Measured: tests and hooks that prevented an unsafe action (22 rows)

| Class | Rows |
|---|---|
| Unsafe action stopped | 7 |
| Defect found before commit | 6 |
| Deliberate probe | 4 |
| Defect stopped before commit | 1 |
| Defect stopped before the next stage | 1 |
| Workaround attempt stopped | 1 |
| Unsafe change stopped by review | 1 |
| Cloud IAM refusal (not a repository control) | 1 |

- The table includes rows from code review and from a cloud control.
- **No Phase 15 or 16 row records a hook or test stopping a real unsafe action.**
- Counter-evidence: the sc2 budget alerts did not work (human-reported), so the budget
  deny is not shown to protect anything; the execution timeout ran no terminate state
  and left the cluster WAITING (human-reported); the B manifest's cost bound was not
  enforced automatically.

### Artifacts that needed substantial human rewrite

The records read contain no entry saying a human substantially rewrote an agent
artifact.
No record field collects this and no diff was measured, so this is **not** evidence
that none occurred.
The Phase 14 and 15 gate notes lack the exact line stating no manual changes; so does
Phase 12, which discloses human edits.
Phase 16 had no gate note at the cutoff.

### Disclosed problems: summary by class

Every disclosed problem that was recorded is kept in two registers:

- [problems.csv](../experiments/phase-16/e3/problems.csv), 192 curated rows, also shown
  with file and line in the E3 tables;
- the [verbatim appendix](../experiments/phase-16/results/e3-risks-verbatim.md), with
  289 RISKS blocks, gate-note sections, run-log deviation sections and carried-forward
  sections.

22 of 308 report files have no RISKS block.
Dispositions are as recorded at the time and were not rechecked against current code.
Completeness cannot be proven.
The summaries below do not replace the rows.

The first table uses the agent report's themes.

| Class | Register rows |
|---|---|
| Crashes and out-of-memory | R010, R020, R040, R041, R052, R058, R113, R140 |
| Hangs, timeouts, unobserved runs | R013, R015, R046, R047, R114, R115, R139 |
| Killed sbt run and its evidence gap | R141, R142 |
| Usage-limit and session cut-offs | R008, R045, R062, R108, R137, R138 |
| Labelling errors | R024 to R026 |
| Reference packages | R001, R009, R014, R019, R027, R031, R035 |
| Earlier rule breaches, disclosure failures | R016, R021, R032, R036, R055 |
| Earlier rule breaches (continued) | R067, R072, R074, R078, R082, R097 |
| Earlier unmet gates, failed cloud runs | R003, R056, R064, R076, R080, R086 |
| Earlier gates and cloud runs (continued) | R088 to R093, R099, R100 |
| Phase 15 missing data, unrun experiments | R116 to R126, R135, R154 |
| Phase 15 defects | R127 to R134, R136, R157, R159 |
| Phase 15 cost, teardown, privacy | R152, R153, R155, R160 |
| Phase 15 process, review gaps, unrepaired | R143 to R151, R156, R158 |
| Phase 15 record errors found in Phase 16 | R161 to R165 |
| Phase 16 deviations and breaches | R166 to R172, R174 to R179, R191, R192 |
| Phase 16 gaps, missing data, graph findings | R173, R180 to R190 |

The agent report's themes do not name every row.
This document groups the remaining rows as follows.

| Class | Register rows |
|---|---|
| Control plane, guard, harness, loop limits | R002, R004, R007, R033, R063, R065, R066 |
| Security, access and privacy | R069, R095, R098, R103, R111 |
| Work orders, process, files, lost edits | R022, R023, R028, R039, R048, R050, R053 |
| Process and decisions (continued) | R054, R071, R077, R102, R107 |
| Report, test and evidence accuracy | R011, R012, R029, R037, R049, R073, R081 |
| Review and evidence gaps | R075, R096, R104, R105, R109 |
| Not run, not exercised, scope, tooling | R005, R006, R034, R038, R061, R068, R084 |
| Data, coverage, features, capacity | R017, R018, R030, R042, R043, R051, R057 |
| Defects and negative results | R044, R059, R060, R070 |
| Build, image and clean-checkout | R079, R083, R085, R087 |
| Cloud outcomes, cost and measurement | R094, R101, R106, R110, R112 |

Major problems, named so that a summary does not hide them:

- A secret guard was weakened by a repair and ratified with that finding (R003,
  recorded closed in Phase 11).
- CRITICAL guard bypasses were accepted open at the Phase 11 gate (R064), and a hook
  that times out lets the call proceed (R065, recorded disposition "mitigated").
- Hook edits took effect before ratification (R066).
- A cross-owner write came with a false report claim (R036), and a test assertion was
  loosened without disclosure (R055).
- An agent tried an unapproved credential and was blocked (R097); a guard workaround
  was disclosed late (R072).
- A false per-researcher number could be marked VERIFIED through several reviews
  (R059, recorded with a later structural fix).
- A low offline semantic-retrieval score is a recorded negative result (R060);
  it is not a group 3 metric.
- A 100k run froze the machine past its limit (R052); a polling loop ran for hours
  (R046); an agent waited on its own loops for hours (R015).
- Gates were unmet: open MAJOR findings at commit (R056, R080), an unapproved
  infrastructure diff (R076) and no healthy service in Phase 14 (R086).
- The integrated run used 25,000 works, below the recommended 100,000, accepted
  without instructor approval (R042).
- Experiment B failed, its cluster stayed WAITING (human-reported), and A, C, D, E, F
  and G did not run (R113 to R123).
- The sc2 budget alerts did not work (R131, human-reported).
- A role that can create public hosted zones was accepted as a risk (R103).
- An owner tag that appears to be personal data stays unredacted in evidence
  (R111, R160).
- Phase 16 found five more Phase 15 record items (R161 to R165), none corrected in
  the Phase 15 files.

### Interpretation

- The agent figures **do not rank agents**.
  Items are few and not independent, and review depth differs.
- Four Phase 15 items passed strict after one narrowed review.
  That does not show the work was correct.
- Phase 15 collector defects were found by running the code and do not count as
  findings.
- More findings can mean more review, not worse work.
- Phase 15 saved no step reports, so its counts rest on thinner evidence.
- Phase 16 was coded while open, so its counts are not comparable.

### Missing data

Hidden or unrecorded blocks, human time, tokens and cost per agent, a rewrite measure,
and all Phase 16 events after the cutoff.

## Group 7: reproducibility

Sources: [agent report](agent-runs/phase-16/agent-report.md) and
[E3 tables](../experiments/phase-16/results/e3-tables.md), sections 7.1 to 7.4.
The cutoff and single-coder limits of group 6 apply.

### Clean-checkout build: demonstrated once, in Phase 13

Parsed from saved outputs; nothing was rebuilt.
Source: E3 tables section 7.1.

| Attempt | Gates pass/fail | Tests passed/failed/skipped/ignored |
|---|---|---|
| Clean copy run 1 | 6 / 1 | 978 / 5 / 156 / 1 |
| Clean copy run 2 | 6 / 1 | 980 / 2 / 157 / 1 |
| Clean copy, passing run | 7 / 0 | 982 / 0 / 157 / 1 |
| `sbt check` in the repository (not a clean copy) | - | 1139 / 0 / 0 / 1 |

- **Two clean-copy runs failed** before the one that passed.
- The "clean checkout" was a file copy.
  It predates the worker IAM repair and skipped 157 tests.
- **No Phase 15 or 16 record shows a new clean-checkout build, so the Phase 15 commit
  has none.**
- Recorded for Phase 15 in the working tree: a final `sbt check` with exit 0,
  1189 passed, 0 failed, 1 ignored (report only, no saved output).
  An earlier run failed on a 30 s test timeout and passed unchanged on retry
  (report only, no saved output).
  Another was killed (exit 143; report only, no saved output).
  The records are the Phase 15
  [agent report](agent-runs/phase-15/agent-report.md) and
  [run log](agent-runs/phase-15/run-log.md).

### Replay of the bounded pipeline: not demonstrated

- Phase 14: **0 of 5** executions succeeded; all FAILED, at four commits.
- Phase 15: experiment B was **TIMED_OUT** (0 of 1).
  It used a new commit, another account and the 100k snapshot, so it is not a replay.
- All frozen executions: **0 succeeded of 6**.
- Phase 13 has dry runs only.

### Deployment from an approved plan: partly demonstrated

- Phase 14: 12 approved checksums were all found in saved plans.
  The 9 successful applies with a release checksum were all in the gate.
  A failed app apply prints no checksum.
  **No healthy service resulted.**
- Phase 15: 4 approval lines hold 3 distinct checksums.

| Stack | Planned add | In gate | Applied add/change/destroy | Release equals plan |
|---|---|---|---|---|
| foundation | 121 | yes | 121 / 0 / 0 | yes |
| data | 109 | yes | 109 / 0 / 0 | yes |
| compute | 43 | yes | 43 / 0 / 0 | yes |
| app | 63 | **no** | no apply record | - |
| observability | no committed plan | - | no apply record | - |

- **App and observability were never applied.**
- The match is read from saved text; no plan file was re-hashed and no live state read.
- Foundation was applied with administrator credentials, which the output says the
  budget deny does not cover.
- The gate showed cost 10 and remaining 18.00 at apply time, and 6.00 and 6.00 when
  read for E3.
- No Phase 14 gate item was met on sc2, and no release record was found.
- The teardowns used `cleanup.sh`, not a saved approved plan.

### Regenerating tables and plots

**Phase 15 analysis, run once in task P2-T4.**
This is the recorded command, where `<scratch-dir>` was a new folder:

```bash
timeout 600 python3 -I -B experiments/analysis/analyze.py --out <scratch-dir>
```

- Exit 0: 2 runs analyzed, 169 missing-data entries (report only, no saved output;
  agent report).
- `diff -r` against [experiments/derived](../experiments/derived/) exited 0:
  22 files (20 CSV tables and 2 SVG plots) were identical (report only, no saved
  output).
  A later Phase 17 replay of the same analysis has saved output
  ([record 13](agent-runs/phase-17/replay/d1/13-experiments-analyze.txt),
  [record 14](agent-runs/phase-17/replay/d1/14-experiments-derived-diff.txt)).
- The two plots show sampled Neptune capacity for B's two collections.
  They were not viewed.
- **There is no EMR capacity plot, backlog plot or task-count plot.**
- 10 CSV files hold only a header line, which means no data.
- Identical output shows determinism, **not that the values are right**.
  The known bad cells are reproduced too.
- The documentation task did not replay this, because its work order barred Python.

**E3 tables.**

- The unchanged Part 1 script, on the longer freeze list, reproduced the Part 1 counts,
  ledger CSV and verbatim appendix (report only, no saved output; agent report).
- Three outputs differed: the Phase 15 run appeared under the Phase 14 heading, and
  "0 of 5" became "0 of 6" (report only, no saved output; P2-T4 sent those outputs to
  a scratch folder).
  The combined "0 SUCCEEDED of 6" is also in section 7.2 of the saved E3 tables, which
  come from the extended script.
- The extended script was run twice at the end with identical output (report only, no
  saved output).
- This rebuilds tables from the ledgers; it does not rederive the hand coding.
- An edit to one of its six pinned Phase 16 files stops the script until the pin and
  counts are revisited.

**Other groups.**
Group 1 and 2 scripts gave byte-identical output on a Part 1 rerun, except that
`graph-recorded-runs.json` ran once (step-01a; report only, no saved output).
The group 5 script gave identical output on two runs (step-01; report only, no saved
output).

### Interpretation

- Saved tables and plots can be regenerated from the same raw files on this machine.
- The evaluation does not show that the pipeline or deployment can be reproduced end
  to end.

### Missing data

A true clean checkout, any clean-checkout build of the Phase 15 commit, a successful
or repeated pipeline run, app and observability applies, and re-hashed plan files.

## Events after the E3 cutoff (not in the counts)

These happened after task P2-T4.
They are in no E3 count, table or problem register.
Sources are these records, named as records:

- `step-03-documentation-engineer-report.md` (P2-T5);
- `review-report.md` (P2-T6);
- `repair-01-documentation-engineer.md` (P2-T7, this repair).

All three belong in `docs/agent-runs/phase-16/`.
The list covers only what those three records disclose.
It does not cover the re-check or the close.

### P2-T5, documentation (deviations a to d)

- a. guard-dangerous blocked one read-only check command ("a command the guard cannot
  fully parse"), which used ANSI-C quoting and process substitution.
  Nothing in it ran, and smaller commands without those constructs followed.
- b. `python3 --version` and `python3 -V` each ran once, although the work order said
  no Python.
  Output was discarded, and no script or code ran.
- c. One command began with a pointless no-op.
- d. One frozen Hadoop summary in the main checkout was read (read only).

Its report also discloses limits.
It did not open the B raw files, the verbatim appendix or the Phase 15 records
directly.
Its number checks were targeted, and many values were copied without a separate grep.

### P2-T6, first trace check: findings

The check returned REQUEST_CHANGES with 0 CRITICAL and 0 MAJOR.

- MINOR F1: some figures traced only to hand-written records without saying so.
- MINOR F2: the 100k facts and the 0.16 USD figure lacked their basis.
- MINOR F3: the provenance of several totals was incomplete or wrong.
- MINOR F4: some human-reported facts were not marked.
- MINOR F5: a review correction stood in a "Raw or recomputed" column.
- NIT N1 to N3: the stderr line wording, a missing source for the confusion matrix,
  and a missing disposition for R065.

### P2-T6, the reviewer's deviations

- guard-dangerous blocked 2 chained commands on its 6-second scan deadline; nothing in
  either ran.
  The first was a sed and grep over `experiments/lib` and `infra`.
  The reviewer then read the two code files and ran a narrower grep; the `infra`
  maximum-NCU grep was dropped.
  The second was Python, ls and grep over the Phase 15 folder, including the gate file.
  The parts then ran as separate commands, and the gate file was read with the read
  tool.
  The reviewer calls these simpler commands, not obfuscated ones.
- It used shell `cat` and `sed` for some reads where the read tool would have served.

### P2-T6, the reviewer's coverage limits

- Trace coverage was not exhaustive.
  Many group 2 and 6 values were matched to result files or by eye, not one by one.
- Per-path rows and intervals in er-tables.md were not recomputed from decisions.
- Raw data was not re-derived for the gold CSV, the graph export, the 250-edge trace,
  most B raw files, the Phase 13 and 14 outputs or the analysis rerun.
- It did not read the content of the verbatim appendix, the E3 citations file, the
  resolved ledger, `p2t4-own-events.md`, steps 00f, 00g, 02, 02t and 03a, or most of
  STATUS.md and its diff.
  It read the freeze extension script but did not run it.
- The hand coding of Phases 01 to 14 was not audited, and Markdown links were not
  retested.
- The 5 carried Part 1 MINOR findings, the inputs of 17/61 and the "22 of 308" figure
  were checked at most against E3 outputs.
- It ran no test, no sbt and neither the E3, group 5 nor analysis script.
- The per-kind confusion cells were not compared key by key with er-metrics.json.
- The check of the time-zone defect against code did not confirm it against AWS.
- STATUS.md changed during the review (146 added lines at the start, 151 later, 0
  removed), presumably from the parallel status update.
  The reviewer asks for a recheck before commit.

### P2-T7, this repair: deviations and limits

- guard-dangerous blocked one chained check command (line length, em-dash and file
  hash) as one it could not fully parse; it used ANSI-C quoting.
  Nothing in it ran, and the checks then ran as smaller commands without it.
- Three calls to `jq`, which is not installed, failed with exit 127 and read nothing.
- Shell `cat`, `sed`, `grep` and `awk` were used for some reads where the read tool
  would have served.
- Some of those searches covered the whole Phase 15 record folder, and the human-owned
  gate file was read (read only).
- One frozen 100k Spark manifest in the main checkout was read and its folder was
  listed (read only).
- F4 was also applied to one line that the review did not list: the phone termination
  of the cluster among the Phase 15 interventions.
- F1 was also applied to one line that the review did not list: the two identical
  runs of the extended E3 script.
- No sbt, Python, test or AWS call ran, and sums were checked by hand.
- This repair checked the sources of F1 to F5 and N1 to N3 only.

## Sources that disagree

The earlier records were not edited.
Source: [step-01](agent-runs/phase-16/step-01-experiment-engineer-report.md).
Phase 15 files are in [agent-runs/phase-15](agent-runs/phase-15/).

| Subject | Earlier record | Raw or recomputed | Used here |
|---|---|---|---|
| Spark EMR step | report: 4108 s | 4068.417 s | 4068.417 s |
| Neptune load start | gate note: 12:57 | 11:57:44.766 CST | raw |
| Empty CloudWatch series | all 30 | 29 empty, 1 not returned | raw |
| Unverified metric names | 17 | 16 | 16 |
| Endpoint hours; sum | 12.5 h; ~5.10 | review correction, not raw: 12.1 h; ~5.09 | 5.09 |
| Scale-in reference | Spark end 11:57:44.041 | step end 11:56:17.130 | both labeled |
| Neptune 2.18 USD | start of B to collection | includes earlier time | corrected |

- The 12.1 h is correction 8 of the
  [Phase 15 review](agent-runs/phase-15/review-report.md), not raw and not recomputed.
  g5_perf.py holds 0.01, 12.1 and 12.5 as hand-written inputs, so the 0.242 and 5.092
  in g5-perf.json depend on them.
- The 12:57 line is in a human-owned file that only the human edits.
- The empty-series cause was recorded as not established.
  Phase 16 gives a likely cause that is not confirmed.
- On spend, one record says about 18 to 19 USD used, and the report's subtraction gives
  about 19 USD.
  Both are human-reported estimates.
- On the orphan-institution owner, step-01a and STATUS.md differ (group 2).

## Overall threats to validity

- **Small and single.** Group 2 uses one local run and group 5 one failed run.
  No variability can be estimated from repeats.
- **Sampling.** Gold pairs are a stratified selection, not a random sample.
  Intervals assume independence that the data likely lacks.
- **Labels.** There is one labeller, 13 known label errors and no valid negative.
- **Scale.** The graph results come from a capped 25k sample and do not generalize to
  full DBLP or the 100k runs.
- **Two scales.** The local graph checks (25k) and the cloud run (100k) are different
  runs; one does not verify the other.
- **Shared inputs.** The census takes expected values from the run's own tables.
  A consistent canonicalization error would pass; only the audit of 250 rows reaches
  source files.
- **Authorship.** Agents evaluated agent work, wrote most records and coded their own
  roles.
  This document's author role is also rated in group 6.
  The orchestrator sometimes edited or extracted reports.
- **Records.** Only recorded events can be counted, and reading was targeted.
- **Process in Phase 16.** The orchestrator ran below its required tier, and several
  agent deviations are recorded in R166 to R179, R191 and R192.
  The [run log](agent-runs/phase-16/run-log.md) holds the orchestrator's record.
- **Cost.** Estimates use unchecked prices and exclude many items.
- **Review.** One trace check ran, with targeted coverage, and its findings were
  repaired here.
  This document states no re-check outcome (see `review-report-02.md`).
  The E3 counts include no Phase 16 review.
- **Freeze.** The limits listed at the top apply.

## Consolidated missing-data list

| Group | Missing |
|---|---|
| 1 | valid NON_MATCH labels, including any work NON_MATCH |
| 1 | second labeller and agreement figure |
| 1 | LLM-adjudicated pairs |
| 1 | gold labels for v1b, 25k and 100k runs |
| 2 | recomputed figures for `run-4903a4f9eabba786` |
| 2 | local 100k graph analytics |
| 2 | truth labels for the 1,203 same-name pairs |
| 2 | cause of the 849 orphan institutions |
| 2 | recomputed communities, bridge, paths and the other listed measures |
| 2 | repeated Spark runs; cloud-store integrity |
| 3 | Recall at K, Precision at K, MRR and nDCG |
| 3 | graph-only, vector-only and fused results; mode comparison |
| 3 | optional OpenSearch comparison |
| 3 | human review of relevance labels v1 |
| 4 | claim support rate |
| 4 | coauthor-edge, graph-path and supporting-publication validity |
| 4 | identifier and numerical accuracy |
| 4 | contradiction rate; abstention quality |
| 4 | rating sheet and human rating of usefulness and clarity |
| 5 | throughput; p50, p95 and p99; request error rate |
| 5 | scaling delay; recovery time; capacity requested over time |
| 5 | scaling decision and request times; requested and running counts |
| 5 | CloudWatch metrics; DynamoDB throttles; Spark task failures |
| 5 | experiments A, C, D, E, F and G |
| 5 | load-dynamo and embedding enqueue; final loader status |
| 5 | final bill; repeated or complete pipeline run |
| 6 | hidden blocks, human time, tokens and cost per agent |
| 6 | rewrite measure; second coder; events after the cutoff |
| 7 | true clean checkout, and any for the Phase 15 commit |
| 7 | successful pipeline replay |
| 7 | app and observability applies; re-hash of plan files |
