# Phase 14 report: closed as a PARTIAL DEPLOYMENT

HARNESS: claude-code
MODEL: claude-sonnet-5-5 (orchestrator, closing session). Assembled from the saved outputs
and step reports. This session made no AWS call, apply, pipeline run or source edit.

STATUS: PARTIAL. The Phase 14 gate is NOT met. Closed on the human's decision
(chat, 2026-11-28): no more applies or pipeline runs.
OWNER: orchestrator (assembly); deploy-engineer owns the deployment steps.
WORK ORDER: `prompt.md`, with the later human decisions recorded in `run-log.md`.

Environment `dev`, Region us-east-2, final HEAD
`69daf658fe54505aa9bc2631301096fca164add9`.

## Gate result

| Gate item (`prompt.md`) | Result | Evidence |
|---|---|---|
| Services healthy and ready | NOT MET: 3 services at desired 1, running 0, deployments failed | `services-5.txt`, `stopped-tasks-5.txt` |
| Deployed image digests match the commit | PARTLY: the pushed `:69daf65` digests equal the local build IDs; no running task to check | `deploy-app-5.txt` |
| Smoke query returns an evidence-backed answer | NOT MET: smoke-test.sh was not run (no output saved) | `run-log.md` |
| No critical alarm stays active | NOT ASSESSED: observability was never planned or applied; no alarm state was read | `run-log.md` |
| Deployment report archived | PARTLY: this report is written; `archive-evidence.sh` was not run | - |

## Stacks

| Stack | Last successful apply | Result |
|---|---|---|
| foundation | 69daf65, 2026-11-29T04:49:01Z, human, admin credentials | applied (`deploy-foundation-5.txt`) |
| data | 8e62b2a, 2026-11-27T20:07:21Z, deployment role | applied, 108 added (`deploy-data.txt`) |
| compute | bc4d671, 2026-11-28T19:49:21Z, deployment role | applied (`deploy-compute-4.txt`); left behind HEAD on purpose |
| app | 69daf65, deployment role | resources applied (45 added, 3 destroyed), deploy FAILED at verify (`deploy-app-5.txt`) |
| observability | never | not planned, not applied |

The destroys in the last app apply were task definition replacements (new image tag). The
plan showed 0 stateful destroys and no IAM change (step 23).

Failed or refused applies: app `deploy-app.txt` (Cognito and Cloud Map IAM, token
validity), app `deploy-app-4.txt` (`route53:CreateHostedZone` denied), foundation
`deploy-foundation-3.txt` (plan SHA not in the gate; refused before any apply).

## Why the services did not start

- Observed: `deploy.sh` ended `FAILED step=verify: ECS services did not become stable
  within 20 minutes`.
- Observed: each service shows 4 stopped tasks, "Essential container in task exited",
  exit code 1.
- Observed, query-service only (4 log lines): `Error: Unable to access jarfile
  /opt/scholarchain/app.jar`. Logs of the other two services were not saved. They share
  the same Dockerfile, so the same cause is likely for them (inferred).
- Hypothesis, NOT VERIFIED: `docker/services/Dockerfile` runs
  `COPY --chmod=0644 app.jar /opt/scholarchain/app.jar` and then `USER 10001:10001`.
  If BuildKit also applied mode 0644 to the `/opt/scholarchain` directory it created,
  that directory has no execute bit and the non-root user cannot reach the jar. No image
  was inspected or run to check this. A free local check for Phase 15: list the mode of
  `/opt/scholarchain` in a built image. Owner of the file: build-engineer.

## Image digests (tag = full SHA 69daf65..., `deploy-app-5.txt`)

| Service | Pushed digest |
|---|---|
| query-service | `sha256:7a9604ba0a0430b6ccdc69dbf175106a0f81ab4d267c786168579a0cc9438d33` |
| graph-service | `sha256:7356cc0e96001289a3456a03bde92cc5c502ae9743cb5dfb46161794fa3d8868` |
| embedding-worker | `sha256:7e8d1acc4aa75453342be33647987b789d8bc3ac18ff1cac9c437e216cec7fca` |

