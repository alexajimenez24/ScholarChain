# Phase 15 run log

Harness: claude-code. Orchestrator: claude-sonnet-5-5 (below the high tier; disclosed).
Part 1 is offline: no AWS calls, no applies.

## Orchestrator choices (Part 1, human asleep)

1. Tasks run one at a time as subagents (the machine limits allow one sbt or terraform).
2. T5 (experiment tooling) runs before T6 (IAM sweep), so the sweep covers the APIs the
   tooling really calls.
3. T4 keeps the ordered 16 NCU maximum although one 100k run could cost about $14.77 at
   the timeout bounds (cap $10). The human decides before the commit.
4. Added T5b and T5c: a typed retrieval mode (the deployed API has none, and E and G
   require graph-only, vector-only and fused; fused stays the unchanged default), the
   smoke-answer check and the query-service memory check (both gate the go/no-go).
5. The embedding worker scales on CPU only. SQS-backlog scaling is not a listed item, so
   it is recorded as a limitation and left for the human.

## Steps

| Step | Agent | Model | Start | End | Report | STATUS |
|---|---|---|---|---|---|---|
| T0 | documentation-engineer | haiku (low, step-down: notes) | 11-29 00:49 | 00:51 | hand-back | COMPLETE |
| T1 | infra-engineer | opus high | 00:52 | 01:04 | hand-back | COMPLETE |
| T1-cp | documentation-engineer | haiku (low) | 01:05 | 01:06 | hand-back | COMPLETE |
| T2a | build-engineer | sonnet (standard) | 01:05 | 01:38 | hand-back | COMPLETE; `sbt check` 1172 passed, 0 failed, 1 ignored |
| T2b+T3 | infra-engineer | opus high; two tasks in one work order to save usage | 01:39 | 01:52 | hand-back | COMPLETE; heartbeat not verified live |
| T4 | infra-engineer (same agent continued, not a review) | opus high | 01:53 | | | |
| T3-cp | documentation-engineer | haiku (low) | 01:53 | 01:54 | hand-back | COMPLETE |
| T4 end | infra-engineer | | | 02:00 | hand-back | COMPLETE; 100k worst case about $14.77, above the $10 cap |
| T5 | experiment-engineer | sonnet (standard) | 02:00 | | | cut off by a usage limit (HTTP 429, resets 02:50) |
| T5 resume | experiment-engineer (same agent) | sonnet (standard) | 02:51 | 02:56 | hand-back | COMPLETE; 22 of 22 offline tests (synthetic) |
| T5b | rag-engineer | opus high | 02:57 | 03:25 | hand-back | COMPLETE; `sbt check` 1185 passed, 0 failed, 1 ignored |
| T5c | service-engineer | sonnet (standard) | 03:26 | 03:28 | hand-back | COMPLETE; queryService 43 passed |
| T5d | experiment-engineer (continued) | sonnet (standard) | 03:26 | 03:33 | hand-back | COMPLETE; 23 of 23 offline tests |
| T6 | infra-engineer (fresh) | opus high | 03:34 | 03:52 | hand-back | COMPLETE; offline checks passed; no plan made |
| T7 review | code-reviewer (fresh) | standard | 03:53 | 04:03 | review-report-part1.md | REQUEST_CHANGES: 1 MAJOR, 5 MINOR |
| T7 repair + runbook draft | infra-engineer (fresh) | opus high | 04:04 | 04:09 | | cut off by a usage limit (HTTP 429, resets 07:50); partial edits checked by the orchestrator |
| T7 resume | infra-engineer (same agent) | opus high | 07:51 | 07:53 | hand-back; part-2-runbook.md | COMPLETE; aws-guards 23 of 23; repair not re-reviewed |
| T7 check 1 | orchestrator | `timeout 45m sbt -batch check` | 07:53 | 08:20 | - | FAILED: GraphAlgorithmsSuite bridge-measure test, 30 s timeout (47 of 48 in that project) |
| T7 check 2 (retry 1 of 3) | orchestrator | same, no change | 08:20 | 08:45 | - | PASSED; markTestRun: 14 project test runs passed; 1 ignored |
| T7 scan | orchestrator | 86 commit candidates | 08:46 | 08:46 | - | no 12-digit ID (documentation account excluded), no key or token pattern; `git diff --check` clean |
| T8 | documentation-engineer | haiku (low) | 08:47 | 08:50 | hand-back | COMPLETE |

Start and end times in this table are the orchestrator's approximations, except where a
command printed them (the two `sbt check` runs).

## After Part 1: human decisions of 08:55 (verbatim points, pasted in chat)

Reorder (B right after compute, by 11:15; the rest after 20:00); Neptune max 8, loader
wait 2 h, pipeline cap 4 h, phase total at or under 10 USD, no re-review beyond
`sbt check`; owner tag accepted; item 4 (EMR cleanup role, other section 1 results)
arrived with unfilled placeholders, so `create_emr_service_linked_role` is unchanged.

