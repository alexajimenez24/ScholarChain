HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. Compute is verified. Smoke data: LOADABLE WITH conditions. App plan is READY-FOR-APPROVAL, but I recommend you do not apply it yet (see NEXT GATE). I ran no apply, deploy.sh, pipeline, push, Bedrock call or AWS write.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 06: (1) verify compute, (2) trace the smoke-data load path, (3) plan app with LLM_ENABLED=false.
FILES CREATED: /home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-app.txt (written by plan.sh). Outside the repo: ~/.scholarchain/plans/dev/app.tfplan and app.tfplan.meta. Console copy: /tmp/claude-1000/-home-ajcreator-scholarchain/db3ace5f-b4a1-43dd-a4f8-a1a3f4863b90/scratchpad/plan-app-console.txt
FILES MODIFIED: none. No release file was written.
COMMANDS RUN:
- git rev-parse and status, before and after: HEAD 8e62b2a7…, only `?? docs/agent-runs/phase-14/` untracked. releases/ holds only .gitkeep.
- grep scans of deploy-compute.txt and plan-app.txt.
- sha256sum and stat on the snapshot files.
- `timeout 15m bash scripts/plan.sh --env dev --stack app --window on --text-out docs/agent-runs/phase-14/plan-app.txt`: exit 0.
- `terraform show -json` of the saved plan, reading only the variables.
- aws-api MCP, `--profile scholarchain-deploy`, read-only: sts, ecr (named repos, list-images), sqs, stepfunctions (describe, list-executions), emr list-clusters, ec2 describe-vpc-endpoints, ssm, budgets (named budget), s3api list-objects-v2.
- These calls were denied to the role (no workaround attempted): wildcard ecr DescribeRepositories, states ListStateMachines, ecs ListClusters, account-wide budgets, pricing GetProducts, dynamodb Scan.
TEST RESULTS: sbt check not rerun. It last passed at this HEAD in step 01 (1139 passed).
VALIDATION RESULTS (1, compute):
- deploy-compute.txt: tree clean at 8e62b2a (line 4). Gate: commit and env match, cost 13.43, remaining 25.00, 3 approved plans (line 6). Plan 20900f40… matched the gate (line 8) and was re-checked just before the apply (line 26). Caller: deployment role (lines 10-11). "43 added, 0 changed, 0 destroyed" (line 140). Landed revision OK (line 178). Applied at 2026-11-27T20:47:16Z (line 184).
- Scan of deploy-compute.txt: 0 error, warning or fail lines. Leaks: none (0 twelve-digit numbers, 0 keys); `<account-id>` appears 12 times.
- Live: 3 ECR repos, all IMMUTABLE, scan on push, AES256, 0 images each. jobs queue and DLQ: SSE on, 0 messages each, maxReceiveCount 5, redrive-allow byQueue. State machine ACTIVE STANDARD, 0 RUNNING executions. 0 active EMR clusters. Interface endpoints emr-service-cell01 and sqs: available, private DNS on, 1 subnet each. SSM compute revision = 8e62b2a (Version 1), all 23 parameters are String. Budget: $25 ANNUALLY, spend $0.0. Budget action: APPLY_IAM_POLICY, AUTOMATIC, STANDBY, $20 ABSOLUTE_VALUE.
VALIDATION RESULTS (2, smoke data). "Code" means I read it; nothing below was run against AWS.
- What the smoke query needs (scripts/smoke-test.sh:186-196):
  - a served run (QueryServiceMain.scala:123-146). Without SERVING_RUN_MANIFEST_URI the service answers 503 and the smoke test fails at 4a (smoke-test.sh:188).
  - the Spark export on S3 (ServingData), DynamoDB researcher metrics (load-dynamo), and Neptune bulk-loaded. The resolve and coauthor stages query Neptune (Agents.scala:390-398, 706-716).
  - The evidence bundle in DynamoDB is written by the query service itself.
  - Live: the graph bucket's runs/ prefix and the raw bucket hold 0 objects, so nothing is loaded yet.
