# Phase 14 run log

HEAD at phase start: `8e62b2a7c3521d9deffbd4671410046e39a3ed5e`. It must not move until every
apply is done.

Tasks, in order: for each stack (foundation, data, compute, app, observability) plan, human
approval, apply, verify. Then smoke test, deployment report, archive, one code-reviewer check.

Checkpoint note: `STATUS.md` is not edited until every apply is done, because any change
outside `docs/agent-runs/phase-14/` (and new files under `releases/`) makes the tree dirty
and `deploy.sh` refuses. This file is the checkpoint until then.

Orchestrator model: Sonnet 5.5 (below the high tier in `.agents/models.json`).

| Step | Agent | Harness | Model and effort | Start / end | Report | STATUS |
|---|---|---|---|---|---|---|
| 01 | deploy-engineer (foundation plan) | claude-code | opus, high | 2026-11-27 | step-01-deploy-engineer-report.md | BLOCKED-ON human: TF_VAR inputs and AWS session not set |
| 02 | deploy-engineer (foundation plan, rerun) | claude-code | opus, high | 2026-11-27 | step-02-deploy-engineer-report.md | COMPLETE: READY-FOR-APPROVAL foundation, plan 75ca42dbf92b68c6ddfd00ef5b5989c75b02484a4cb8204bfb3bf1ab313d51a6 |
| 03 | deploy-engineer (verify foundation, data plan) | claude-code | opus, high | 2026-11-27 | step-03-deploy-engineer-report.md | BLOCKED-ON human: Terraform cannot load the AWS profile chain; foundation verified |

Step 02 session: resumed in a fresh orchestrator session (Sonnet 5.5). `TF_VAR_owner`,
`TF_VAR_budget_alert_email`, `TF_VAR_state_bucket_name` and `AWS_PROFILE` are set (names
checked only, no values read).
| 04 | deploy-engineer (data plan, window on) | claude-code | opus, high | 2026-11-27 | step-04-deploy-engineer-report.md | COMPLETE: READY-FOR-APPROVAL data (window on), plan 518f738c01b523ceb92f7b40aa69f5d13eddfe9764215bdb8ab81f9846bd276c |
| 05 | deploy-engineer (verify data, compute plan) | claude-code | opus, high | 2026-11-27 | step-05-deploy-engineer-report.md | COMPLETE: data verified; READY-FOR-APPROVAL compute, plan 20900f402db746a467dc6c5e3ceff25dc4208eb57edf5b9beb7318df42af9efc |
| 06 | deploy-engineer (verify compute, smoke-data path, app plan) | claude-code | opus, high | 2026-11-27 | step-06-deploy-engineer-report.md | COMPLETE: compute verified; smoke data LOADABLE WITH conditions; app plan 1889bdaec61e98f71310d2d3300a56cb2b339c74d55c54931ae7b5cb3353b1e7 made, not recommended for apply (no serving manifest) |
| 07 | deploy-engineer (check pipeline results, app replan) | claude-code | opus, high | 2026-11-27 | step-07-deploy-engineer-report.md | COMPLETE: app plan 0296ceff3a1e395dca31dc764ce46089ef35716e8da917aad609c104c16a39b3 READY-FOR-APPROVAL; smoke query expected to abstain, so the evidence-backed gate item cannot be met |
| 08 | deploy-engineer (read-only inventory of the partial app apply) | claude-code | opus, high | 2026-11-27 | step-08-deploy-engineer-report.md | COMPLETE: 15 resources in app state, Cognito domain tainted, no lock; NAT and EIP billing; Cloud Map namespace unverified. Corrects step 07: `--window off` does NOT park app services |
| 09 | infra-engineer (bounded repair: IAM, token validity, Java 17) | claude-code | opus, high | 2026-11-27 | step-09-infra-engineer-report.md | COMPLETE (resumed run): three repairs made, `sbt check` passed (agent-observed); not committed, planned or applied |

