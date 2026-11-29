HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. READY-FOR-APPROVAL for the app stack. PLAN-SHA256 `03d65c8daac467bf461b90b984454001a9255e4045ea7e1a0be5d92153c75df5`, commit bc4d6715ed213e57c85ceef9a86a52f66310a2b1, dev, us-east-2. Nothing found that makes it NOT-READY. No deploy.sh, apply, smoke test, pipeline, docker push or AWS write was run.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 21c. App plan only, with the run-8e24fa699faa456f manifest and LLM_ENABLED=false; verify the plan, check deploy.sh's failure behaviour, live read-only checks, cost, leak scan, apply command.
FILES CREATED: docs/agent-runs/phase-14/plan-app-4.txt (1396 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/app.tfplan and .meta (the old, unsigned 1a5cc44 plan is gone). Scratch files in the session scratchpad.
FILES MODIFIED: none. No release record.
COMMANDS RUN (all observed, all AWS_PROFILE=scholarchain-tf):
- git rev-parse HEAD; git status --porcelain
- plan.sh --env dev --stack app --window on --serving-manifest <URI> --text-out docs/agent-runs/phase-14/plan-app-4.txt --dry-run (rc 0), then without --dry-run under timeout 15m (rc 0). --window has no effect on app (common.sh:283-289); used to match step 14.
- sha256sum of the plan; terraform show -json piped into python3 -I (JSON never saved)
- diff against plan-app-3.txt; grep leak scans
- Read-only AWS: sts get-caller-identity; emr list-clusters --active; ssm get-parameter and get-parameters-by-path; ec2 describe-nat-gateways, describe-addresses, describe-vpc-endpoints; ecs describe-clusters; ecr describe-images; s3 ls and s3 cp to stdout of the manifest and load manifests
- docker info
- Denied, not worked around: rds DescribeDBClusters and DescribeDBInstances, ecs ListClusters.
TEST RESULTS: none (plan only; no source change).
VALIDATION RESULTS:
- Terraform 1.17.2, deployment-role caller, revision = HEAD, dirty=false; .meta sha256 equals the file hash.
- PLAN-SUMMARY add=48 change=0 destroy=1 replace=1 stateful-destroy=0 iam-changes=0 guard-changes=0.
  - Creates: 3 ECS services, 3 task definitions, 3 scaling targets, 3 scaling policies, 21 SSM parameters, 7 routes, 2 integrations, 1 JWT authorizer, the user pool client, the Cloud Map namespace dev.scholarchain.internal and 2 discovery services.
  - Unchanged: the 14 resources already in state (NAT, EIP, private route, API, VPC link, user pool, cluster, log groups, execution policy).
- Only replacement: aws_cognito_user_pool_domain.this (replace_because_tainted, left by the partial apply; holds no data).
- IAM: no IAM resource changes. Security-relevant creates: the JWT authorizer and the Cognito client (client_credentials, access and id tokens 60 min, refresh 30 days with explicit units).
- Served run and LLM: SSM app/query/serving-run is the run-8e24fa699faa456f URI; var serving_run_manifest_uri matches; main.tf:136 puts it only into query-service's SERVING_RUN_MANIFEST_URI. var llm_enabled=false; main.tf:123 sets LLM_ENABLED from it. Container definitions cannot be shown until after apply (COGNITO_AUDIENCE uses the new client ID), so both values are shown by variables and code, not a rendered task definition.
- Sizes: each task 512 CPU, 1024 MiB, FARGATE; desired 1; autoscaling min 1, max 3, CPU target 60%; circuit breaker on with rollback.
- Difference from plan-app-3: only revision and image-tag values (6493ab9 to bc4d671), the served manifest (run-241faa7cd30f19a7 to run-8e24fa699faa456f) and the SHA-256. Same 48/1 shape.
- Images: the plan pins the tag `<ECR url>:bc4d671…` (main.tf:284), not a digest. ECR holds only :8e62b2a tags, so deploy.sh (lines 169-195) builds with package.sh --images-only (sbt), logs in, tags, pushes and reads each digest before the apply. Docker must be running (it was: server 29.8.0). Digests are checked after the apply (deploy.sh:240-252) and printed as `==> RELEASE image` lines.
- Earlier failures: deployment-iam grants DescribeUserPoolDomain (main.tf:906), servicediscovery GetOperation and GetNamespace (899), Route 53 CreateHostedZone scoped to the project VPC (926) and the target-tracking alarm actions (749-758). Foundation is applied at bc4d671 (live SSM). The namespace does not exist (human confirmed); the plan creates it. Residual: the replaced domain reuses the prefix scholarchain-dev-c5f71be0 (delete, then create); a brief name conflict is possible, unverified.
- Live: no active EMR cluster. SSM deploy/revision foundation and compute = bc4d671 = HEAD; data = 8e62b2a (not re-applied; app does not check it); app revision parameter does not exist yet. Billing now: NAT (created 2026-11-27T23:15Z), 1 EIP, 2 interface endpoints (EMR, SQS); S3 and DynamoDB gateway endpoints (free). Neptune enabled=true in SSM; capacity unreadable (rds denied); code says 1 to 2.5 NCU (neptune-serverless/main.tf:1, 65-70). ECS cluster scholarchain-dev ACTIVE, 0 services, 0 tasks.
- Query-service memory, measured: ServingData.scala:63-94 loads graph-nodes Researcher 38.04 MB, Institution 1.83 MB, Topic 0.55 MB and researcher-metrics for 4 windows: 70.48, 26.04, 14.97, 33.53 MB; about 185.4 MB of JSON lines and 256,214 rows; largest object 70.48 MB. Heap 75% of 1024 MiB, about 768 MiB (Dockerfile:23-25, ExitOnOutOfMemoryError).
- Query-service memory, inference (not measured): each object is read whole as a String then decoded, and every row stays in memory; a peak of about 0.4-0.7 GiB is plausible, tight against 768 MiB; an out-of-memory crash is a real possibility. That would end in a restart loop, then the circuit breaker, then deploy.sh failing at services-stable.
- deploy.sh on failure: it does not run smoke-test.sh. It arms no exit guard (sc_guard_arm only in run-bounded-pipeline.sh:217, 313 and run-experiment.sh:190); its only EXIT trap removes its temp directory (deploy.sh:142). Any failure is sc_die, exit 1 (common.sh:38-41): no rollback, scaling or release record; RELEASE lines print only on success (deploy.sh:257-263); the script never writes into releases/. smoke-test.sh changes no infrastructure (lines 2-3); its only trap removes temp files (line 132); it exits 1 at line 191 if the answer abstains; its only writes are the API's own records (evidence bundle in DynamoDB, idempotency). rollback.sh runs only if invoked, and would refuse here: no earlier ACTIVE task definition runs an older image (rollback.sh:14-17). So the apply and smoke test trigger no automatic destructive or rollback action; services keep running until scaled to zero.
- Cost (Phase 12 price files read 2026-11-26, not rechecked; Neptune NCU use not measured; Route 53 price from memory): billing now NAT $0.045/h, EIP $0.005/h, endpoints $0.02/h, Neptune $0.161-0.402/h, about $0.231-0.472/h. This apply adds about $0.074/h (3 tasks): $0.305-0.546/h. One-off: NAT data for image pulls at most about $0.08; the Route 53 private zone $0.50/month (from memory). A 1-hour smoke window adds about $0.15, plus the $0.50 zone charge if it lives over 12 hours. Gate (Read tool): COST-ESTIMATE-USD 13.43, BUDGET-REMAINING-USD 21.50; 13.43 <= 21.50 <= 25 passes.
- Leak scan of plan-app-4.txt: no account ID (exact-match count 0; `<account-id>` 12 times). Two 12-digit runs: a route-table ID suffix (line 89) and a Cognito domain version (line 305), not the account. 0 access key IDs, emails, JWT prefixes or signed-URL parameters; client_secret and 22 values show as "(sensitive value)". The owner tag is on 33 lines with one value that looks like a person's name; kept under the step 04 decision.

ASSUMPTIONS: earlier price figures still hold; the memory peak is inferred from code and file sizes; Neptune capacity from code; the pending-change list matches the saved plan.
RISKS:
- The smoke test is expected to FAIL at smoke-test.sh:191 (step 21b), so the evidence-backed gate item will not be met.
- Query-service may run out of memory. If the deploy fails that way, ECS may keep retrying tasks while desired stays 1 (unverified). Scale to zero as below.
- Do not re-run plan.sh --stack app before the apply (it overwrites app.tfplan). HEAD and the tree must not move.
- Evidence index and idempotency store are in memory, so smoke checks 4b and 4c can fail if autoscaling adds tasks.
- State left: 15 app resources in state with the domain still tainted; billing about $0.231-0.472/h; nothing created by this step.
- Not run: any apply, deploy, smoke test, pipeline or scale action. No release record yet.
MANUAL ACTION REQUIRED:
1. Add the gate line APPROVED-PLAN-SHA256: 03d65c8daac467bf461b90b984454001a9255e4045ea7e1a0be5d92153c75df5. Keep the cost and budget lines consistent.
2. Before the apply: Docker running; AWS_PROFILE=scholarchain-tf; tools on PATH (source toolchain/env.sh if needed); no other sbt, terraform or docker process; HEAD unchanged.
3. Dry run: cd /home/ajcreator/scholarchain && AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack app --phase 14 --dry-run
4. Apply: AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack app --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-app-4.txt; echo "exit ${PIPESTATUS[0]}"
5. Scale to zero afterwards: AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --finish run-20261128t195548z-bc4d671 2>&1 | tee docs/agent-runs/phase-14/pipeline-finish-5.txt; echo "exit ${PIPESTATUS[0]}" (no --keep-services). It sets desired and minimum to 0 and prints DRIFT.
6. Still billing after step 5: NAT and EIP (only an app plan with park_services=true removes them), Neptune (a data window-off plan, a stateful destroy) and the 2 endpoints (a compute window-off plan), about $0.231-0.472/h. Or cleanup.sh, run by the human.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human signs 03d65c8d… and applies. Then the smoke test, the release record (deploy-engineer, new file under releases/), and the scale to zero. The github MCP server failed to connect (400). The aws-api MCP server was not used; it is at end of development: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
