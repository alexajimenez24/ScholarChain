# AWS API calls of the Phase 15 experiment tooling

For infra-engineer's IAM sweep. Region us-east-2, environment `dev`, account sc2.
R = read, W = write. "Deploy" = the deployment role (profile `sc2-deploy`).
"Admin" = the human's `sc2-admin`.
The notes on current grants come from a grep of `infra/modules/deployment-iam/main.tf`.
They are not an IAM evaluation. Check every row against the policy and the Service
Authorization Reference.

## Runners and collectors (`experiments/lib/`)

| IAM action | R/W | Resource | CLI call, caller file | Credentials |
|---|---|---|---|---|
| sts:GetCallerIdentity | R | * | common.Aws.identity (all runners) | Deploy |
| ssm:GetParameter | R | parameter/scholarchain/dev/{data,compute,app}/* | common.Aws.ssm. Names: data/buckets/{curated,graph,logs}, data/dynamodb/{run-ledger,entity-link-cache,query-session,evidence-bundle,artifact-registry,researcher-metric}, compute/pipeline/state-machine-arn, compute/sqs/{embedding-queue-url,embedding-dlq-url,embedding-queue-name,embedding-dlq-name}, app/ecs/cluster-name, app/api/{endpoint,id} | Deploy |
| cloudwatch:GetMetricData | R | * | common.collect_cloudwatch; pipeline_watch.neptune_recent (A B C D F G) | Deploy |
| cloudwatch:DescribeAlarms | R | alarm:scholarchain-dev-* (CLI uses --alarm-name-prefix) | failure_poison (F) | Deploy |
| states:DescribeExecution | R | execution:scholarchain-dev-*:* | pipeline_watch (A B) | Deploy |
| states:GetExecutionHistory | R | same | pipeline_watch (A B) | Deploy |
| elasticmapreduce:ListClusters | R | * | pipeline_watch.pipeline_clusters (A B) | Deploy |
| elasticmapreduce:DescribeCluster | R | cluster/* (project tag) | pipeline_watch.collect_after | Deploy |
| elasticmapreduce:ListInstanceGroups | R | cluster/* | pipeline_watch | Deploy |
| elasticmapreduce:ListInstances | R | cluster/* | pipeline_watch.list_instances. Not seen in the EMR statements | Deploy |
| elasticmapreduce:ListSteps | R | cluster/* | pipeline_watch.collect_after | Deploy |
| elasticmapreduce:GetManagedScalingPolicy | R | cluster/* or * | pipeline_watch.collect_after. Not seen | Deploy |
| s3:ListBucket | R | the curated, graph and logs buckets (scholarchain-dev-*) | `aws s3 cp --recursive`, pipeline_watch.collect_s3 | Deploy |
| s3:GetObject | R | curated runs/*/{hadoop,er}/run-manifests/*, graph runs/*/spark/run-manifests/*, logs emr/*/steps/* | same | Deploy |
| kms:Decrypt | R | only if the plan shows a customer key on those buckets (not checked) | same | Deploy |
| ecs:DescribeServices | R | service/scholarchain-dev/* | common.ecs_sample, collect_ecs_events (C D F G) | Deploy |
| ecs:ListTasks | R | project cluster (condition ecs:cluster) | common.collect_ecs_events (C D F) | Deploy |
| ecs:DescribeTasks | R | task/scholarchain-dev/* | same | Deploy |
| ecs:UpdateService | W | service/scholarchain-dev/{query-service,graph-service,embedding-worker} (desired count only) | common.set_service (C D F G) | Deploy |
| application-autoscaling:RegisterScalableTarget | W | scalable-target/* (namespace ecs); dependent actions per the SAR | common.set_service (C D F G) | Deploy |
| application-autoscaling:DescribeScalingActivities | R | * | common.collect_ecs_events (C D F) | Deploy |
| sqs:GetQueueAttributes | R | scholarchain-dev-embedding-jobs and its -dlq | common.queue_depth (C F G) | Deploy |
| sqs:SendMessage | W | the embedding queue only | failure_poison (F, one message). Not seen on the deployment role | Deploy |
| sqs:ReceiveMessage | W (changes visibility and receive count) | the DLQ only | failure_poison (F). Not seen | Deploy |
| sqs:DeleteMessage | W | the DLQ only | failure_poison (F, its own message only). Not seen | Deploy |
| sqs:ChangeMessageVisibility | W | the DLQ only | failure_poison (F, releases other messages). Not seen | Deploy |

The sqs statements found with SendMessage belong to workload roles, as far as the grep
shows. Setting `min` and `max` through RegisterScalableTarget may need the actions listed
as dependent (for example `iam:CreateServiceLinkedRole`, `cloudwatch:PutMetricAlarm`,
`cloudwatch:DescribeAlarms`).

HTTPS to the API Gateway (`/v1/query`, `/v1/explain`, `/v1/evidence`, `/v1/graph`) uses a
Cognito bearer token and needs no IAM action. `analysis/`, `lib/import_raw.py`,
`lib/pin.py` and experiment E make no AWS call.

## `scripts/run-experiment.sh` itself (with `scripts/lib/common.sh`)

| IAM action | R/W | Resource | When | Credentials |
|---|---|---|---|---|
| sts:GetCallerIdentity | R | * | identity gate and exit guard | Deploy |
| elasticmapreduce:ListClusters | R | * | exit guard, every exit after the gates | Deploy |
| elasticmapreduce:TerminateJobFlows | W | cluster/* | guard code; skipped for the deployment role, which is denied it (do NOT grant) | never as Deploy |
| elasticmapreduce:DescribeCluster | R | cluster/* | only after a terminate | never as Deploy |
| ssm:GetParameter | R | /scholarchain/dev/app/ecs/cluster-name | guard scale to zero | Deploy |
| application-autoscaling:RegisterScalableTarget | W | the three ECS targets | guard scale to zero | Deploy |
| ecs:UpdateService | W | the three services | guard scale to zero | Deploy |

## Commands the human runs around the experiments (`experiments/README.md`)

| IAM action | R/W | Resource | Command | Credentials |
|---|---|---|---|---|
| cognito-idp:DescribeUserPoolClient | R (returns the client secret) | the project user pool | API token | Admin only (do NOT grant to Deploy) |
| ssm:GetParameter | R | app/auth/{user-pool-id,client-id,token-url,scopes} | API token | Admin |
| states:StopExecution | W | execution:scholarchain-dev-*:* | abort step 1 | Admin or Deploy (seen on Deploy) |
| elasticmapreduce:TerminateJobFlows | W | cluster/* | abort step 2 (`--finish`) | Admin |
| rds:StopDBCluster | W | cluster:scholarchain-dev-graph (`aws neptune stop-db-cluster`; Neptune actions use the rds prefix) | abort step 3 | Admin |

`scripts/run-bounded-pipeline.sh` (start, status, finish; used to start A and B) is
Phase 13 tooling that infra-engineer owns. Its calls are in the script, not repeated here:
sts, ssm, s3 put/head/cp/list, states Start/Describe/GetExecutionHistory, and the same
exit guard as above.
