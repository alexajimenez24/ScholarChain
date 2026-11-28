HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. The app plan is READY-FOR-APPROVAL: PLAN-SHA256 `1a5cc44bfb65105ab1a4bff0f13be6a80132f2712878f00cfa1cb787b7091fd3`. It serves the OLD manifest, so the agent recommends Option 1 in (b): do not sign this plan, run the pipeline first, then replan app. It ran no deploy.sh, apply, pipeline, smoke test, ECS change or AWS write.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 14: verify the compute apply, plan app at 6493ab9 (dev, us-east-2, LLM_ENABLED=false), give the order for tonight, the hazards and the cost.
FILES CREATED: docs/agent-runs/phase-14/plan-app-3.txt (1396 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/app.tfplan and its .meta; the old 0296ceff plan file is gone (already used). A console copy is in the session scratchpad.
FILES MODIFIED: none. No release record was written.
COMMANDS RUN: `git rev-parse HEAD`, `git status --porcelain`. `AWS_PROFILE=scholarchain-tf timeout 5m bash scripts/plan.sh --env dev --stack app --window on --serving-manifest <step-07 URI> --text-out docs/agent-runs/phase-14/plan-app-3.txt --dry-run` (rc 0), then the same under `timeout 15m` without --dry-run (rc 0). `sha256sum`, a read of the .meta, `terraform show -json` of the plan with python3 -I, and greps. aws-api MCP read-only calls (`--profile scholarchain-deploy`) that succeeded: ssm get-parameter (compute revision, emr endpoint-enabled, neptune enabled, emr max-instances) and emr list-clusters --active. Denied, no workaround: stepfunctions ListExecutions, servicequotas Get/ListRequested. app/ecs/cluster-name returned ParameterNotFound (see b).
TEST RESULTS: sbt check was not run (no source change). It last passed in step 09 (agent-observed).
VALIDATION RESULTS:
- (1) Compute: deploy-compute-2.txt shows the deployment-role caller, 0 added, 1 changed, 0 destroyed, revision verify OK, applied-at 02:34:08Z. Live SSM compute deploy/revision is 6493ab9…, Version 2. EMR endpoint on, Neptune enabled, 0 active EMR clusters.
- (2) Plan: commit 6493ab9719ee1856f8c103d5fc777a9d6d783ab2, us-east-2, dev, window=on, dirty=false, deployment-role caller. The file hash equals the .meta sha256.
  - Serving manifest: the run-20261127t213754z-8e62b2a manifest (run-241faa7cd30f19a7.json).
  - PLAN-SUMMARY add=48 change=0 destroy=1 replace=1 stateful-destroy=0 iam-changes=0 guard-changes=0. Matches the expected counts.
  - Only replacement: aws_cognito_user_pool_domain.this (tainted, no data). The 15 resources in state are no-op.
  - Creates: 3 each of ECS service, task definition, scaling target and scaling policy. Also 21 SSM parameters, 7 routes, 2 integrations, 1 authorizer, the user pool client, the Cloud Map namespace and 2 discovery services.
  - IAM: none in the plan. The execution policy is already in state; the synthesis grant has count 0.
  - LLM: var llm_enabled=False (main.tf:123 writes LLM_ENABLED from it). The task container definitions are only known after apply, so "false" is shown by the variable, not by a rendered task definition.
  - Cost-bearing: 3 Fargate tasks (512 CPU / 1024 MiB, desired 1, scaling 1 to 3); the NAT and EIP already exist. Nothing unexpected.
  - Leak scan: 0 keys, `<account-id>` 12 times. The two 12-digit matches are a route-table ID and a Cognito domain version, not the account. The client secret and SSM values are masked.
- Images: deploy.sh runs package.sh --images-only, which builds 3 images with sbt dockerLocalBuild, tags them :6493ab9… (new tags), pushes about 600 MB each and reads the digests. Docker must be running.
- (3a) Services:
  - The exit guard scales all three to 0 on every exit unless --keep-services AND that invocation succeeded (common.sh:613). If app already runs, both start and finish need --keep-services, or the smoke test finds 0 tasks (smoke-test.sh:115).
  - A failed, interrupted or refused start or finish always scales to 0. A finish that succeeds after a FAILED execution still exits 0 and keeps the services (pipeline-finish-213754z.txt).
- (3b) Manifest:
  - query-service reads SERVING_RUN_MANIFEST_URI from its task definition (main.tf:138), so it keeps the old run until app is replanned and re-applied.
  - Metrics whose runId differs from the served graph run are rejected (rag Agents.scala:543). With the old manifest the new run's metrics will not match, so an evidence-backed smoke query needs the new manifest. Inference: the new Spark run ID is expected to differ.
  - The pipeline needs nothing from app; start reads only compute and data SSM. But app/ecs/cluster-name does not exist yet, so a pipeline run before app must use --keep-services. Otherwise the guard prints GUARD-FAILED and exits 1, though the execution still starts.
  - Plan 1a5cc44… is sound to apply (no IAM, no stateful change). It only serves the old run.
  - Options (the human decides):
    1. Pipeline first, then replan app with the new manifest. The replan should be the same 48/1 shape with a new SHA-256 and needs one new APPROVED-PLAN-SHA256 line; the cost lines stay unless revised.
    2. Apply 1a5cc44… now, run the pipeline with --keep-services, then a second app plan and apply to get evidence-backed results.
    3. Apply now and accept that the smoke query abstains or fails.
- Order and commands for Option 1. From the repo root as AWS_PROFILE=scholarchain-tf unless stated. One process at a time, no repeated Ctrl-C.
  1. `AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --phase 14 --snapshot-dir datasets/samples/local/2026-11-24-25k --embed-units 0 --neptune-load true --keep-services --dry-run`, then the same without --dry-run, piped `2>&1 | tee docs/agent-runs/phase-14/pipeline-start-2.txt`. Note the run label.
  2. Check by hand until the execution has ended: `AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --status <label>`
  3. `AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --finish <label> --keep-services 2>&1 | tee docs/agent-runs/phase-14/pipeline-finish-2.txt`. If it prints CLUSTER-STILL-ACTIVE, rerun it with AWS_PROFILE=default (admin), which can terminate the cluster.
  4. Replan app with the new ==> SERVING-MANIFEST: `AWS_PROFILE=scholarchain-tf timeout 15m bash scripts/plan.sh --env dev --stack app --window on --serving-manifest <new URI> --text-out docs/agent-runs/phase-14/plan-app-4.txt`.
  5. The human adds the new APPROVED-PLAN-SHA256 line.
  6. Docker running, then `AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack app --phase 14 --dry-run`, then the same without --dry-run, piped `2>&1 | tee docs/agent-runs/phase-14/deploy-app-2.txt`.
  7. Get the token as in step-06 report line 55. Wait for the query-service log line "serving run <new run ID>". Then `AWS_PROFILE=scholarchain-tf bash scripts/smoke-test.sh --env dev --researcher "<name in the served run>" 2>&1 | tee docs/agent-runs/phase-14/smoke-1.txt`
  8. Scale to zero (approved path, script header line 63): `AWS_PROFILE=scholarchain-tf bash scripts/run-bounded-pipeline.sh --env dev --finish <label>` without --keep-services. It re-archives into target/ (git-ignored), sets each service to desired 0 and minimum 0, and prints DRIFT.
- (3c) Still billing after the services are at 0:
  - NAT $0.045/h and EIP $0.005/h: no approved path at HEAD (step 08). park_services needs an infra-engineer change.
  - Neptune $0.161–0.402/h: a data --window off plan, a STATEFUL-DESTROY that deletes the loaded graph.
  - 2 interface endpoints $0.02/h: a compute --window off plan.
  - Both window-off plans need a plan, a signed SHA-256 line, and APPROVED-COMMIT equal to HEAD. cleanup.sh is human only.
  - Total after the services stop: about $0.231–0.472/h, $5.5–11.3 per day. VPC link, API, Cognito and Cloud Map are about $0/h.
- (3d) Hazards to check by hand:
  - A failed step can leave the cluster WAITING: run `--status`, then finish as admin.
  - A duplicate start is not blocked: start once; if the output is lost, run `--status` before any restart.
  - The 8-vCPU quota is not readable by the role (denied); a second cluster fails to start.
  - MINOR-2: the scaling policies may get AccessDenied. The apply then fails after the services exist, and there is no earlier image to roll back to.
  - The Java 17 paths are unverified on a node; a wrong path fails at neptune-load, after the paid stages.
  - query-service may run out of memory loading about 185 MB of JSON (step 07, unmeasured).
- (4) Cost (Phase 12 price files read 2026-11-26, not re-read; Neptune NCU use not measured; the budget lags):
  - App adds $0.074/h for the tasks. With app up the total is $0.305–0.546/h; EMR adds $0.58–0.77/h while it runs. Pipeline $0.87 typical, $3.47 max. NAT data for image pulls about $0.08.
  - Tonight (about 3 h): about $1.8 typical, $5.1 max.
  - Gate check (common.sh:344): 13.43 ≤ 23.00 ≤ 25, PASSES.
ASSUMPTIONS: The remaining figures are recorded, not re-measured. The run-ID mismatch and the Option 1 replan shape are inferred from code, not run.
RISKS:
- Signing 1a5cc44… and then replanning means two signed app plans. deploy.sh applies whatever app.tfplan is in the plan folder, as long as its hash is signed.
- The human runs smoke-test.sh, which this role normally runs. A release record under releases/ is still owed after the smoke test.
- State left: 15 app resources in state, the domain still tainted, NAT, EIP, Neptune and the endpoints billing.
MANUAL ACTION REQUIRED: choose Option 1, 2 or 3. Only for Option 2 or 3, add `APPROVED-PLAN-SHA256: 1a5cc44bfb65105ab1a4bff0f13be6a80132f2712878f00cfa1cb787b7091fd3`.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human's choice of option and gate line. The github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md . The MCP output showed the account ID unredacted; it is not repeated here.
