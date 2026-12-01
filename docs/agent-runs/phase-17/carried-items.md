# Phase 17 carried items

Assembled by the orchestrator from the earlier human gate notes and STATUS.md, before
documentation task D1.
DOC = fix in this phase. LIMIT = state as an open limitation (final report and, where a
user would hit it, README known limitations); no code repair in this phase.

| ID | Item | Source | Owner | Class |
|---|---|---|---|---|
| P17-01 | Module notes' known issues omit Phase 05 MINOR-1 (name-variant rejection, for er-v2) | phase-05/human-gate.md (review 2 MINOR-B) | documentation-engineer, D2 | DOC |
| P17-02 | Docs omit that the entity-resolution scratch folder is deleted only if that run created it | phase-05/human-gate.md (review 2 NIT-C) | documentation-engineer, D2 | DOC |
| P17-03 | Two citation and wording fixes in docs/spark-jobs.md (check NIT-B and NIT-C of phase-06/review-report-02.md against the current file) | phase-06/human-gate.md | documentation-engineer, D2 | DOC |
| P17-04 | Stale correction in docs/service-limits.md and STATUS wording (check against the current files; Phase 11 may have closed them) | phase-07/human-gate.md (review 2 NITs) | documentation-engineer, D2 | DOC |
| P17-05 | Notes pending for Phase 17, listed under RISKS of the Phase 08b step 6 report | STATUS.md; phase-08b/step-06-documentation-engineer-report.md | documentation-engineer, D2 | DOC |
| P17-06 | The README overstates what limits EMR cluster size and which EMR actions are explicitly denied (review 4 minor). Find which README is meant; if it is infra/README.md, the owner is infra-engineer | phase-12/human-gate.md | owner of the named file | DOC |
| P17-07 | Every CARRY item of Phase 11 (K01, K04 to K15, B-17, B-20, B-21, R-4 mapping, S-4, R5-1 to R5-4, T-4, guard residuals, S-5), minus any closed later, and the review minors | phase-11/human-gate.md, phase-11/carried-items.md, STATUS.md "Open CARRY list" | documentation-engineer, D3 | LIMIT |
| P17-08 | Remaining review minors of Phases 12 and 13; second-signal race; cluster-name lookup minor | phase-12 and phase-13 human-gate.md | documentation-engineer, D3 | LIMIT |
| P17-09 | Phase 14 accepted risks: broad Route 53 and health-check permissions, untagged reads, unrepaired review minors, owner tag in evidence | phase-14/human-gate.md | documentation-engineer, D2 (threat model), D3 | LIMIT |
| P17-10 | Phase 15 limitations 1 to 8 | phase-15/human-gate.md | documentation-engineer, D2, D3 | LIMIT |
| P17-11 | Phase 16 missing data, record discrepancies, four open review nits, two E1 graph findings (849 orphan institutions, 1,203 same-name researcher cases) | phase-16/human-gate.md, phase-16/review-report-02.md | documentation-engineer, D3 (the docs/evaluation.md nits may be fixed in D2) | LIMIT |
| P17-12 | code-reviewer back on the high tier | phase-11/human-gate.md | factory-engineer | CLOSED: step 0, ratified, c049830 |
