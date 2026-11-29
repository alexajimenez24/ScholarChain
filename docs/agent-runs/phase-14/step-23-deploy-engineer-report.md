HARNESS: claude-code
MODEL: opus (Opus 5.5), effort high (deploy-engineer, tier high, `.agents/models.json`)

Saved by the orchestrator from the agent's hand-back.

STATUS: COMPLETE. The app plan is READY-FOR-APPROVAL. PLAN-SHA256 `00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0`, commit 69daf658fe54505aa9bc2631301096fca164add9, dev, us-east-2. Nothing makes the plan itself NOT-READY. But there is one new finding the human should weigh before signing (RISKS 1): the deployment role cannot call `ecs:ListTasks` or `ecs:DescribeTasks`. Because of that, the smoke test will now fail at its health step, before it reaches the abstention check. I did not run deploy.sh, any apply, AWS write, docker push, pipeline run, cleanup or commit, and I edited no source.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 23. Plan only the app stack at 69daf65 with the run-8e24fa699faa456f serving manifest and LLM_ENABLED=false. Verify the plan, do live read-only checks, assess the namespace risk, scan for leaks, check cost, and state the apply and scale-to-zero commands. Compute is not planned.
FILES CREATED: docs/agent-runs/phase-14/plan-app-5.txt (1367 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/app.tfplan and app.tfplan.meta, so the old 03d65c8d plan is gone. Scratch files in the session scratchpad: analyze.py, analyze2.py, sim.sh and the plan console log. I deleted the scratch copy of the edge policy.
FILES MODIFIED: none. No release record.

COMMANDS RUN (all observed, all with AWS_PROFILE=scholarchain-tf; the shell aws CLI, not the aws-api MCP):
- git rev-parse HEAD; git status --porcelain; git log and git diff (no source change between bc4d671 and HEAD)
- `LLM_ENABLED=false timeout 2m bash scripts/plan.sh --env dev --stack app --serving-manifest s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261128t195548z-bc4d671/spark/run-manifests/run-8e24fa699faa456f.json --text-out docs/agent-runs/phase-14/plan-app-5.txt --dry-run` (exit 0), then the same command without `--dry-run` under `timeout 15m` (exit 0).
- sha256sum of the plan; the .meta file; `terraform show -json` of the plan piped into `python3 -I` (the JSON was never saved); a diff against plan-app-4.txt; grep leak scans
- `run-bounded-pipeline.sh --env dev --phase 14 --finish run-20261128t195548z-bc4d671 --dry-run` (exit 0, no AWS call)
- Read-only AWS calls: sts get-caller-identity; ssm get-parameter and get-parameters-by-path; iam list-attached-role-policies, get-policy, list-policy-versions, get-policy-version; servicediscovery list-namespaces and list-operations; route53 list-hosted-zones-by-name; ecs describe-clusters, describe-services, describe-task-definition; ecr describe-images; emr list-clusters --active; ec2 describe-nat-gateways, describe-addresses, describe-vpc-endpoints
- docker info; docker image ls
- A local bash simulation in the scratchpad, with no AWS call, of how the deploy.sh:245 and smoke-test.sh:121 construct behaves when the call is denied
- Denied, reported and not worked around: ecs ListServices, ecs ListTasks, rds DescribeDBClusters (Neptune), iam SimulatePrincipalPolicy

TEST RESULTS: none (plan only, no source change).

VALIDATION RESULTS:
- Plan identity: commit = HEAD 69daf658fe54505aa9bc2631301096fca164add9. File hash = .meta sha256 = PLAN-SHA256 line = 00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0. Revision is HEAD, dirty=false, window=off, Terraform v1.17.2, created 2026-11-29T04:53:19Z. Caller: assumed-role/scholarchain-dev-deployment. Region us-east-2, env dev.
- Counts: `PLAN-SUMMARY add=45 change=0 destroy=3 replace=3 stateful-destroy=0 iam-changes=0 guard-changes=0`; Terraform reports "Plan: 45 to add, 0 to change, 3 to destroy."
  - 42 new resources: 3 ECS services, 3 autoscaling targets, 3 scaling policies, 21 SSM parameters, 7 routes, 2 integrations, the Cloud Map namespace dev.scholarchain.internal (vpc-0cfb39bb8f63d532b) and 2 discovery services.
  - 3 replacements: the three task definitions.
- Replacements, all `replace_because_cannot_update` on `container_definitions`, none tainted:
  - The image tag moves from :bc4d671 to :69daf65, and env SCHOLARCHAIN_REVISION moves from bc4d671 to 69daf65.
  - This is because of the new HEAD and image tag. Revision 1 of each family (live, ACTIVE, image :bc4d671, created by the failed apply 4) is deregistered, then revision 2 is registered.
  - No service uses revision 1 (none exist), so this has no effect.
  - The hostPort 8080 -> null difference in query and graph is provider normalization and does not cause the replacement.
- In state and unchanged (no-op, 17): API, stage, VPC link, the JWT authorizer, 4 log groups, the Cognito resource server, user pool, client and domain, the ECS cluster, EIP, NAT, the private default route and the execution role policy.
  - The client, domain and authorizer created by apply 4 are kept as they are. The domain is no longer tainted, and nothing in the plan is tainted.
- Stateful destroys: none. IAM: no IAM resource in the change set. No security-relevant creates beyond the routes, integrations and namespace.
- LLM and serving run, now shown in the rendered task definitions (the client ID is known, so they are no longer "known after apply"):
  - All three services have LLM_ENABLED=false. It comes from `infra/environments/dev/app.json` `llm_enabled: false`; no script reads the shell LLM_ENABLED variable.
  - query-service alone has SERVING_RUN_MANIFEST_URI set to the run-8e24fa699faa456f URI.
  - SSM app/query/serving-run, deploy/image-tag and deploy/revision match. ecs/parked=false and network/nat-enabled=true.
  - Each service has 512 CPU, 1024 MiB, FARGATE, desired 1, autoscaling 1 to 3, circuit breaker with rollback on. No container secrets.
- Difference from plan-app-4 (48 add, 1 replace, 0 destroy -> 45 add, 3 replace, 3 destroy):
  - The client, authorizer and domain (3 resources) are now in state.
  - The 3 task definitions go from "create" to "must be replaced".
  - Revision, image tag and SHA-256 change. Nothing else differs in the resource action list.
- Live SSM revisions: foundation = 69daf65 (= HEAD), compute = bc4d671 (as expected), data = 8e62b2a, app = ParameterNotFound. Neptune enabled = true.
- Live deploy-edge policy (v3 is the default, created 2026-11-29T04:48:58Z):
  - CreatePrivateZoneInProjectVpc: route53:CreateHostedZone on "*" with only `ForAllValues:StringEquals route53:VPCs = VPCId=vpc-0cfb39bb8f63d532b,VPCRegion=us-east-2`. The Null check is gone.
  - CloudMapHealthCheckCleanup: Get, Update and DeleteHealthCheck on healthcheck/*.
  - UpdatePrivateDnsNamespace is in TaggedPoolsAndNamespaces.
  - AssociateOnlyProjectVpc keeps both checks.
- Namespace and zone: list-namespaces returned none, list-operations returned none, and list-hosted-zones-by-name for dev.scholarchain.internal returned none.
- ECS: cluster scholarchain-dev is ACTIVE with 0 services, 0 running and 0 pending tasks. describe-services shows all three names MISSING. ListServices and ListTasks are denied.
- EMR: 0 active clusters.
- Billing now:
  - NAT nat-0fe0d2c035ed4c40b, available since 2026-11-27T23:15Z
  - 1 associated EIP
  - 2 interface endpoints (EMR, SQS) and 2 free gateway endpoints
  - Neptune: SSM says enabled, capacity unreadable (rds denied)
- Docker: server 29.8.0, 0 containers. ECR holds only :8e62b2a and :bc4d671 tags, so deploy.sh will build and push :69daf65 before the apply.
- Compute revision (task 4): neither plan.sh nor deploy.sh checks the compute revision for app. The app stack has no precondition on it, and it reads compute only for `sqs/embedding-queue-url` and `ecr/<svc>/{repository-url,name}`; all six ECR parameters exist (read live), and the plan succeeded reading them. Only a pipeline START refuses when compute differs from HEAD (run-bounded-pipeline.sh:323).
- Namespace fix (task 5): it cannot be tested before the apply.
  - iam:SimulatePrincipalPolicy is denied, and no simulator action is granted anywhere in infra/.
  - Even an allowed simulation would only show that the policy allows a request with no route53:VPCs key. It cannot show what request context Cloud Map's asynchronous CreateHostedZone really sends, which is the inferred root cause.
  - The fix is not proven.
- Leak scan of plan-app-5.txt:
  - The exact account ID appears 0 times; `<account-id>` appears 14 times.
  - One 12-digit run, inside a route-table ID (line 89), is not the account.
  - 0 access key IDs, emails, `eyJ` tokens, signed-URL parameters, client_secret or private keys. 21 values show as "(sensitive value)".
  - The Cognito client ID (a public identifier, already in deploy-app-4.txt) appears 2 times.
  - The owner tag is on 30 lines with 1 distinct value; it is kept under the step-04 human decision.
- Cost (figures from 21c and Phase 12 price files, NOT rechecked; Neptune NCU use not measured; Route 53 price from memory):
  - Now: NAT $0.045/h + EIP $0.005/h + endpoints $0.02/h + Neptune $0.161 to $0.402/h, about $0.231 to $0.472/h.
  - After the apply: about +$0.074/h for 3 tasks, so about $0.305 to $0.546/h, plus $0.50/month for the private zone.
  - Gate (Read tool only): COST-ESTIMATE-USD 13.43 and BUDGET-REMAINING-USD 19.00, so 13.43 <= 19.00 <= 25 passes. APPROVED-COMMIT is 69daf65 and APPROVED-ENVIRONMENT is dev, both matching. The new plan SHA is not in the gate yet.

ASSUMPTIONS:
- The earlier price figures still hold, and Neptune capacity is as the code says.
- The memory risk is inferred, as in 21c.
- The deploy.sh and smoke-test behaviour when ListTasks is denied comes from reading the code plus the local simulation, not from a live run.

RISKS:
1. NEW: `ecs:ListTasks` and `ecs:DescribeTasks` are not granted to the deployment role. They were already denied in step 08, are denied live today (ListTasks), and appear nowhere in infra/modules/deployment-iam/main.tf.
   - deploy.sh:245-252: the denied list-tasks is swallowed by `|| true`, so the task list is empty and the running-task digest check is SKIPPED with no error. deploy.sh can still exit 0 (stderr shows the redacted AccessDenied).
   - What deploy.sh still checks: services-stable, the task-definition image tag = HEAD, and the ECR digests.
   - What it cannot check: running-task digests. Neither deploy.sh nor I can verify them as this role.
   - smoke-test.sh:121-123: the same construct dies with "query-service has no running task" at the health step. It fails there, BEFORE the 401 edge check and the abstention check (line 191).
   - So the earlier expectation (fail at abstention, step 21b) has changed for a run as scholarchain-tf. The abstention failure and the query-service memory risk are unchanged (no service source changed since bc4d671).
   - Options, all the human's: accept it; run smoke-test.sh with credentials that allow those reads (it does not require the deployment role); or an IAM repair through infra-engineer and an admin foundation apply. The human called round 5 the last permissions round.
2. The namespace fix is untested (task 5). If Cloud Map does send route53:VPCs in another format, the apply fails again at the namespace, as in apply 4. In apply 4 no service or SSM parameter was created before that failure, so the same is likely again.
3. `--finish` reads SSM app/ecs/cluster-name, which this apply creates. After a failed apply it reports "could not read the ECS cluster name" and exits 1. That is harmless if, as in apply 4, no services were created.
4. Do not re-run plan.sh --stack app before the apply (it overwrites app.tfplan). HEAD and the tree must not move.
5. Evidence index and idempotency are held in memory, so with autoscaling above 1 task, smoke checks 4b and 4c can fail (carried).
6. STATUS.md is stale: its resume point is still Phase 13 (documentation-engineer).
7. State left: 17 app resources in state (nothing tainted), 3 revision-1 task definitions ACTIVE, about $0.231 to $0.472/h billing. This step created nothing in AWS.

MANUAL ACTION REQUIRED:
1. Sign the plan in the gate: `APPROVED-PLAN-SHA256: 00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0`. Keep the cost and budget lines (they pass). Decide on RISKS 1.
2. Before the apply: Docker running, AWS_PROFILE=scholarchain-tf, no other sbt, terraform or docker process, HEAD unchanged.
3. Dry run: `cd /home/ajcreator/scholarchain && AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack app --phase 14 --dry-run`
4. Apply: `AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack app --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-app-5.txt; echo "exit ${PIPESTATUS[0]}"`
5. Scale to zero, if the apply fails or after testing:
   - Command: `AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --phase 14 --finish run-20261128t195548z-bc4d671 2>&1 | tee docs/agent-runs/phase-14/pipeline-finish-5.txt; echo "exit ${PIPESTATUS[0]}"`
   - No `--keep-services`, and no outer `timeout` (the Phase 13 MAJOR-1 workaround).
   - Its dry run passes at this HEAD. `--phase` is accepted but ignored by finish, and finish has no HEAD or compute check.
   - The deployment role cannot terminate a cluster, but none is active.
   - It rewrites the git-ignored evidence under target/pipeline-evidence/<run>/.
6. Still billing after step 5: NAT, EIP, Neptune and 2 endpoints, about $0.231 to $0.472/h. Removing them needs park_services=true (a commit), window-off plans, or cleanup.sh (human).
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human signs 00d35d0d… and runs the apply. Then come the smoke test (expected to fail as in RISKS 1), the release record (deploy-engineer, a new file under releases/) and the scale to zero.

Note: the github MCP server failed to connect (400, Authorization header badly formatted). The aws-api MCP server was not used; it is at end of development, migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
