# Runbook

Environment `dev`, us-east-2.
Both accounts are torn down, so nothing is running now.

**No cloud command here was rerun in Phase 17.**
Each section says where the command ran, or that it never ran.
Details of script flags are in each script's header and in
[infra/README.md](../infra/README.md).
The commands were not replayed by documentation-engineer.

## Who may run what

| Action | Who |
|---|---|
| `plan.sh` | infra-engineer, or the human |
| Sign a plan hash and cost in `human-gate.md` | human only |
| `deploy.sh`, `rollback.sh`, `smoke-test.sh`, `run-bounded-pipeline.sh` | deploy-engineer after the gate (in Phases 14 and 15 the human ran many of these) |
| `cleanup.sh`, any destructive data step | human only |

Never run raw Terraform apply or destroy.
Every run that adds cost needs the human's sign-off against the $25 cap.

## Deployment

1. Start from a clean, committed tree; `source toolchain/env.sh`; set `AWS_PROFILE`
   explicitly in every shell.
2. For each stack, in the order foundation, data, compute, app, observability:
   `scripts/plan.sh --env dev --stack <stack>` (add `--window on` for Neptune and the
   EMR endpoints; `--window off` plans their destruction).
3. The human reads the plan and writes `APPROVED-COMMIT`, `APPROVED-ENVIRONMENT`,
   cost lines and one `APPROVED-PLAN-SHA256` per plan.
4. `scripts/package.sh` builds jars and images.
5. `scripts/deploy.sh --env dev --stack <stack> --phase NN`.
6. A foundation plan with admin changes is applied by the human with administrator
   credentials.

Where it ran: Phase 14 ([report](agent-runs/phase-14/agent-report.md), `plan-*.txt`,
`deploy-*.txt`; the app deploy failed at verify) and Phase 15 (foundation, data and
compute only). Observability was never deployed.

## Bounded pipeline run

```bash
scripts/run-bounded-pipeline.sh --env dev --phase NN \
  --snapshot-dir datasets/samples/local/<snapshot label> \
  --embed-units 0 --neptune-load true
scripts/run-bounded-pipeline.sh --env dev --status <run label>
scripts/run-bounded-pipeline.sh --env dev --finish <run label>
```

