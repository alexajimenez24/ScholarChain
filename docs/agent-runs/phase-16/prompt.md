```text
Use the experiment-engineer agent to run the approved evaluation suite and the documentation-engineer to prepare the results after raw outputs are frozen.

Required evaluation groups:

1. Entity resolution
- Precision, recall, F1, confusion matrix, coverage, unresolved rate, and metrics by matching path.

2. Graph correctness
- Referential integrity, duplicate rate, orphan rate, coauthor-edge support rate, known small-graph degree, component, path, community, bridge, and k-core tests, and sampled provenance audit.

3. Retrieval
- Recall at K.
- Precision at K when labels support it.
- Mean reciprocal rank.
- nDCG when graded relevance labels exist.
- Results for graph-only, vector-only, and fused retrieval.
- Optional OpenSearch comparison.

4. Answer quality
- Claim support rate.
- Coauthor-edge, graph-path, and supporting-publication validity.
- Identifier and numerical accuracy.
- Contradiction rate.
- Abstention quality.
- Human rating rubric for usefulness and clarity.

5. Performance and elasticity
- Throughput, p50, p95, p99, errors, scaling delay, recovery time, and estimated cost.

6. Agentic software factory
- First-pass acceptance rate by agent.
- Number of BLOCKED-ON events.
- Number of ownership violations caught.
- Number and severity of reviewer findings.
- Repair iterations per phase.
- Manual interventions.
- Tests or hooks that prevented an unsafe action.
- Agent-generated artifacts that required substantial human rewrite.

7. Reproducibility
- Clean-checkout build success.
- Replay of bounded pipeline.
- Deployment from approved plan.
- Ability to regenerate reported tables and plots.

Freeze raw outputs before writing conclusions.
Report confidence intervals or variability where repeated runs are feasible.
State threats to validity and missing data.
```

Addendum from the human architect for this repository:

- Offline only. The cloud environment was removed after Phase 15 (cleanup output in
  docs/agent-runs/phase-15/). Every number comes from data already in the repository:
  the Phase 05 gold set and evaluation, the Phase 06 to 08 local runs and tests, the
  Phase 09 benchmark set, the Phase 13 clean-checkout and plan evidence, the Phase 14
  deployment report, and the Phase 15 raw experiment data including experiment G. If a
  measurement needs data that does not exist, report it as missing; never generate it.
- Order:
  1. experiment-engineer, freeze: write the SHA-256 of every raw input file used in this
     phase to docs/agent-runs/phase-16/frozen-raw.sha256 before computing anything, and
     check it again at the end.
  2. test-engineer, relevance labels: derive relevance labels v1 for the retrieval
     evaluation from the human-reviewed benchmark set v1 (expected researcher, topic,
     community or work IDs per question) with committed code that does not read any
     retrieval output; questions without derivable labels are listed and excluded, not
     guessed. Stop and report READY-FOR-HUMAN-REVIEW; the human reviews the labels before
     step 3.
  3. experiment-engineer, task E1: groups 1 to 3 and 5 (entity resolution including
     metrics by matching path and the known NON_MATCH labeling errors recorded in
     Phase 05 human decision 04, graph correctness with a sampled provenance audit of
     at least 20 edges, retrieval Recall@K, MRR, and precision and nDCG only where the
     labels support them, per mode, performance and elasticity from Phase 15).
     Confidence intervals where repetition or sampling allows. Report as
     step-01-experiment-engineer-report.md.
  4. experiment-engineer, task E2: group 4 (claim support, edge, path and publication
     validity, identifier and number accuracy, contradictions, abstention quality) on the
     experiment G answers, checked against the deterministic stores, not by an LLM.
     Prepare the human rating sheet for usefulness and clarity: 15 answers sampled with a
     recorded seed, a 1 to 5 rubric, no scores filled in, saved outside datasets/gold/ for
     the human to copy. Stop and report READY-FOR-HUMAN-RATING. The human rates and saves
     the sheet as datasets/gold/answer-ratings-v1.csv; then E2 adds the ratings summary.
     Report as step-02-experiment-engineer-report.md.
  5. experiment-engineer, task E3: groups 6 and 7, counted from docs/agent-runs/ and the
     gate notes: first-pass acceptance by agent, BLOCKED-ON events, ownership and guard
     blocks, reviewer findings by severity, repair rounds per phase, manual interventions,
     hooks or tests that stopped an unsafe action, artifacts that needed human rewrite,
     and the reproducibility items. Include every disclosed problem as recorded (crashes,
     hangs, the out-of-memory recoveries, the labeling errors, the reference packages,
     the carried-forward items); none is left out. Rerun the Phase 15 plot script once to
     show the tables and plots regenerate. Report as agent-report.md.
  6. documentation-engineer, after the raw outputs are frozen and the steps above are
     done: docs/evaluation.md with one section per group, measured facts separated from
     interpretation, threats to validity, missing data and negative results kept. Report
     as step-03-documentation-engineer-report.md.
