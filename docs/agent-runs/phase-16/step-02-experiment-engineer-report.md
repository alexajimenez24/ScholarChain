HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; `sonnet` in `.agents/models.json`)

# Phase 16 Part 2, task P2-T3 (E2): group 4, answer quality. MISSING DATA

Paths are relative to `/home/ajcreator/scholarchain-p16`.

## Cause

Group 4 was to be measured on the answers captured by experiment G.
**Experiment G never ran, so there is no captured answer.**
Phase 15 records the reason as: app not deployed (budget); Neptune graph very probably missing because B failed (`docs/agent-runs/phase-15/agent-report.md` line 106).
The app and observability stacks were never applied (`agent-report.md`, "Phase 14 gate items on sc2: all NOT MET"). So no evidence-backed answer was produced in sc2.
"Graph very probably missing" is an inference that rests partly on a live read that is not in raw.

`experiments/g-benchmark-capture/` has a manifest (SHA-256 `d5354541a5dbdfb1e0849ee54e8a1acebd75b042b5742bc755a8ed57a89cee56`) and no `raw/` run.
`experiments/derived/missing.csv` has the row `g-benchmark-capture,-,run,no raw run exists`.
`experiments/derived/g-questions.csv` holds a header line only: no data, not zero.

## Required items

| Item | Value | Cause |
|---|---|---|
| Claim support rate | MISSING DATA | no captured answer, so no claim to check |
| Coauthor-edge validity | MISSING DATA | no answer states an edge; no capture to check against the stores |
| Graph-path validity | MISSING DATA | no answer states a path |
| Supporting-publication validity | MISSING DATA | no answer cites a publication |
| Identifier accuracy | MISSING DATA | no identifier in any captured answer |
| Numerical accuracy | MISSING DATA | no number in any captured answer |
| Contradiction rate | MISSING DATA | no captured answer or evidence bundle |
| Abstention quality | MISSING DATA | no captured answer or abstention |
| Human rating: usefulness | MISSING DATA | no answer to rate |
| Human rating: clarity | MISSING DATA | no answer to rate |

These are missing values.
None of them is zero, 0 percent or 100 percent.

## Human rating

By the human's Part 2 change of the plan:

- No rating sheet was prepared, and no filled or empty rubric file was produced.
- No sample was drawn, and no seed was chosen or recorded.
- Step E2 does not stop at READY-FOR-HUMAN-RATING, because there is nothing to rate.
- No rating exists. I wrote nothing in `datasets/gold/`. The listing showed `er-gold-v1.csv` only, so there is no `answer-ratings-v1.csv`.

## No substitution

I did not present any of these as an answer-quality result: the Phase 09 offline benchmark, grounding, verifier, abstention or injection unit and adversarial tests, local runs with test doubles, or Phase 14 evidence.
Such tests show how code behaves on prepared inputs. They do not measure the answers of the deployed system.
No check against the deterministic stores was run, and no LLM judged anything.
I generated no answer.

## Threats to validity

- The project has no measured evidence in this evaluation about the quality of answers from a deployed run: not their support, their accuracy, their abstention or their value to a reader.
- No claim of grounded or correct deployed answers should rest on this evaluation.
- To measure this group, a deployed app with a loaded graph, an approved G run with its cost sign-off, and a human rating would be needed. None of these is planned or approved here.

---

STATUS: COMPLETE (the task is to record the group as missing data; no group 4 metric exists)
OWNER: experiment-engineer
WORK ORDER: Phase 16 Part 2, task P2-T3, report B: group 4.

FILES CREATED:
- `/tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/step-02-experiment-engineer-report.md`

FILES MODIFIED: none.

COMMANDS RUN (shared with report A):
- `ls datasets/gold`: `er-gold-v1.csv`.
- `grep -E ",-,run," experiments/derived/missing.csv`: rows for a, c, d, f and g.
- `sha256sum experiments/g-benchmark-capture/manifest.json`.
- `timeout 600 sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256`: rc=0 before and after the group 5 computation.

TEST RESULTS: none run. No sbt, by the work order.

VALIDATION RESULTS: experiment G manifest `experiments/g-benchmark-capture/manifest.json`; raw data path: none; scale events, latency, throughput, errors and cost: not applicable, the experiment did not run.

ASSUMPTIONS:
- "Identifier and numerical accuracy" is listed as two rows. "Human rating rubric for usefulness and clarity" is listed as two missing ratings.

RISKS:
- The whole group is missing.
- Not done: no rating sheet, sample or seed; no store check; no capture; nothing in `datasets/gold/`; no AWS call; no commit.
- Resources left running: none started by this task.

MANUAL ACTION REQUIRED: none. No rating is asked from the human.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: P2-T4 (E3), then `docs/evaluation.md` and the code-reviewer trace check.
