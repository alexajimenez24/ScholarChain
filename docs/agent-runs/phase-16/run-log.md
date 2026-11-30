# Phase 16 run log: Part 1 (2026-11-29, worktree scholarchain-p16, unattended)

Harness for every row: claude-code. Agents ran one task at a time.
Start and end times were not recorded per step. Observed timestamps (-06:00):
10:32:53 freeze check after T1, 10:42:08 after T2, 11:07:11 after T3,
11:21:31 final check.

| Step | Agent | Model | Report file | STATUS |
|---|---|---|---|---|
| T0 | documentation-engineer | haiku (low, step-down: STATUS edit) | not saved | COMPLETE |
| T1 | experiment-engineer | sonnet | step-00f-experiment-engineer-report.md | COMPLETE |
| T1s | documentation-engineer | haiku (low, step-down: STATUS edit) | not saved | COMPLETE |
| T2 | test-engineer | opus (high) | step-00t-test-engineer-report.md | READY-FOR-HUMAN-REVIEW |
| T2s | documentation-engineer | haiku (low, step-down: STATUS edit) | not saved | COMPLETE |
| T3 | experiment-engineer | sonnet | step-01a-experiment-engineer-report.md | COMPLETE |
| T3s | documentation-engineer | haiku (low, step-down: STATUS edit) | not saved | COMPLETE |
| T4 | experiment-engineer | sonnet | step-03a-experiment-engineer-report.md | COMPLETE |
| T5s | documentation-engineer | haiku (low, step-down: STATUS edit) | not saved | COMPLETE |
| T5 | orchestrator | main session | this file | COMPLETE |

## Orchestrator choices (human away; recorded, not asked)

1. `docs/agent-runs/**` is orchestrator territory. Agents drafted the freeze list and
   their reports in the session scratchpad; the orchestrator copied them here with `cp`.
2. T1 and T2 reports are named `step-00f-*` and `step-00t-*`, so that the names the
   prompt reserves (`step-01`, `step-02`, `step-03`) stay free for Part 2.
3. The task list is one separate section in `STATUS.md`, to keep Monday's merge small.
   Phase 15 edits its own copy of that file in the main checkout.
4. `STATUS.md` updates after T1 and T2 ran while the next owner task was running.
   The update work orders barred sbt and Python.
5. The five documentation-engineer reports were returned to the main session and were
   not saved as files. This departs from `docs/agent-runs/README.md`. Their edits are
   in `STATUS.md`.
6. No review ran, per the Part 1 rules. `versions.md` is left for Part 2.
7. `sbt check` was not run. E1 reports one `sparkAnalytics/test` run (48 of 48).
   The T2 unit test (15 passed, as reported) is not part of `sbt check`.

## T5 final check (orchestrator, observed 11:21:31)

- `sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256`: exit 0.
  1314 lines. List SHA-256
  `e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6`, as at T1.
- Scan of untracked files for access key IDs, private key headers, GitHub tokens and
  ARNs with a 12-digit account ID: no matches. Bare 12-digit numbers were not scanned.
- Main checkout: `git status` shows only untracked `docs/agent-runs/phase-15/` files;
  HEAD 383004d. This does not show changes to git-ignored files there; the freeze
  check covers only the files it lists.
- Process list: the Phase 15 B monitor was running; no sbt or Java process.

## Deviations disclosed by agents

- T3: three small shell commands while its sbt run was in the background (one read the
  log); one empty no-op heredoc; two guard blocks. No second sbt or Python ran.
- T4: read and searched `human-gate.md` files with shell commands instead of the Read
  tool (reads only); three guard blocks; one inline Python edit of its own ledgers
  that stopped partway and was finished with Edit.
- T5s: one guard block (arithmetic expansion), reworded.

Part 2 should count these with the other Phase 16 events.

# Part 2 (started 2026-11-29 about 23:23 CST, human asleep)

Harness: claude-code. Orchestrator: main session on `claude-sonnet-5-5`, below the high
tier that `AGENTS.md` sets for the orchestrator.