- Then one fresh code-reviewer read-only check that every number in docs/evaluation.md
  traces to a frozen raw file or a committed computation (review-report.md), one repair
  round by the owners (repair-01*.md) and one fresh re-check (review-report-02.md).
  Findings still open after that are carried forward to the human.
- datasets/gold/ is human-only: no agent writes, edits or pre-fills a label or rating.
- Machine limits (8 GB laptop, 5 GB for WSL): one sbt or Python process at a time, no
  background shells, no polling or wait loops; every command runs in the foreground with
  a bounded timeout. If the harness moves a command to the background, do not start
  anything else and do not poll; wait for it.
- No agent commits, runs cleanup.sh or touches cloud resources in this phase.

## Today's split (human, 2026-11-29): Part 1 runs unattended in a separate worktree

The human is at work from 11:30 to 20:00. Phase 15 is still running in the main checkout `~/scholarchain`, where experiment B is in AWS and its monitor runs in a terminal. **Part 1 of this phase runs now, offline, in the worktree `~/scholarchain-p16` (branch `phase-16-prep`).** Part 2 runs on Monday, after Phase 15 is pushed and its raw data, including experiment G, exists.

**Rules for Part 1:**
- Work only inside `~/scholarchain-p16`. **Never write anything in `~/scholarchain`**: its tree must stay clean for Phase 15. You may *read* raw inputs that exist only in the main checkout (local run outputs, datasets that git ignores) at their `~/scholarchain/...` paths. Record each one, with its absolute path, in the freeze file.
- No AWS calls (`AWS_PROFILE` is set to a profile that doesn't exist), no cloud resources, no commits, no `cleanup.sh`.
- The machine limits above apply, plus one more: the Phase 15 B monitor is running, so run **one** sbt or Python process at a time.
- The human is away. Don't stop to ask. Take the most reasonable reading, record each choice in the step report, and stop only at the end of Part 1 or for BLOCKED-ON.

**Part 1 steps:**
1. **Freeze, partial.** experiment-engineer writes `docs/agent-runs/phase-16/frozen-raw.sha256` for every raw input that exists today: the Phase 05 gold set and evaluation, the Phase 06 to 08 local run outputs, the Phase 09 benchmark v1, the Phase 13 clean-checkout and plan evidence, the Phase 14 evidence. Phase 15 inputs are added on Monday. The final check covers the whole file.
2. **Relevance labels v1** (test-engineer), as in order item 2. Committed code that never reads any retrieval output. Questions without derivable labels are listed and excluded. Stop this item at READY-FOR-HUMAN-REVIEW; the human reviews on Monday. Don't use the labels before that.
3. **E1, groups 1 and 2 only** (experiment-engineer): entity resolution, including metrics by matching path and the known NON_MATCH labelling errors from Phase 05 human decision 04; graph correctness, including the sampled provenance audit of at least 20 edges. Use confidence intervals where sampling allows. Report as `step-01a-experiment-engineer-report.md`. Groups 3 and 5 wait for Monday.
4. **E3, through Phase 14** (experiment-engineer): groups 6 and 7 counted from `docs/agent-runs/phase-01` to `phase-14` and the gate notes, with every disclosed problem kept. Leave a clearly marked placeholder section for the Phase 15 counts and for the plot-regeneration rerun, both done on Monday. Report as `step-03a-experiment-engineer-report.md`.
5. **Stop.** Report what's done, what Monday's Part 2 still needs, and the files changed in the worktree. No review yet: the single review, repair and re-check cycle runs once, on Monday, over the whole phase.

**Part 2, Monday** (human present, after the Phase 15 push): rebase `phase-16-prep` onto `main`. Then:
- add the Phase 15 inputs to the freeze;
- the human reviews the labels;
- E1 groups 3 and 5;
- E2, including READY-FOR-HUMAN-RATING;
- complete E3;
- docs/evaluation.md;
- the review, one repair round and the re-check.
Then the human commits and pushes Phase 16 from `main`.
