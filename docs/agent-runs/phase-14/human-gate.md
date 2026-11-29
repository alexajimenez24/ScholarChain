# Phase 14 human gate

APPROVED-COMMIT: 69daf658fe54505aa9bc2631301096fca164add9
APPROVED-ENVIRONMENT: dev
COST-ESTIMATE-USD: 13.43
BUDGET-REMAINING-USD: 19.00
APPROVED-PLAN-SHA256: 75ca42dbf92b68c6ddfd00ef5b5989c75b02484a4cb8204bfb3bf1ab313d51a6
APPROVED-PLAN-SHA256: 518f738c01b523ceb92f7b40aa69f5d13eddfe9764215bdb8ab81f9846bd276c
APPROVED-PLAN-SHA256: 20900f402db746a467dc6c5e3ceff25dc4208eb57edf5b9beb7318df42af9efc
APPROVED-PLAN-SHA256: 0296ceff3a1e395dca31dc764ce46089ef35716e8da917aad609c104c16a39b3
APPROVED-PLAN-SHA256: bdf909445075edb39a680570662656011094955e5f4348209bf44f62d34d86c5
APPROVED-PLAN-SHA256: a3b8d4b18915c771f778d4675d5b8edd5431d083dbc8e28f4bd3993b7ba2bb93
APPROVED-PLAN-SHA256: 3db1780cb01142ae45fb11f6872af862a68bf2b41f7048e09e48e0574e0d36e6
APPROVED-PLAN-SHA256: 41532a59a3bec24792566399a8b6746adf2e8a41fb188e243ff028de13bed9b5
APPROVED-PLAN-SHA256: 5091c62cb0971adefe674c4047c79df429b8b60909feb413b8ef05f60f73a3d1
APPROVED-PLAN-SHA256: 03d65c8daac467bf461b90b984454001a9255e4045ea7e1a0be5d92153c75df5
APPROVED-PLAN-SHA256: 4724efaca45ab4431f87ef740830775f50ac5f82dd873046846b57a8612c5546
APPROVED-PLAN-SHA256: 00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0

## Phase 14 decision

Phase 14 is closed as a **partial deployment**. Foundation, data and compute are deployed and verified. The data pipeline ran end to end on EMR through the Neptune bulk load. The app stack is applied, but its services did not start, so the smoke test, the memory check and the alarm check were not done. Each unmet item and its cause is recorded below and carried to Phase 15.

## Commits in this phase

| Commit | Change |
|---|---|
| 8e62b2a | Starting point (Phase 13) |
| 6493ab9 | Repair 1: deployment-role waiter permissions (Cognito domain, Cloud Map), Cognito client token validity, EMR step helper runs PipelineCli on Java 17 |
| 48e171a | Repair 3: Neptune loader retries connection-level failures only, with connection diagnostics |
| bc4d671 | Repair 4: Neptune security group egress, tcp 443, to the S3 gateway prefix list |
| 69daf65 | Repair 5: Cloud Map private DNS namespace (Route 53 hosted zone) and health-check permissions |

Repair round 2 found no network gap and changed no code. Each repair passed sbt check and a narrowed code review before I committed it. I moved APPROVED-COMMIT to each new commit and approved each new plan by its SHA-256 (lines above).

## What was applied

- **Foundation:** applied 2026-11-27 18:47 UTC with admin credentials (55 admin changes). Re-applied for repairs 1 and 5 (admin) and for repair 4 (deployment role; no admin changes). A second run of the first apply failed with "Saved plan is stale" because that plan had already been applied; nothing changed.
- **Data:** applied by the deployment role with the Neptune window on: Neptune Serverless (1–2.5 NCU), 6 DynamoDB tables, 6 S3 buckets, 5 S3 Vectors indexes.
- **Compute:** applied by the deployment role, then updated to 6493ab9, 48e171a and bc4d671 for pipeline runs.
- **App:** the first apply at 8e62b2a stopped partway on missing permissions (repairs 1 and 5). The final apply at 69daf65 created every resource, but ECS services did not become stable. All three containers exit 1 with "Unable to access jarfile /opt/scholarchain/app.jar". The image's /opt/scholarchain directory has mode 0644, with no execute bit, and the container runs as uid 10001, so the non-root user cannot enter it. I scaled the services to zero with run-bounded-pipeline.sh --finish.
- **Observability:** not planned or applied, so no alarm check.

