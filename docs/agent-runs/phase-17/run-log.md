# Phase 17 run log

| Step | Agent | Harness | Model and effort | Start | End | Report | STATUS |
|---|---|---|---|---|---|---|---|
| 0 | factory-engineer | claude-code | opus, high (default tier) | 2026-11-30 09:20 CST | 2026-11-30 09:22 CST | step-00-factory-engineer-report.md, output-step-00.diff | COMPLETE; ratified (human-gate.md) |
| T1 | documentation-engineer | claude-code | haiku (low step-down: task list) | 2026-11-30 09:25 CST | 09:26 CST | hand-back only (STATUS.md edit) | COMPLETE |
| 0b | service-engineer | claude-code | sonnet, medium (default tier) | 2026-11-30 09:26 CST | 09:34 CST | step-0b-service-engineer-report.md, replay/step-0b/ | COMPLETE: no local query mode; fixture tests replayed, no response bodies |
| T2 notes | documentation-engineer | claude-code | haiku (low step-down: notes) | after 0b | | hand-back only (STATUS.md edit) | COMPLETE |
| 0c (T3) | incident-responder | claude-code | opus, high (default tier) | 2026-11-30 09:35 CST | 09:40 CST | step-0c-incident-responder-report.md, docs/incidents/INC-001.md | COMPLETE; INC-002 not written |
| D1 (T4) | documentation-engineer | claude-code | opus (raised: README and grading-critical) | 2026-11-30 09:43 CST | about 10:31 CST | none (draft stub only) | FAILED: API weekly usage limit (HTTP 429); unreviewed by the harness safety check; left README.md and docs/deliverables.md drafts and replays 00 to 04 in the scratchpad |
| D1 rerun | documentation-engineer (fresh agent) | claude-code | opus (raised; human: Opus for D1 and D3 only) | 2026-11-30 10:46 CST | 11:06 CST | step-01-documentation-engineer-report.md, replay/d1/ | COMPLETE; sbt dockerLocal exit 1 on replay; one hook test fails in the /tmp copy and passes in the checkout |
| D2 (T5) | documentation-engineer | claude-code | sonnet (default tier) | 2026-11-30 11:08 CST | 11:16 CST | step-02-documentation-engineer-report.md, replay/d2/ | COMPLETE; P17-06 left for infra-engineer; evaluation plots largely missing |
| D3 (T6) | documentation-engineer | claude-code | opus (raised; human: Opus for D1 and D3 only) | 2026-11-30 11:17 CST | 11:23 CST | step-03-documentation-engineer-report.md, reports/final-report.md | COMPLETE: all 25 sections |
| T8 | test-engineer | claude-code | opus, high (high-tier floor; the orchestrator reads the human's "Opus only for D1 and D3" as covering the documentation tasks) | 2026-11-30 11:25 CST | 12:13 CST | test-report.md, replay/t8/ | COMPLETE: sbt clean check exit 0; 1189 tests, 1032 passed, 0 failed, 157 skipped, 1 ignored; guard probe 95 of 95 |
| T8 notes | documentation-engineer | claude-code | haiku (low step-down: notes) | after T8 | | hand-back only | COMPLETE; its end overlapped the start of T9 (orchestrator departure from one-at-a-time; no sbt or Python in either at the time) |
| T9 | infra-engineer | claude-code | opus, high (default tier) | 2026-11-30 12:20 CST | 12:25 CST | step-04-infra-engineer-report.md, scripts/release/release-manifest.json | COMPLETE; --check OK, 73 artifacts (orchestrator reran it) |
| T9 notes | documentation-engineer | claude-code | haiku (low step-down: notes and index) | 12:26 CST | 12:27 CST | hand-back only | COMPLETE; infra-engineer then continued to regenerate the manifest (--check OK) |
| T10 review, attempt 1 | code-reviewer (fresh) | claude-code | opus, high (ratified tier) | 2026-11-30 12:29 CST | about 12:30 CST | none | FAILED: API weekly usage limit (HTTP 429, req_011ChZawizeFA7aDgUFWAJGo); no findings |
| T10 review, attempt 2 | code-reviewer (fresh) | claude-code | opus, high (ratified tier) | 2026-11-30 12:32 CST | 12:40 CST | review-report.md (retyped by the orchestrator from the hand-back) | APPROVE WITH NOTES: 0 critical, 0 major, 7 minor, 1 nit |
| Repair 1a | documentation-engineer | claude-code | sonnet (default tier) | 2026-11-30 12:42 CST | 12:43 CST | repair-01-documentation-engineer.md | COMPLETE: findings 2 to 7; the orchestrator added replay/d1/20b and updated that folder's README |
| Repair 1b | infra-engineer (same author, continued) | claude-code | opus, high | 2026-11-30 12:45 CST | about 12:46 CST | repair-01-infra-engineer.md | COMPLETE: findings 8 and 9; 145 hashed files |
| Repair notes | documentation-engineer | claude-code | haiku (low step-down: one line and notes) | about 12:47 CST | 12:47 CST | hand-back only | COMPLETE; then infra-engineer regenerated the manifest (orchestrator --check OK 12:47) |
| T10 re-check | code-reviewer (fresh) | claude-code | opus, high (ratified tier) | 2026-11-30 12:48 CST | about 12:54 CST | review-report-02.md (retyped by the orchestrator from the hand-back) | APPROVE WITH NOTES: 0 critical, 0 major, 2 minor, 1 nit; findings 2 to 9 MET, 1 carried |
| Final notes | documentation-engineer | claude-code | haiku (low step-down: notes) | after the re-check | about 12:55 CST | hand-back only | COMPLETE; the orchestrator's final checks at 12:55 passed (manifest, freeze, no file over 5 MB, no state, key or account ID hit in new and changed files) |

All agent tasks are done. Phase report: agent-report.md. Next: the human gate.

## Human addition during the run: task D3 (2026-11-30)

reports/final-report.md must follow the assignment's "Final report structure"
(docs/spec/assignment.md, from line 2860) exactly: all 25 numbered sections in that order,
in coherent paragraphs, each section either covering its topic or stating plainly what
was not done and why. It must explain why each major technology was chosen (not a
catalog of product descriptions), include cost by major experiment and the largest cost
drivers (authoritative total $22.25 across both accounts), and keep the four-way
artifact provenance distinction. Individual project, so no contribution table.

## Human decision after the D1 cut-off (2026-11-30 about 10:40 CST)

The human added usage credits. Rerun D1 in a fresh agent that reuses what exists.
To save usage: Opus only for D1 and D3; D2 and the other documents on Sonnet. Reports
stay short. The 16:00 time box stands; if time runs short, follow the priority order in
prompt.md.

## Human decision after the review cut-off (2026-11-30 about 12:31 CST)

Rerun the final review once with a narrowed scope to save credits: (1) the Phase 17 diff
(README, docs, reports/final-report.md, release manifest and script, incident reports);
(2) a sampled trace of at least 15 key numbers in the final report and README to saved
evidence; (3) release manifest completeness; (4) nothing unsafe tracked; (5) the guard
test that differs between copies. Code that earlier phases approved is not re-reviewed.
Opus as ratified. If it hits the usage limit again, run the same scope on Sonnet and
record that here as a deviation from the ratified tier. Then one repair round and one
fresh re-check with the same scope. Deadline for all of it: 15:30 CST.
This narrows prompt.md's "whole repository" final review.

## Orchestrator model (deviation)

The Phase 17 orchestrator session resumed after step 0 ran on claude-sonnet-5-5, below
the high tier the matrix sets for the orchestrator. It was noticed and recorded at
2026-11-30 12:41 CST, during the repair round, not at the resume.

Review finding 1 (guard test not hermetic, MINOR, factory-engineer) is not repaired in
this phase: a repair is a constitutional change that needs ratification and a restart,
and the reviewer judged it not critical. It goes to the human.

## Resume notes

- Stopped after step 0 for ratification, as the human ordered.
  The orchestrator reran `render.sh --check` and `validate-agent-files.sh`; both passed.
- Next: step 0b (service-engineer, 30 minutes), then the incident report and the order in
  `prompt.md`; `carried-items.md` comes before documentation task D1.
- All agent work must finish by 16:00 CST on 2026-11-30.
- Human input: the final management-account bill is $22.25 for both accounts; it is the
  authoritative total cost.
  Correction (2026-11-30, human): this line first read 2.25, a shell-expansion typo.
- Step 0 ratified by the human (`human-gate.md`), committed as c049830; the human
  restarted the session. The orchestrator resumed at step 0b.
- Student identity and the other human additions are in `prompt.md`.