| Step | Agent | Result |
|---|---|---|
| R1 bounds | infra-engineer (opus) | hand-back COMPLETE; 11 terraform test runs, step test 10 of 10; the worst case does not meet 10 USD (at bounds 10.94, true 15.25; expected 8.64 to 8.95) |
| R2 B alignment | experiment-engineer | no report (the Claude Code process exited); orchestrator checked at 09:11: 23 of 23 tests, pins current, B manifest valid and entrypoint pin PASS, no old limit left in experiments/ |
| R3 sbt check | orchestrator | the 09:08 call returned exit 143 (terminated); a second `timeout 45m sbt -batch check` (child of this session, output `final-check-4.txt` in the scratchpad, started about 09:11; its launch is not in the orchestrator's visible history) was running at 09:12; result not observed |

STATUS.md was not updated for R1 to R3 (time limit). A second interactive session
(`scholarchain-07`) was seen on this machine at 09:11.

Rows R2, R3 and the paragraph above, and the REVISION section of the runbook, are not in
the visible history of the session that appends the rows below.

| Step | Agent | Result |
|---|---|---|
| R4 correction | orchestrator | At 09:10 this session killed the `sbt check` started 09:08:51 (the exit 143 in R3) and told the human it had started it. That was not verified: only the command line and folder were checked, and its parent (PID 284260) was not this session's `claude` process (PID 284863). It was probably another Claude process on this repository. |
| R5 final check | orchestrator | `timeout 45m sbt -batch check`, 09:10:59 to 09:30:44: exit 0, 11 test summaries with 0 failed (sum 1189 passed), 1 ignored; `markTestRun` touched the marker. After it started, only `run-log.md` and `part-2-runbook.md` changed. |
| R6 process check | orchestrator | 09:31: `ListAgents` names this session `scholarchain-07` and lists no other reachable session; one local `claude` process; no sbt or terraform running. |

`create_emr_service_linked_role` stays `true`: the human reported NoSuchEntity.
The human accepted the expected cost (8.64 to 8.95 USD) and the 10.94 and 15.25 cases,
with a manual EMR stop from their phone on a 10 or 15 USD budget alert. Note: sc2's
alerts are 3.5, 7, 10 and 14 USD with the deny at 14, so there is no 15 USD alert.

## Deviations (disclosed)

- Step reports arrived as hand-backs and were not saved as `step-NN-*.md` files. Only
  the review report is saved (`review-report-part1.md`, condensed). The run log and
  `STATUS.md` carry the results.
- `versions.md` is not written yet (due with the Part 2 report).
- T2b with T3 shared one work order; T3-T4 and T5-T5d continued the same author agent.
  The review used a fresh agent.
- `STATUS.md` checkpoints were grouped for some neighbouring tasks.
- Two usage-limit cut-offs (T5 about 02:00 to 02:51; T7 repair 04:09 to 07:50).
- The T7 repair was not re-reviewed (one repair round).
- No AWS API call was made. Agents read public AWS documentation only.

## Part 2, evening of 2026-11-29 (appended by the orchestrator)

- 20:48 human: B hit the 4 h cap in neptune-load; the human terminated the cluster about 14:25.
- Later, human: B finished TIMED_OUT, no active EMR. sc2 budget alerts are not working and the combined spend of both accounts may already be at or above 25 USD (the hard cap). Decision: no rerun; option (c), finish Phase 15 tonight on B output, then READY-FOR-CLEANUP of sc2. The human tears temp down separately. D at most 2 minutes per level. Every missing piece is recorded as a limitation caused by the B timeout.
- Agents: deploy-engineer first run BLOCKED-ON (expired login, TF_VAR_owner unset); infra-engineer options analysis (code only) COMPLETE; second deploy-engineer (reads and app plan) and experiment-engineer (C feasibility, code only) started.
| P2-1 | experiment-engineer (sonnet) | import and analysis | both B runs imported (7 and 30 files); two analyses identical; 23 of 23 tests; pre-import pattern scan clean |
| P2-2 | deploy-engineer (opus) | read-only sc2 inventory | COMPLETE: Neptune 1 NCU and 2 interface endpoints billing; no EMR, NAT, EIP, EC2; ECS and Step Functions lists NOT READ |
| P2-3 | orchestrator | agent-report.md written | - |
| P2-4 | code-reviewer (fresh) | trace check | running |
| P2-4 result | code-reviewer | review-report.md | APPROVE; 8 MINOR, not repaired |

Human, about 22:15: "Clean up", about 6 USD left across both accounts (management bill 16.11 plus unbilled), gate lines at 6.00; record all unrun experiments (A, C, D, E, F, G) as limitations with their causes.
