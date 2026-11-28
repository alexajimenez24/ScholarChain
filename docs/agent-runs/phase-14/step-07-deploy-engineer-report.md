HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. App plan 0296ceff… is READY-FOR-APPROVAL, but the Phase 14 smoke gate cannot pass on this data: the answer will abstain. No apply, deploy.sh, rollback.sh, pipeline, image build, Bedrock call or AWS write was run.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 07: (1) check the pipeline results read-only, (2) replan app with the serving manifest and LLM_ENABLED=false, (3) trace what happens with the graph not loaded.
FILES CREATED: /home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-app-2.txt (written by plan.sh). Outside the repo: plan.sh overwrote ~/.scholarchain/plans/dev/app.tfplan and its .meta, so plan 1889… is gone. Console copy: /tmp/claude-1000/-home-ajcreator-scholarchain/db3ace5f-b4a1-43dd-a4f8-a1a3f4863b90/scratchpad/plan-app-2-console.txt. Read-only copies of the run manifest and the neptune/dynamodb load manifests are in /run/user/1000/aws-api-mcp/workdir/.
FILES MODIFIED: none. No release record was written.
COMMANDS RUN: git rev-parse and status, before and after (HEAD 8e62b2a7…, only `?? docs/agent-runs/phase-14/`). grep leak scans. python3 -I summaries of target/pipeline-evidence/*. `timeout 15m bash scripts/plan.sh --env dev --stack app --window on --serving-manifest <uri> --text-out docs/agent-runs/phase-14/plan-app-2.txt` (exit 0). sha256sum. `terraform show -json` of the saved plan (variables and resource types only). aws-api MCP calls with `--profile scholarchain-deploy`: sts, emr list-clusters and list-steps, stepfunctions list-executions, s3api list-objects-v2 and get-object, dynamodb describe-table, ec2 describe-instances/volumes/nat-gateways/addresses, budgets describe-budget and its actions. Denied, no workaround tried: emr DescribeCluster (ListBootstrapActions), s3 head-object, cloudwatch DescribeAlarms, budgets DescribeBudgets, ecs ListClusters, rds/neptune Describe*.
TEST RESULTS: sbt check was not rerun (no source change). It last passed at this HEAD: 1139 passed.
VALIDATION RESULTS:
- (1) Leak scan: the 3 pipeline files have no keys or tokens, and `<account-id>` appears twice in each. One 12-digit match, pipeline-start.txt line 52, is inside the artifacts bucket's random hex suffix. I compared it with the account ID and it is not the account ID.
- (1) Live state: 0 active EMR clusters, 0 RUNNING executions, 0 EC2 instances, 0 EBS volumes, 0 NAT gateways, 0 EIPs.
- (1) Runs:
  - run-213754z: hadoop-ingest, entity-resolution and spark-analytics COMPLETED. neptune-load FAILED after 4 s.
  - The cluster's steps list has no load-dynamo step. By pipeline.tf:110 and 263, NeptuneBulkLoad's Catch goes to TerminateAfterFailure, so load-dynamo never ran.
  - The neptune-load/ prefix holds 0 objects. researcher-metric table: ACTIVE, ItemCount 0 (this count lags about 6 h).
  - run-214149z: ClusterStartFailed on the vCPU quota, NormalizedInstanceHours 0.
- (1) Defect 2 may be wrong. The history shows TerminateAfterFailure started at 22:21:34Z and its terminate succeeded at 22:23:26Z. The cluster ended at 22:22:32Z with reason USER_REQUEST, and that code does not say whether the human or the state machine terminated it. The cluster sat WAITING for about 1 to 2 min after the step failed.
- (1) Manifest and export: the run manifest exists (2282 B, SSE). Everything ServingData reads (ServingData.scala:63-131) exists under .../spark/spark/snapshot=2026-11-24/run_id=run-241faa7cd30f19a7/:
  - load-manifests/neptune.json and dynamodb.json;
  - jsonl graph-nodes for Researcher, Topic and Institution: 88,614 rows, about 40 MB;
  - jsonl researcher-metrics for 4 windows: 167,600 rows, about 145 MB.
- (1) Cost (estimate, Phase 12 price of $0.193 per node-hour): main cluster 44.6 min with NIH 24 (3 m6g.xlarge nodes), about $0.43. Failed cluster about $0.03 at most. Total about $0.46.
- (1) Budget: actual spend $0.0, last updated 21:44Z (it lags). The $20 budget action is in STANDBY.
- (2) Plan: commit 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, us-east-2, env dev, window on, dirty=false, caller is the deployment role.
  - PLAN-SHA256 0296ceff3a1e395dca31dc764ce46089ef35716e8da917aad609c104c16a39b3. I re-hashed the file and it matches the meta.
  - Counts: add=62, change=0, destroy=0, replace=0, stateful-destroy=0.
  - IAM: 1 change, aws_iam_role_policy.execution (create). guard-changes=1 is that same policy. No synthesis grant is created.
  - Variables in the saved plan: llm_enabled=False, serving_run_manifest_uri = the URI above, park_services=False, image_tag = HEAD.
  - High-cost resources: 3 Fargate services (0.5 vCPU / 1 GB each, desired 1, scaling 1 to 3), NAT gateway with EIP, Cognito, HTTP API with VPC link, Cloud Map, 21 SSM parameters.
  - Leak scan of plan-app-2.txt: 0 twelve-digit numbers, 0 keys, `<account-id>` 10 times. Sensitive values are masked (lines 559, 826, 853).
- (2) Hourly cost (not re-read; step-06 values from the Phase 12 price files of 2026-11-26, https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/current/us-east-2/index.csv and the AmazonVPC file):
  - App about $0.124/h.
  - Running total with Neptune ($0.161 to $0.402) and the endpoints ($0.02): about $0.31 to $0.55/h.
  - One-time: NAT data for the image pulls, about $0.08.
- (3) Startup and readiness (read in code, not run):
  - query-service is live at once. /healthz is the only ECS container check (ecs-service/main.tf:159-168).
  - The data loads in the background (QueryServiceMain.scala:123-146). /readyz answers 503 until it finishes, and stays 503 if it fails.
  - Risk: about 185 MB of JSON goes into a 768 MiB heap (Dockerfile:24, MaxRAMPercentage=75 of 1024 MiB) with ExitOnOutOfMemoryError. My inference is that an out-of-memory crash is plausible. It has never been measured.
  - graph-service is ready if Neptune answers a read of an ID that does not exist (GraphServiceMain.scala:43). An empty graph still answers.
- (3) What deploy.sh does:
  - It applies, checks the SSM revision, then runs `ecs wait services-stable` (deploy.sh:238). That waiter gives up after its own 40 × 15 s.
  - It checks the image tags and digests, then prints the RELEASE lines.
  - It runs no smoke test and no rollback. A waiter failure ends it at line 239.
  - A service can reach stable before a late out-of-memory crash, so exit 0 does not prove readiness.
- (3) Smoke test, step by step (it stops at the first failure):
  - Steps 1 to 3 (revision, health, edge 401, /healthz 404) should pass.
  - Step 4a: the plan is DIRECT_COAUTHORS only (Plan.scala:220-228). The directory resolves the name from S3. Metrics come from the empty DynamoDB cache (Agents.scala:537-541). Coauthors come from the empty Neptune (Agents.scala:706-713). Bedrock fails, which is not fatal.
  - With no deterministic evidence the answer abstains (Evidence.scala:356-360). Expected line: `==> [smoke-test] FAILED step=query: the answer abstained (no deterministic graph or metric evidence was found for the question in window <default window>); is "<name>" in the served run?`
  - If the data is not loaded yet, or the task ran out of memory, the line is instead the 503 message (smoke-test.sh:188). If Neptune refuses the query, it is `answered 502 (dependency_failed)` (line 189).
  - Steps 4b to 4e do not run. If reached, the graph route would answer 404.
- (3) No evidence-backed answer is possible from the Spark export alone. A ranking question would fail with 502 "no metrics row for ranked …" (Agents.scala:568-585).
- (3) No option records "graph not loaded". The only one, `--unauthenticated-only`, prints PASS-UNAUTHENTICATED-ONLY for steps 1 to 3. The record has to go in the report and the release record.
- (3) Gate items:
  - digests match the commit: met (deploy.sh checks it);
  - services healthy: likely;
  - ready: query-service is uncertain (memory), graph-service likely;
  - evidence-backed smoke query: NOT met;
  - no critical alarm active: met only trivially, because observability is not applied and no alarms exist;
  - report archived: met.
- (3) Rollback with no earlier release: law 3 says capture evidence, then rollback.sh. But ECR holds only HEAD images, so `rollback.sh --to-commit <earlier>` refuses with "<repo> has no image tagged <sha>" (rollback.sh:88-89) and changes nothing. No documented policy covers a first release. I would capture evidence, report FAILED, and you decide.
- (3) Alarms, once observability is applied: thresholds are 5 or more per 5 min (api-5xx, services-server-errors, bedrock-errors), with missing data treated as not breaching. One smoke run makes 1 to 2 errors, so I do not expect an alarm. pipeline-failed only looks at the latest 5-minute period.
- (3) Loading Neptune or DynamoDB another way: I found no documented, source-controlled path that avoids the Java defect (scripts/emr/scholarchain-step.sh:261 launches the loaders with the default `java`).
ASSUMPTIONS: Prices are not re-read (pricing access is denied to the role). The code trace is reading, not running. The default query window was not checked.
RISKS:
- The query task may run out of memory while loading (unmeasured). Each smoke query writes one evidence bundle to DynamoDB (the API's own write).
- Deploying adds about $0.124/h for the app. Already running: Neptune and 2 endpoints.
- To stop the app's cost after Phase 14: plan app with `--window off` (parks the services), then sign and apply it. I have not run this.
- Not done: no apply, token, smoke test, memory reading or release record.
MANUAL ACTION REQUIRED:
1. Only if you accept a smoke gate that cannot pass: append `APPROVED-PLAN-SHA256: 0296ceff3a1e395dca31dc764ce46089ef35716e8da917aad609c104c16a39b3` to human-gate.md. Keep exactly one COST-ESTIMATE-USD and one BUDGET-REMAINING-USD line.
2. Start Docker, close other JVMs, then from the repo root with AWS_PROFILE=scholarchain-tf: `timeout 120m bash scripts/deploy.sh --env dev --stack app --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-app.txt`
3. Get the smoke token as described in step-06 report line 55. Before the smoke test, wait for the query-service log line "serving run run-241faa7cd30f19a7".
4. Deviations to record: LLM_ENABLED=false (Bedrock not authorized); graph and metrics not loaded (neptune-load failed and load-dynamo never ran), so the smoke query will abstain.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Your decision on plan 0296ceff… (apply knowing the smoke gate cannot pass, or wait for the Phase 15 Java fix and a new pipeline run). The github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