Work order: the human's Part 2 changes (pasted in the session at 23:25): freeze the Phase
15 inputs; groups 3 and 4 are MISSING DATA (experiment G never ran); no rating sheet;
group 5 from experiment B only; complete E3; `docs/evaluation.md`; one review, one repair
round, one re-check; end with the commit, fast-forward and push commands. No AWS calls,
no commits.

## Orchestrator choices (recorded, not asked)

1. Part 1 was already committed (b5d9eea) on top of main (0995df0); no rebase was run.
2. The two E1 graph findings are carried to their owners as recorded items. No code
   repair: the Part 2 changes ask for none.
3. Groups 3 to 5 and group 4 ran as one experiment-engineer task with two reports.
4. Small STATUS.md updates (haiku, no sbt or Python) run beside the next owner task.
5. As in Part 1, documentation-engineer's short STATUS reports are not saved as files.

## Part 2 events up to the E3 task

1. guard-dangerous blocked one orchestrator command that held a git hooks-path config
   query. Nothing in it ran. It was rerun without that query.
2. Orchestrator tier rule breach: test-engineer (high tier) was started on `sonnet`. The
   orchestrator noticed, stopped it, and found no change to the tree and no draft. It was
   relaunched fresh on `opus`.
3. Freeze extension: 149 lines appended by the orchestrator; 1463 lines; check exit 0 at
   23:30:14 CST; the first 1314 lines unchanged.
4. P2-T3 disclosed deviations: its first script run failed (wrong line numbers); it fixed
   its new script with `sed -i`; one inspection command held an empty heredoc.

## Part 2 steps

| Step | Agent | Model | Report file | Result |
|---|---|---|---|---|
| P2-T0 | documentation-engineer | haiku | not saved | COMPLETE |
| P2-T1 | experiment-engineer | sonnet | step-00g-*.md | COMPLETE |
| P2-T2 | test-engineer | opus | step-02t-*.md | COMPLETE |
| P2-T3 | experiment-engineer | sonnet | step-01-*.md, step-02-*.md | COMPLETE |
| P2-T4 | experiment-engineer | sonnet | agent-report.md | COMPLETE |
| P2-T5 | documentation-engineer | sonnet | step-03-*.md | COMPLETE |
| P2-T6 | code-reviewer | sonnet | review-report.md | REQUEST_CHANGES |
| P2-T7 | documentation-engineer | sonnet | repair-01-*.md | COMPLETE |
| P2-T8 | code-reviewer (fresh) | sonnet | review-report-02.md | APPROVE |
| P2-T9 | orchestrator, documentation-engineer | sonnet, haiku | this file | close |

Short STATUS updates (P2-T1s, T2s, T3s, T5s, T7s and the final one) ran on haiku and
their reports were not saved.

## Events after the E3 cutoff (not in the E3 counts)

- P2-T5, P2-T6 and P2-T7 deviations and limits: their reports, and `docs/evaluation.md`.
- P2-T8: two guard blocks (nothing in them ran); twice two Python calls were sent in one
  tool batch, against the one-process rule (the first time one was blocked; concurrency
  of the second pair is not known). See `review-report-02.md`.
- P2-T7s: its hand-back says it replaced the STATUS state block that P2-T7 had edited,
  and that it noted a model-name mismatch between its header and the repair report
  (they are different agents on different models).
- Orchestrator: the full text of every agent report was not repeated in the main
  session, which departs from the `AGENTS.md` phase-report rule; the saved report files
  carry them, except the unsaved STATUS reports. `review-report.md` and
  `review-report-02.md` were retyped by the orchestrator from the hand-back messages,
  with the layout and report fields lightly rearranged, not byte for byte.
- No second `sbt check` and no sbt run in Part 2. Python changes under `experiments/`
  and `tests/benchmark/` are outside `sbt check`.

## Close

Open after the one repair round: 4 NITs in `review-report-02.md` (documentation-engineer),
carried to the human. No CRITICAL, MAJOR or MINOR finding is open from the Part 2
review; the carried Part 1 and earlier-phase items stay as recorded.
No AWS call by any agent as far as their reports state, and nothing committed.