Step 09 resume (fresh orchestrator session, Sonnet 5.5): the first step 09 agent left no
report and no tracked change (HEAD 8e62b2a, `git diff --stat HEAD` empty), so it is restarted
fresh under the same authorization. Human-reported (chat, 2026-11-27, admin credentials): no
Service Discovery namespace and no Route 53 hosted zone exists for dev.scholarchain.internal.
Nothing to delete or import; the next app apply can create it. This closes the UNVERIFIED
Cloud Map item of step 08. Two empty untracked files, `./--model-id` and `./--region`
(0 bytes, 17:32:01), are at the repository root; origin not established; not touched.

Step 09 orchestrator check: HEAD 8e62b2a; changed and new files outside phase-14 are the 9 the
report lists, plus the two stray files; IAM and app diffs read and match the report (script,
check.sh and README diffs not read); `.claude/.last-test-run` 18:18:19 is later than the
source edits. A pattern scan of this directory (12-digit numbers, access key IDs, email
addresses, JWT prefixes) found no match. No code-reviewer check of the repair diff was run.
Next: human commit, then the foundation plan at the new HEAD (compute and app follow).

Step 10 (human decision, chat, 2026-11-27): one fresh code-reviewer check before the commit,
narrowed to the deployment-iam diff, the token-validity change and the Java 17 lookup;
findings only, no repair round unless CRITICAL. This supersedes "No code-reviewer check"
above. Model: sonnet, medium (standard tier). Result: APPROVE, 0 CRITICAL, 0 MAJOR,
3 MINOR, carried unrepaired (`review-repair.md`). The configured EMR release is
`emr-spark-8.0.0`, not 7.x as the human's work order said.

## Partial app apply and repair authorization

Human-reported: the app apply failed partway (`deploy.sh` exit 1, `deploy-app.txt`):
1. AccessDenied `cognito-idp:DescribeUserPoolDomain`
   (`aws_cognito_user_pool_domain.this`, edge.tf:79).
2. InvalidParameterException "Invalid range for token validity"
   (`aws_cognito_user_pool_client.service`, edge.tf:84).
3. AccessDenied `servicediscovery:GetOperation`
   (`aws_service_discovery_private_dns_namespace.this`, main.tf:250).

HUMAN DECISION: ONE bounded repair round in Phase 14, overriding `prompt.md` ("no repair
round") and the earlier "no code change" decision. HEAD will move; the human commits.
First, read-only: list the app resources now in state and which bill by the hour. Repair
scope, nothing more:
- (a) Deployment-role IAM: check every resource type in the app plan, with the waiters and
  reads Terraform makes, against the deployment policies; add all missing actions in one
  change, scoped as tightly as the existing policy style allows (foundation, admin).
- (b) Fix the Cognito client token-validity values or units, from current provider
  documentation.
- (c) The EMR step helper must launch PipelineCli with Java 17 (explicit JAVA_HOME or
  binary path).

Then `sbt check`, a report of changed files and the exact commit command. After the
human's commit: plan only the stacks that need re-applying at the new HEAD (say which and
why; report tainted or replaced app resources), and stop at the first
READY-FOR-APPROVAL. The 25k pipeline is rerun afterwards.

Step 07 findings that qualify the notes below: `load-dynamo` never ran (the NeptuneBulkLoad
catch goes to TerminateAfterFailure), so DynamoDB metrics are not loaded either. No
smoke-test option records "graph not loaded". On carried defect 2: the execution history
shows TerminateAfterFailure ran (22:21:34Z to 22:23:26Z) and the cluster ended
22:22:32Z with reason USER_REQUEST, which does not show whether the human or the state
machine terminated it. Phase 15 should confirm the defect before fixing it.

## Pipeline results (run by the human, human-reported)