Task definitions: revision 2 of each of the three families.

## App outputs

- API endpoint: `https://2p4jirn032.execute-api.us-east-2.amazonaws.com`
- ECS cluster: `scholarchain-dev`
- Cognito user pool and client IDs are in `deploy-app-5.txt`.
- Serving manifest: run `run-20261128t195548z-bc4d671`,
  `spark/run-manifests/run-8e24fa699faa456f.json` in the graph bucket.
- `LLM_ENABLED=false`: Bedrock stayed NOT_AUTHORIZED (human-reported).

## Pipeline runs (25k, run by the human)

| Run | Outcome |
|---|---|
| `run-20261127t213754z-8e62b2a` | neptune-load failed: Java 17 classes on a Java 8 default JVM |
| `run-20261127t214149z-8e62b2a` | ClusterStartFailed: vCPU quota, duplicate start |
| `run-20261128t052312z-6493ab9` | neptune-load failed: HttpConnectTimeoutException (cause not established) |
| `run-20261128t173716z-48e171a` | neptune-load failed: loader HTTP 503; the Neptune group had no egress rule |
| `run-20261128t195548z-bc4d671` | Neptune load COMPLETED, 8149564 records, 0 duplicates (human-reported); execution FAILED before load-dynamo |

For the last run, hadoop, entity resolution and spark also completed (human-reported).
Its history shows EMR's idle auto-termination ended the cluster during the loader step
(step 21a). That the local loader does not reset the idle clock is inferred.
`load-dynamo` never ran, so DynamoDB metrics are not loaded.

## Smoke, memory, alarms, rollback, release record

- Smoke test: not run; no evidence ID was fetched. From code, the smoke query would
  abstain on this data (step 21b), and run as the deployment role the script would stop
  earlier, at the health step (step 23).
- Query task memory: not measured. No running task was observed.
- Alarms: none read. Observability is not deployed.
- Rollback: `rollback.sh` was not run. There is no earlier app revision to return to
  (step 21c). Whether the ECS circuit breaker rolled anything back was not established.
- Release record: none written; `releases/` is empty.

## What is running and what it costs

After the failed apply the human ran `run-bounded-pipeline.sh --finish`
(`pipeline-finish-5.txt`, exit 0): the three services were scaled to 0 and no active EMR
cluster was found for that run.

Still deployed and billing at the last reading (step 23, before the app apply; not
re-read since): NAT gateway, its Elastic IP, 2 interface endpoints (EMR, SQS) and
Neptune Serverless.

- Estimate: about $0.231 to $0.472 per hour (about $5.54 to $11.33 per day), plus about
  $0.50 per month for the Cloud Map private zone. Fixed storage and key charges are not
  in this figure.
- Basis: earlier price figures (step 21c and the Phase 12 price files), NOT rechecked in
  step 23; Neptune capacity use not measured. No pricing URL was re-read at close.
- Budget: the gate's last figure is BUDGET-REMAINING-USD 19.00 (human). Actual spend
  was not measured here.
- `--finish` does not remove these. Its output reports app drift: services are at 0
  outside Terraform. Parking NAT needs a commit and an apply; `scripts/cleanup.sh` is
  the human's. `prompt.md` says cleanup runs the same day if Phase 15 cannot follow
  directly.

## Plan checksums

The signed list is in `human-gate.md` (12 `APPROVED-PLAN-SHA256` lines); the plan of the
last app apply is
`00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0`. Which plan each
earlier checksum belongs to is in `run-log.md` and the step reports.

## Deviations from the work order and the rules

1. One no-repair phase became five bounded repair rounds (human decisions), and HEAD
   moved from 8e62b2a to 6493ab9, 48e171a, bc4d671 and 69daf65.
2. The human ran the applies from step 05 on, not deploy-engineer.
3. Foundation was planned, and for the 6493ab9 and 69daf65 rounds applied, with admin
   credentials. The deployment role cannot plan foundation.