Run these without an outer `timeout` and never send a second interrupt
([phase-13 gate](agent-runs/phase-13/human-gate.md)).
After any interrupt or failure, check by hand that no EMR cluster is active and that
ECS is at zero.
Without the app stack, add `--keep-services`.
Where it ran: Phase 14 (25k, five starts) and Phase 15 (100k, experiment B).
The local, no-AWS version is in
[README](../README.md#bounded-local-data-run-no-aws) and was replayed in Phase 17.

## Smoke tests

```bash
scripts/smoke-test.sh --env dev --researcher "<name in the served run>"
```

It checks the deployed revision, task health, a 401 without a token and, with a token
in `SCHOLARCHAIN_SMOKE_TOKEN` (obtained by the human), an evidence-backed query, its
evidence, idempotent replay, a 422 path and graph readiness.
**It was never run against a deployment, and no smoke test ever passed in the cloud**
([phase-14 report](agent-runs/phase-14/agent-report.md),
[phase-15 report](agent-runs/phase-15/agent-report.md)).
Only its dry run ([phase-13](agent-runs/phase-13/output-dry-smoke-test.txt)) and
offline guard tests with stubbed AWS replies
([record 04](agent-runs/phase-17/replay/d1/04-scripts-check.txt)) ran.

## Common failures (all observed)

| Symptom | Cause as recorded | Action taken | Source |
|---|---|---|---|
| Apply stops on `AccessDenied` (Cognito domain, Cloud Map, `route53:CreateHostedZone`) | deployment role lacked permissions | repairs 1 and 5; foundation re-applied by the human; new signed plan | [P14] |
| "Saved plan is stale" | the plan had already been applied | nothing changed; plan again | [P14] |
| `UnsupportedClassVersionError` in `neptune-load` | node default Java 8 | commit 6493ab9 runs the loader on Java 17; confirmed on the next run | [P14] |
| EMR cluster start fails | On-Demand vCPU quota 8, held by a duplicate start | quota raised to 32; Phase 15 added a duplicate-start guard | [P14] |
| `HttpConnectTimeoutException`, then Neptune 503 "Dependency Timeout" | Neptune security group had no egress to S3 | commit bc4d671: tcp 443 to the S3 prefix list | [P14] |
| Execution FAILED after a completed Neptune load; DynamoDB not loaded | the run failed before `load-dynamo`; the history shows EMR idle auto-termination during the loader step (link inferred) | carried to Phase 15; never verified in a later cloud run | [P14] |
| ECS tasks exit 1, "Unable to access jarfile" | image directory mode (hypothesis in Phase 14) | scaled to zero; fix and image check added in Phase 15, **never verified in the cloud** | [P14] |
| Bedrock `ValidationException` "Operation not allowed" | `authorizationStatus NOT_AUTHORIZED` | support case; moved to a second account for Phase 15 | [P14], [P15] |
| `neptune-load` OOM, `TIMED_OUT`, cluster WAITING | loader heap exhausted at 100k; the uncatchable cap skips termination | human terminated the cluster; no rerun | [INC] |
| Watcher fails mid-run | AWS login expired | run kept as failed | [INC] |
| `GUARD-FAILED` about the ECS cluster name | app stack absent | expected without the app; check EMR by hand | [INC] |
| `emr list-instance-groups` rejected; `describe-cluster` denied | CLI lacks the call; missing IAM action | **not fixed** | [P15] |
| Budget alerts silent | not set up correctly | human read the bill by hand; **not fixed** | [P15] |

[P14]: agent-runs/phase-14/human-gate.md
[P15]: agent-runs/phase-15/human-gate.md
[INC]: incidents/INC-001.md

Local failures seen in Phase 17: `sbt dockerLocal` "context path not found" in a copy
under `/tmp` (cause not established), and one hook test case failing there
([replay record](agent-runs/phase-17/replay/d1/README.md)).
The hook test fails in any fresh clone until sbt has created `project/target`; run sbt
or `scripts/check.sh` first, or expect 94 of 95
([final review](agent-runs/phase-17/review-report.md), finding 1; factory-engineer).
A Terraform test failed when `AWS_PROFILE` named a profile that no config file
defined.

## Rollback

```bash
scripts/rollback.sh --env dev --phase NN --to-commit <40-hex sha> --dry-run
scripts/rollback.sh --env dev --phase NN --to-commit <40-hex sha>
```

- It only points the three ECS services at an earlier active task definition revision.
  It never runs Terraform and never touches data or schemas.
- Infrastructure rollback: plan the earlier commit and apply it through the same gate.
- Data rollback: none. No agent repairs or deletes data.
- **It never ran against a deployment.** Phase 14 had no earlier app revision
  ([report](agent-runs/phase-14/agent-report.md)).
  Only the [dry run](agent-runs/phase-13/output-dry-rollback.txt) is recorded.
- Whether the ECS circuit breaker rolled anything back in Phase 14 was not
  established.

## Incident escalation

1. Capture evidence before changing anything; `/incident` routes to
   incident-responder.
2. incident-responder diagnoses read-only and writes only `docs/incidents/**`.
   It may ask for `/rollback` when the current deploy is the proximate cause, and may
   scale an ECS service only to 1 or 2 tasks.
3. Go to the human for: data, schema or security findings; two failed deploys of one
   commit; no hypothesis after 15 minutes ([agents.md](agents.md), section 6).
4. Record: incident ID, times, detection source, impact, run IDs, timeline, root
   cause, recovery, data integrity, follow-up owner, preventive control.
   Example: [INC-001](incidents/INC-001.md) (retrospective; INC-002 was not written).

There is no automatic paging: the alarms were never deployed, and their action list is
empty by default.

## Evidence archive

```bash
scripts/archive-evidence.sh --env dev --phase NN [--run <label>]
```

It did **not** run in Phase 14, and no Phase 15 record of a run was found.
Only its [dry run](agent-runs/phase-13/output-dry-archive.txt) is recorded.

## Cleanup (human only)

```bash
bash scripts/cleanup.sh --env dev --dry-run   # no AWS call, no terraform command
bash scripts/cleanup.sh --env dev             # list mode: deletes nothing
SCHOLARCHAIN_CLEANUP_CONFIRM=destroy-dev bash scripts/cleanup.sh --env dev --execute
```

- Agents are blocked from every mode.
  Run in a plain terminal, after reading the list output.
- The dry run exits 3 by design.
- `--execute` terminates project EMR clusters, then destroys observability, app,
  compute, data (except the data lake) and foundation.
- Kept: data-lake buckets with their contents, and the state bucket. They bill for
  storage, and after cleanup no budget alert covers them.
- If a foundation destroy hits a `DeleteConflict` on the budget deny policy, rerun it
  (observed once in sc2; an IAM timing race).
- Verify afterwards with direct service checks; the tagging index lagged.

Where it ran: Phase 15, both accounts
([gate](agent-runs/phase-15/human-gate.md),
[sc2 list](agent-runs/phase-15/sc2-cleanup-list.txt),
[temp list](agent-runs/phase-15/temp-cleanup-list.txt),
[sc2 checks](agent-runs/phase-15/sc2-cleanup-checks.txt)).
temp was torn down from a worktree at the Phase 14 commit, whose backend pointed at
temp's state bucket; no after-cleanup inventory of temp is in the repository.

## Parked environment cost

A failed Phase 14 deploy left NAT, two interface endpoints and Neptune billing,
estimated then at about $0.23 to $0.47 per hour (estimate, not a bill).
`--finish` scales ECS to zero but does not remove these; park or clean up.