- Bedrock (code):
  - LLM off uses the deterministic synthesizer (QueryServiceMain.scala:49).
  - Loading makes no Bedrock call: ER runs with `--adjudicator off` (pipeline.tf:221), and enqueue is skipped when embedUnits is "0" (pipeline.tf:267-272).
  - At query time, semantic retrieval embeds with amazon.titan-embed-text-v2:0 (SSM) (QueryServiceMain.scala:71-75). A failure there is not fatal: `sem =` is bound outside the for-chain and leaves only a fixed note (Evidence.scala:321-350, 480-482).
  - So a Bedrock refusal blocks neither the load nor an evidence-backed answer. Inferred, not checked: whether this account may call Titan.
- Load path:
  - Script: scripts/run-bounded-pipeline.sh start, then --status, then --finish. Steps: Hadoop, ER, Spark, neptune-load, load-dynamo on a transient EMR cluster. finish prints `==> SERVING-MANIFEST`. Then plan.sh app `--serving-manifest`.
  - Input: datasets/samples/local/2026-11-24-25k (git-ignored, dataset-engineer). I verified all 4 files against retrieval.json (sha256 and bytes match), 104 MB in total. It is a 25k-work sample, not the 100k one.
  - Needs: foundation, data and compute applied, window on (all verified). The app stack is not needed. sbt builds the jars (package.sh --jars-only); Docker is not needed.
  - IAM: the deployment role, per design. UNVERIFIED (Phase 13 step-03): S3 put --if-none-match under that role, the IMDSv2 helper on EMR, the Neptune load from EMR, and the state machine JSON.
- Condition (read common.sh:611-620, inferred): before the app stack exists, the exit guard's ECS scale-down fails reading app/ecs/cluster-name and turns a successful start or finish into exit 1. Passing `--keep-services` skips that read.
- MAJOR-1 workaround: no outer timeout and no second Ctrl-C. MINOR-1 does not apply while no services exist.
- Duration and cost (Phase 12 prices, inferred): sbt jars up to 45 min (typically about 10). Execution about 1 to 2 h, capped by the 4 h state machine timeout. Nodes are m6g.xlarge at $0.193 per node-hour: typical 3 nodes × 1.5 h ≈ $0.87; maximum 4 × 4.5 h ≈ $3.47. Both fit inside the signed $13.43.
VALIDATION RESULTS (3, app plan):
- Commit 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, us-east-2, env dev, window on, dirty=false. Caller: deployment role.
- PLAN-SHA256 1889bdaec61e98f71310d2d3300a56cb2b339c74d55c54931ae7b5cb3353b1e7 (I re-hashed the file and it matches the meta).
- Counts: add=62, change=0, destroy=0, replace=0, stateful-destroy=0. 1 IAM change: aws_iam_role_policy.execution (create). No synthesis or Bedrock grant (main.tf:201, count 0).
- LLM_ENABLED=false:
  - The plan text cannot show it: container_definitions are "(known after apply)" (plan-app.txt:1473).
  - The saved plan's variables show llm_enabled=False and serving_run_manifest_uri=''.
  - Source: app.json "llm_enabled": false, and main.tf:123 maps it to LLM_ENABLED. serving-run is published as "none" (main.tf:321).
  - plan.sh warned: "no --serving-manifest; query-service … answers 503" (console line 7).
