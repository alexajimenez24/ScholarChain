# Phase 17 human gate

## Step 0 ratification (constitutional change)

I reviewed the step 0 diff (docs/agent-runs/phase-17/output-step-00.diff). It restores code-reviewer to the high tier (opus, effort high) in .agents/roles/code-reviewer.md and the rendered .claude/agents/code-reviewer.md and .codex/agents/code-reviewer.toml, and updates the matching text in AGENTS.md, docs/agents.md section 4 and the .agents/models.json comment. The tools fence (Read, Grep, Glob, Bash), hooks, deny rules, write territories and MCP access are unchanged. render.sh --check and validate-agent-files.sh passed. I ratify it. The session is restarted before any further Phase 17 work.

## Phase 17 decision

Phase 17 is accepted with notes. The documentation, the final report (all 25 sections), the demo script, INC-001 and the release manifest are complete. The final re-check returned **APPROVE WITH NOTES**, with no critical or major findings. Final-gate status:

- **Met:** `sbt clean check` on a fresh copy of the files (1,189 tests: 1,032 passed, 0 failed, 157 skipped because they need the 25k run data that isn't in git, 1 live AWS test ignored); the bounded local pipeline rerun on the committed sample; the cleanup rehearsal, done for real in both accounts.
- **Partly met:** Terraform and the documented final state (removed); README replay (the cloud commands are documented with pointers to their phase evidence, not rerun); reviewer approval (APPROVE WITH NOTES); the release manifest (the job-jar entries carry run IDs but no explicit commit field).
- **Not met:** query and evidence examples. No deployed or local query was run. The end-to-end and verifier tests pass on bounded fixtures, and the documents say exactly that.

## My decisions and manual edits

- I approve INC-001 as written. On its two questions: no 100k rerun before the deadline (time and budget), and alarms before unattended runs are recorded as a follow-up for the observability owner. INC-002 was not written.
- I edited two agent-written lines by hand: `reports/final-report.md` (P17-06 marked done instead of open) and `docs/deliverables.md` (the second review report marked done instead of planned). I also filled in the final-report and video links in README.md and the final report.
- Final AWS cost: **$22.25** across both accounts, from the management account's bill.

## Deviations and open items

- The orchestrator ran on Sonnet, below its required tier. The final review and re-check ran on Opus as ratified in step 0.
- The usage limit interrupted the first D1 attempt and the first final-review attempt; fresh agents reran both.
- `sbt dockerLocal` failed, possibly because of the snap-packaged Docker (unverified), so no images were built for the release code.
- One guard test fails in a fresh git clone until sbt has run once; the README tells graders to run sbt first. Owner: factory-engineer.
- infra-engineer was once started before a short notes update had finished, breaking the one-at-a-time rule.
- Short STATUS.md update reports were not saved, and both review reports were retyped from the reviewers' messages.
- `sbt check` and `scripts/check.sh` were not rerun after the last documentation, manifest-script and Terraform-comment changes. No Scala source changed after the clean run.

## Phase 17 decision

Phase 17 is accepted with notes. The documentation, the final report (all 25 sections), the demo script, INC-001 and the release manifest are complete. The final re-check returned **APPROVE WITH NOTES**, with no critical or major findings. Final-gate status:

- **Met:** `sbt clean check` on a fresh copy of the files (1,189 tests: 1,032 passed, 0 failed, 157 skipped because they need the 25k run data that isn't in git, 1 live AWS test ignored); the bounded local pipeline rerun on the committed sample; the cleanup rehearsal, done for real in both accounts.
- **Partly met:** Terraform and the documented final state (removed); README replay (the cloud commands are documented with pointers to their phase evidence, not rerun); reviewer approval (APPROVE WITH NOTES); the release manifest (the job-jar entries carry run IDs but no explicit commit field).
- **Not met:** query and evidence examples. No deployed or local query was run. The end-to-end and verifier tests pass on bounded fixtures, and the documents say exactly that.

## My decisions and manual edits

- I approve INC-001 as written. On its two questions: no 100k rerun before the deadline (time and budget), and alarms before unattended runs are recorded as a follow-up for the observability owner. INC-002 was not written.
- I edited two agent-written lines by hand: `reports/final-report.md` (P17-06 marked done instead of open) and `docs/deliverables.md` (the second review report marked done instead of planned). I also filled in the final-report and video links in README.md and the final report.
- Final AWS cost: **$22.25** across both accounts, from the management account's bill.

## Deviations and open items

- The orchestrator ran on Sonnet, below its required tier. The final review and re-check ran on Opus as ratified in step 0.
- The usage limit interrupted the first D1 attempt and the first final-review attempt; fresh agents reran both.
- `sbt dockerLocal` failed, possibly because of the snap-packaged Docker (unverified), so no images were built for the release code.
- One guard test fails in a fresh git clone until sbt has run once; the README tells graders to run sbt first. Owner: factory-engineer.
- infra-engineer was once started before a short notes update had finished, breaking the one-at-a-time rule.
- Short STATUS.md update reports were not saved, and both review reports were retyped from the reviewers' messages.
- `sbt check` and `scripts/check.sh` were not rerun after the last documentation, manifest-script and Terraform-comment changes. No Scala source changed after the clean run.
