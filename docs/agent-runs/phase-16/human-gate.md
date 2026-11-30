# Phase 16 human gate

## Decision

Phase 16 is accepted as an **offline evaluation with stated missing data**. The raw inputs were frozen before any computation. All 1,463 entries verify at the end, and the original 1,314 lines are unchanged. Every number in docs/evaluation.md was traced by a fresh code-reviewer to a frozen raw file or a committed computation. The process was one review (5 minor, 3 nit), one repair round and an approving re-check. The re-check's 4 new nits are left open and listed below.

## What was measured, and what is missing

- **Group 1 (entity resolution):** researcher precision 0.938 (95% interval 0.889–0.966), recall 0.987, F1 0.962; work precision 1.000, recall 0.947, F1 0.973. All 134 comparisons agree with Phase 05. Researcher precision is understated because of the 13 known NON_MATCH labelling errors (Phase 05 human decision 04). Rejections are effectively unmeasured, and the work pairs contain no non-match examples.
- **Group 2 (graph correctness, 25k run):** every edge resolves, the checked keys have no duplicates, and every coauthor edge has support. 849 orphan nodes, all institutions, with the cause unknown. Provenance audit: 199 of 200 edges pass (one publication-year mismatch), plus 50 of 50 multi-publication edges. Two findings are carried to their owners: the orphan institutions, and 1,203 cases of same-name researcher nodes on one work.
- **Groups 3 and 4 (retrieval, answer quality):** **missing data.** Experiment G never ran in Phase 15, so there are no deployed retrieval outputs or answers to score. Relevance labels v1 exist (32 of 33 questions) but are not human-reviewed and are unused. No human rating sheet was prepared, so the usefulness and clarity ratings are missing too.
- **Group 5 (performance and elasticity):** from experiment B only, one timed-out run. The EMR scale-out (3 → 4 instances, ready at 10:29:35 CST) and scale-in (11:58:58) are shown. Throughput and latency percentiles are missing because experiment D did not run. The cost estimate of about $5.09 is not a bill.
- **Group 6 (agentic factory, Phases 01–16):** 276 unique review findings, 13 BLOCKED-ON events, at least 62 guard, hook or classifier blocks, and 192 recorded problems. One agent coded these by hand from the records, with no second pass.
- **Group 7 (reproducibility):** the only recorded clean-checkout pass is from Phase 13, with 157 tests skipped. Pipeline replay was not demonstrated. Rerunning the Phase 15 analysis reproduced all 22 derived files, including the known bad cells.

## Discrepancies found in the Phase 15 record (kept, not rewritten)

- The Spark step is 4108 s in agent-report.md but 4068.417 s in the raw data.
- The Neptune load started at 11:57:44 CST according to the raw data. The Phase 15 gate notes say 12:57. That file is a frozen input, so it is left unchanged; this line is the correction.
- The $2.18 Neptune cost probably doesn't cover the period stated, possibly because of a time-zone bug in the collector. This is unconfirmed against AWS.

## Deviations and open items

- The orchestrator ran on Sonnet, below the required tier. test-engineer was first started on Sonnet; it was stopped with no changes and restarted on Opus.
- Not every agent report was pasted in full into the orchestrator's messages. They are in this folder, except the short STATUS.md update reports. The two review reports were retyped from the reviewers' messages.
- Open nits (review-report-02.md): STATUS.md overstates what the first review checked; STATUS.md names the wrong model for some edits; docs/evaluation.md doesn't mark the analysis rerun as "report only, no saved output"; one folder listing the repair agent disclosed is missing from docs/evaluation.md.
- Part 1 was prepared in a separate worktree (phase-16-prep) while Phase 15 ran, and fast-forwarded onto main for this phase's single push.
- Some frozen inputs exist only on this machine (target/ and datasets/samples/local/). They are kept until submission.