- Resources: 3 Fargate services (x86_64, 0.5 vCPU / 1 GB each, desired 1, scaling 1 to 3; tasks start billing at apply). 1 NAT gateway with an EIP and the default route. Cognito Lite pool, domain and client-credentials client. HTTP API with a JWT authorizer and 7 routes, plus a VPC link. Cloud Map. 4 log groups. 21 SSM parameters.
- Images: deploy.sh builds them before the apply (deploy.sh:169-195): package.sh --images-only (one assembly run under timeout 45m, then 3 image builds under timeout 20m each). It tags each image with the full SHA and pushes it (about 600 MB each), then reads the digests. The plan itself does not need the images; the apply and the stability wait do. You need Docker running and about 2 GB of disk (872 GB free). WSL has 4.9 GB with 3.0 GB available, so close other JVMs.
- deploy.sh accepts this plan as the deployment role (`sc_require_deployment_role`, app is not foundation).
- Leak scan of plan-app.txt: 0 twelve-digit numbers, 0 keys. client_secret shows as "(sensitive value)" (line 559). `<account-id>` appears 10 times.
- Cost (Phase 12 price files read 2026-11-26, not re-read; the role is denied pricing:GetProducts): https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/current/us-east-2/index.csv and the AmazonVPC file. App ≈ $0.124/h (3 tasks $0.074 + NAT $0.050), plus Cognito M2M at $0.00225 per token. Running total ≈ $0.305 to $0.546/h, plus $0.58 to $0.77/h while EMR runs.
- Token (code): the smoke test uses an OAuth2 client-credentials token (edge.tf:84-91, smoke-test.sh:31-35). No Cognito test user exists or is needed, which contradicts prompt.md line 56. After the app apply, you (with admin credentials) read auth/client-id, auth/token-url and auth/scopes from SSM. You read the client secret with `cognito-idp describe-user-pool-client` into a shell variable, pass it to curl on stdin (`--config -`), export SCHOLARCHAIN_SMOKE_TOKEN and unset the secret. Never print or save either.
ASSUMPTIONS: The prices are the Phase 12 values, not re-read. The order I recommend is inferred from reading the code, not run.
RISKS:
- If you apply plan 1889… now, query-service will answer 503 and the smoke test will fail. Law 3 would then require a rollback, and no earlier revision exists. You would also need a second app plan and apply after the pipeline.
- Unmeasured: ServingData memory in the 1024 MiB task.
- Not done: no apply, pipeline run, image build or push, token, smoke test, or Bedrock call.
- Left running: Neptune ($0.161 to $0.402/h) and 2 interface endpoints ($0.02/h).
MANUAL ACTION REQUIRED (you, from the repo root, AWS_PROFILE=scholarchain-tf, HEAD 8e62b2a). The order I recommend:
1. Sign off the pipeline cost (typical about $0.87, maximum about $3.47, inside $13.43). Then run, without an outer timeout:
   `bash scripts/run-bounded-pipeline.sh --env dev --phase 14 --snapshot-dir datasets/samples/local/2026-11-24-25k --embed-units 0 --neptune-load true --keep-services 2>&1 | tee docs/agent-runs/phase-14/pipeline-start.txt`
2. Once, later (one read, not a loop): `bash scripts/run-bounded-pipeline.sh --env dev --status <run label>`
3. After the execution has ended: `bash scripts/run-bounded-pipeline.sh --env dev --finish <run label> --keep-services 2>&1 | tee docs/agent-runs/phase-14/pipeline-finish.txt`. If it prints CLUSTER-STILL-ACTIVE, terminate that cluster with admin credentials.
4. A fresh deploy-engineer runs `timeout 15m bash scripts/plan.sh --env dev --stack app --window on --serving-manifest <SERVING-MANIFEST uri> --text-out docs/agent-runs/phase-14/plan-app-2.txt`. Its new SHA replaces 1889….
5. Sign the new SHA, then run `timeout 120m bash scripts/deploy.sh --env dev --stack app --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-app.txt`. Then get the token as above.
If you still want this plan applied now, the gate line to append is: `APPROVED-PLAN-SHA256: 1889bdaec61e98f71310d2d3300a56cb2b339c74d55c54931ae7b5cb3353b1e7`. Then run the deploy command in step 5.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Your pipeline sign-off (recommended order), or the gate line for plan 1889…. Note: the aws-api MCP server is at end of development; migration guide https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md. The github MCP server failed to connect (400); this step did not need it.