4. No `scholarchain-readonly` profile: read-only checks used the deployment role.
5. The services deployed with `LLM_ENABLED=false`.
6. The orchestrator ran on Sonnet 5.5, below the high tier.
7. The owner tag value (a person's name) stays in the evidence (human decision).
8. Step 15 reported no network gap after checking only the EMR-to-Neptune path. The
   missing Neptune egress was listed as unverified in step 16 and was not raised as a
   risk before two paid reruns.
9. Step 21c judged `route53:CreateHostedZone` granted from the Terraform text; the live
   call was denied.
10. In step 15 the agent tried the `scholarchain-tf` profile and the permission
    classifier refused the call; nothing ran.
11. The closing fresh code-reviewer check of the deployment report
    (`review-report.md`) was NOT run. This report is unreviewed.
12. The 25 step reports and 4 review reports are kept in full as files in this folder
    (`step-*.md`, `review-repair*.md`) and are not copied into this report.

## Carried to Phase 15

Blocking a healthy deployment:
- C1. The service containers cannot read `app.jar` (above; cause unverified).
- C2. `smoke-test.sh` and the `deploy.sh` digest check need `ecs:ListTasks` and
  `ecs:DescribeTasks`; `deploy.sh` must fail, not skip, when list-tasks is denied.
- C3. The smoke query abstains: accept quoted names in the planner and/or run
  load-dynamo. Inferred defect: Work year exported as Int and read as a string.

Pipeline:
- C4. EMR idle heartbeat in `scripts/emr/scholarchain-step.sh` with an offline test.
- C5. Neptune max NCU and the loader wait bound sized for 100k (P15-1 to P15-8,
  step 21a).
- C6. `run-bounded-pipeline.sh` must refuse a start while an execution is RUNNING.
- C7. "A failed step leaves the cluster running": confirm before fixing; not reproduced
  in step 15.

Security and IAM:
- C8. The role can create public hosted zones of any name, and the budget deny does not
  cover `CreateHostedZone`; health-check access is broad. Both accepted for now, to be
  tightened.
- C9. The deployment role cannot plan foundation
  (`iam:GetRole` on AWSServiceRoleForEMRCleanup).

Other:
- C10. Unrepaired review MINORs: `review-repair.md`, `review-repair-3.md`,
  `review-repair-4.md`, and F3 to F5 in `review-repair-5.md`. The F2 repair was not
  re-reviewed.
- C11. Round 3 limits: a TLS stall is not retried; any 4xx on the loader status poll
  ends the step although the load may still run.
- C12. Evidence index and idempotency are in memory, so smoke checks 4b and 4c can fail
  above 1 task.
- C13. Observability, alarms, smoke test, release record and evidence archive are all
  still owed.

## Report fields

FILES CREATED (closing session): `agent-report.md`, `versions.md`.
FILES MODIFIED (closing session): `run-log.md`.
COMMANDS RUN (closing session): reads of the saved evidence and build files, git status,
diff and log, tool version commands, and a pattern scan of this folder.
TEST RESULTS: none run at close. Last recorded: step 22a, `scripts/check.sh` 8 of 8
gates including `sbt check`, 0 failed, 1 ignored (agent-observed; not rerun after the
F2 documentation repair).
VALIDATION RESULTS: the gate table above.
ASSUMPTIONS: human-reported items are marked and were not verified.
RISKS: hourly billing continues; the AWS state was not re-read at close; `STATUS.md`,
`PROJECT_MEMORY.md`, `MODULE.md` files and the limitations notes are stale and do not
yet hold the carried items (documentation-engineer).
MANUAL ACTION REQUIRED: add the `human-gate.md` notes; commit the evidence; write
`commit.txt`; decide today between Phase 15 and `scripts/cleanup.sh`.
BLOCKED-ON OWNER: none (closed by decision).
BLOCKED-ON EVIDENCE: none.
NEXT GATE: the human's Phase 14 notes and evidence commit.
