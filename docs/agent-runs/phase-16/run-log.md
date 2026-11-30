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