## Pipeline runs on EMR (25k snapshot 2026-11-24-25k, --embed-units 0)

| Run | Commit | Result |
|---|---|---|
| run-20261127t213754z | 8e62b2a | Hadoop, entity resolution, Spark COMPLETED. neptune-load failed: UnsupportedClassVersionError (the node's default Java 8). The cluster was left WAITING; I terminated it with admin credentials. |
| run-20261127t214149z | 8e62b2a | Duplicate start by me. Cluster start failed on the EC2 vCPU quota (8) while the first cluster held it. |
| run-20261128t052312z | 6493ab9 | Java 17 fix confirmed. neptune-load: HttpConnectTimeoutException. Security groups, subnets and endpoint were checked and were correct. |
| run-20261128t173716z | 48e171a | Diagnostics showed the connection worked: Neptune returned HTTP 503 "Dependency Timeout". Cause: the Neptune security group had no egress, so the loader could not read S3. |
| run-20261128t195548z | bc4d671 | neptune-load COMPLETED: LOAD_COMPLETED records=8149564 duplicates=0, about 57 minutes at the 2.5 NCU cap. The execution then failed before load-dynamo was added, so the DynamoDB metrics were not loaded. Serving manifest run-8e24fa699faa456f. |

In every run after the first, the cluster terminated itself after the failure. The "failed step leaves the cluster running" defect was not reproduced.

## External limits

- **Bedrock:** every invocation from this account returns ValidationException "Operation not allowed". get-foundation-model-availability shows authorizationStatus NOT_AUTHORIZED for amazon.titan-embed-text-v2 and anthropic.claude-haiku-4-5 in us-east-2. The Anthropic use-case agreement is approved (agreementAvailability AVAILABLE). An AWS support case has been open since 2026-11-27 and is still unassigned. The app is planned with LLM_ENABLED=false.
- **EC2 vCPU quota:** On-Demand Standard (L-1216C47A) was 8; I requested 32, and it was approved.

## Accepted risks and deviations

- The deployment role can create hosted zones without a VPC condition, and can read, update and delete any Route 53 health check (repair 5). cognito-idp:DescribeUserPoolDomain is on `*`; the Cloud Map GetOperation and GetNamespace reads are untagged. All of these are to be tightened in Phase 15 or recorded as limitations.
- I made the foundation plans for repairs 4 and 5 with admin credentials, because the deployment role lacks iam:GetRole on AWSServiceRoleForEMRCleanup.
- No scholarchain-readonly profile was created. Agent live checks used the deployment role and read no secret values. Some read-only diagnostics I ran myself with admin credentials.
- Manual actions: terminating the WAITING cluster j-009143365Q3E0Z7EZNS; confirming that no stray Cloud Map namespace or hosted zone existed; updating BUDGET-REMAINING-USD from the Billing console (month-to-date $2.31 on 2026-11-28, plus a lag allowance).
- The owner tag (my name) stays in the plan and deploy evidence.
- Review minors carried unrepaired: 3 from repair 1, 4 from repair 3, 3 from repair 4, and 3 from repair 5.

## Carried to Phase 15 (first items)

1. Image directory permissions: /opt/scholarchain must be 0755. Add a check that runs each image as uid 10001 and reads the jar before pushing.
2. The state-machine failure after neptune-load; load-dynamo must run, or be resumable, after a long load.
3. Neptune max NCU sized for 100k, and a longer bounded loader wait.
4. Deployment role: ecs:ListTasks and ecs:DescribeTasks for the deploy and smoke checks, and iam:GetRole on the EMR cleanup role.
5. Block duplicate pipeline starts; add a way to park the NAT gateway; add hosted-zone creation to the budget deny.
6. Smoke test, memory check and observability apply with alarm check, on the Phase 15 deployment.

## Cost

Spend stays well within the $25 project budget: the Billing console showed $2.31 month-to-date on 2026-11-28 at 11:27, with charges lagging. While paused, the baseline is Neptune at minimum, the NAT gateway, its IP and two endpoints, about $0.23/h. ECS is at zero and no EMR clusters are active.

## Not done at close

The phase report (agent-report.md) was not reviewed by code-reviewer, and scripts/archive-evidence.sh was not run. Both are carried to Phase 15.