- `run-20261127t213754z-8e62b2a` (started 15:37): hadoop-ingest, entity-resolution and
  spark-analytics COMPLETED on EMR; neptune-load FAILED. Root cause from the step stderr:
  `java.lang.UnsupportedClassVersionError`: PipelineCli is compiled for class version 61
  (Java 17), the node's default java supports only 52 (Java 8), and the EMR step helper
  launches it with the default java. The cluster was left WAITING after the failure; the
  human terminated it with administrator credentials. Finish output:
  `pipeline-finish-213754z.txt`.
- SERVING-MANIFEST:
  `s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261127t213754z-8e62b2a/spark/run-manifests/run-241faa7cd30f19a7.json`
- `run-20261127t214149z-8e62b2a` (duplicate start at 15:41): ClusterStartFailed, the
  m6g.xlarge vCPU quota was exceeded because the first run's cluster held it. Finish
  output: `pipeline-finish.txt`.
- No active EMR clusters remain. EC2 On-Demand Standard vCPU quota (L-1216C47A) is 8; the
  human requested an increase to 32 (pending).
- Embedding-model test: EMBED FAILED (all Bedrock invocation is NOT_AUTHORIZED on the
  account).

Human decision: no code change in Phase 14; HEAD stays at 8e62b2a. The app stack is
planned with the serving manifest above and `LLM_ENABLED=false`. The smoke test records
that the graph is not loaded.

Defects carried to Phase 15:
1. The EMR step helper must launch PipelineCli with Java 17.
2. A failed step must still terminate the cluster (the idle policy alone left it
   WAITING).
3. `run-bounded-pipeline.sh` must refuse to start while another execution is RUNNING.

Step 06: the human reports applying compute (deploy.sh exit 0, 2026-11-27T20:47:16Z,
`deploy-compute.txt`) and that Docker is running. Human-reported (chat, 2026-11-27): the
Bedrock test call FAILED with ValidationException "Operation not allowed"; the Anthropic
use-case form says the account is not authorized to submit it; the human opened an AWS
Account-and-billing support case to request access.
- DEVIATION (human decision): the app stack is planned and the services deploy with
  `LLM_ENABLED=false`.
- The human asked for the smoke-data load path to be checked now, in this step.

Step 05: the human reports applying the data stack (deploy.sh exit 0,
`deploy-data.txt`). Human decision (chat, 2026-11-27): the human runs every apply and no
agent runs `deploy.sh`. This changes the `prompt.md` addendum, under which deploy-engineer
applied the four non-foundation stacks.

Step 04 session: fresh orchestrator session (Sonnet 5.5). Human decisions, given in chat
(2026-11-27):
- `AWS_PROFILE` is now `scholarchain-tf` (a `credential_process` wrapper around
  `scholarchain-deploy`). The human's CLI check showed
  `assumed-role/scholarchain-dev-deployment`.
- The data stack is planned with the Neptune window ON.
- DEVIATION: no `scholarchain-readonly` profile will be created. Live read-only checks
  continue with the deployment role, reading no secret values, although
  `docs/agents.md` section 5 calls for a view-only profile.
- The owner tag value (a person's name) stays in the evidence.

## Resume

Foundation applied by the human (2026-11-27T18:47:59Z) and verified in step 03. A second,
stale-plan deploy.sh run changed nothing (human-reported, no saved output). The step 03
data plan failed at terraform init; step 04 replanned it with the window on. Data applied
(2026-11-27T20:07:21Z, deployment role) and verified in step 05. Compute applied
(2026-11-27T20:47:16Z) and verified in step 06. Neptune and 2 interface endpoints are
billing. The pipeline ran (see "Pipeline results"); step 07 replanned app with the serving
manifest (plan 0296ceff…, which supersedes 1889bdae…). Waiting on the human (no polling):
whether to apply it although the smoke query is expected to abstain
(`step-07-deploy-engineer-report.md`). App and observability are not applied.
HEAD stays `8e62b2a7c3521d9deffbd4671410046e39a3ed5e`. No active EMR cluster at step 07.
Nothing half done.
