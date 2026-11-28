HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. The compute plan is READY-FOR-APPROVAL with plan SHA-256 `3db1780cb01142ae45fb11f6872af862a68bf2b41f7048e09e48e0574e0d36e6`, bound to commit 48e171a1cf85c8b710da00cbee71233ebbae9d2e. I applied nothing.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 18. Plan only: compute stack, dev, us-east-2, window on, at HEAD 48e171a. Stop at READY-FOR-APPROVAL.

FILES CREATED: /home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-compute-3.txt (113 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/compute.tfplan and its .meta file. The old plan (a3b8d4b1…) had already been applied.
FILES MODIFIED: none.

COMMANDS RUN (all output observed):
- `git rev-parse HEAD`, `git status --porcelain`, `git diff --stat` and `--name-only 6493ab9..48e171a`. No file under infra/, scripts/, build.sbt or project/ changed. The changed config file `modules/core/.../scholarchain-v1.yaml` is not referenced by infra/ or scripts/.
- `AWS_PROFILE=scholarchain-tf timeout 5m bash scripts/plan.sh --env dev --stack compute --window on --text-out docs/agent-runs/phase-14/plan-compute-3.txt --dry-run`: rc 0, every local check PASS.
- The same command without `--dry-run`, under `timeout 15m`: rc 0.
- `sha256sum` of the plan file, a read of the .meta file, and a read-only `terraform show -json` of the saved plan parsed with python3.
- Diff of the refreshed resource addresses (plan-compute-2 against plan-compute-3), and a leak scan of the new plan text.
- Read-only shell aws calls, all with `AWS_PROFILE=scholarchain-tf`. The caller was assumed-role/scholarchain-dev-deployment for every call.
  - Succeeded: sts get-caller-identity, emr list-clusters --active, ec2 describe-vpc-endpoints, describe-nat-gateways, describe-addresses, ssm get-parameter (neptune/enabled, compute deploy/revision, buckets/artifacts), neptune describe-db-instances for the named instance, ecs describe-clusters, s3 ls of two artifact prefixes.
  - Denied: `neptune describe-db-clusters` (AccessDenied on rds:DescribeDBClusters for cluster:*, as in step 13). I used the named-instance read instead.
- I did not use the aws-api MCP server or the admin profile.

TEST RESULTS: sbt check was not run (no source change by this agent). It passed in step 17b (1172 passed, 0 failed, 1 ignored; agent-observed by storage-engineer).

VALIDATION RESULTS:
- **Binding:**
  - Commit 48e171a1cf85c8b710da00cbee71233ebbae9d2e equals APPROVED-COMMIT, with dirty=false. Only files under docs/agent-runs/phase-14/ are modified (human-gate.md and run-log.md), and they are exempt.
  - The plan metadata: env=dev, stack=compute, window=on, serving_manifest=none, created 2026-11-28T17:30:10Z, Terraform v1.17.2, AWS provider 6.74.0.
  - The `sha256sum` of the plan file equals PLAN-SHA256 and the .meta sha256: 3db1780cb01142ae45fb11f6872af862a68bf2b41f7048e09e48e0574e0d36e6.
- **Plan:** "Plan: 0 to add, 1 to change, 0 to destroy".
  - PLAN-SUMMARY: add=0 change=1 destroy=0 replace=0 stateful-destroy=0 iam-changes=0 guard-changes=0.
  - In the plan JSON, 43 resource_changes are 42 no-op and 1 update. resource_drift is 0.
- **The only change:** `module.published.aws_ssm_parameter.string["deploy/revision"]`, an in-place update. Its only changed attribute is insecure_value, 6493ab9719ee… -> 48e171a1cf85….
  - This has the same shape as plan-compute-2 (8e62b2a -> 6493ab9).
  - The same 43 resources were refreshed in both plans.
  - No destroy or replace, no IAM, security-group, VPC or endpoint change, no Step Functions or EMR change. Neptune is not in this stack and is not touched.
  - Nothing is left unexplained by the new revision.
- **Leak scan of plan-compute-3.txt:** 0 twelve-digit numbers, 0 access key IDs, 0 emails, 0 JWT prefixes. The text has 6 `<account-id>` placeholders. It has no "changed outside", Warning or Error lines.
- **How the new jar reaches S3 and the pipeline (the evidence):**
  - Nothing is built or uploaded at plan time. plan.sh only runs terraform init and plan.
  - deploy.sh does not build or upload anything for compute either. It builds and pushes images only for the app stack (`deploy.sh` lines 34 and 169); for compute it applies the plan and checks SSM deploy/revision == HEAD.
  - The jars are built and uploaded by `scripts/run-bounded-pipeline.sh` start:
    - It first refuses unless SSM compute deploy/revision == HEAD (line 322-323: "deploy compute first").
    - It then runs `scripts/package.sh --jars-only` at HEAD (line 370) and checks each jar's SHA-256 against the package record.
    - It uploads to `s3://<artifacts>/pipeline/<HEAD>/jobs/{hadoop,entity-resolution,spark,loaders}.jar` plus `emr/scholarchain-step.sh` (lines 383-389).
    - It starts the execution with `"revision":"<HEAD>"` (line 397).
  - The state machine resolves the jar paths from the execution input, `States.Format('s3://<artifacts>/pipeline/{}/jobs/%s', $.revision)` (infra/stacks/compute/pipeline.tf:58 and 172), so the rerun loads the 48e171a jars. loaders.jar is the query-service assembly, which carries the storage PipelineCli with the new retries.
  - Live, read-only: the `pipeline/48e171a…/` prefix holds 0 objects today, and `pipeline/6493ab9…/` holds the 4 jars plus the step helper.
  - So the new jars appear only when the human runs the pipeline after this apply. The compute apply itself is what lets the pipeline start (the revision precondition).
- **Live state (deployment role, read-only, 2026-11-28 about 17:30Z):**
  - compute deploy/revision is 6493ab9…, version 2.
  - EMR: 0 active clusters.
  - Interface endpoints emr-service-cell01 and sqs are both available.
  - 1 NAT gateway is available, and 1 associated EIP.
  - Neptune instance scholarchain-dev-graph-1 is available, db.serverless. SSM neptune/enabled=true.
  - ECS cluster scholarchain-dev is ACTIVE with 0 running and 0 pending tasks.
- **Cost:**
  - This apply adds $0 (one SSM String parameter).
  - Hourly run-rate of what is billing now is about $0.231–0.472/h, about $5.5–11.3 per day:
    - Neptune serverless $0.161–0.402/h
    - 2 endpoints $0.02/h
    - NAT $0.045/h
    - EIP $0.005/h
  - The resources were confirmed running live today. The prices and the NCU range are the Phase 12 price-file figures recorded in step 13, not rechecked; the role is denied pricing, and actual NCU use was not read.
  - Gate: COST-ESTIMATE-USD 13.43 ≤ BUDGET-REMAINING-USD 21.50 ≤ 25, so it passes with a margin of $8.07.
  - Recorded pipeline rerun estimate (step 13, not rechecked): $0.87 typical, $3.47 maximum.

ASSUMPTIONS:
- AWS_PROFILE was already set to scholarchain-tf in this shell, and I also prefixed every AWS command with it.
- The prices are as recorded in step 13.

RISKS:
- Neptune, the NAT gateway, the EIP and the 2 endpoints keep billing (about $0.23–0.47/h) until a window-off plan or cleanup.sh removes them. Scaling to zero does not stop them.
- The pipeline rerun builds the jars at run time from the working tree. The tree must stay clean at 48e171a; the script checks this and refuses otherwise.
- The root cause of the Neptune connection failure is still unknown. Step 17's change adds retries and diagnostics, not a proven fix.
- Not done: no deploy.sh, terraform apply or destroy, pipeline run or cleanup, no AWS write, no releases/ record, no edit to human-gate.md or any other file.
- State left: a saved plan in ~/.scholarchain/plans/dev/ (binary, never commit it).

MANUAL ACTION REQUIRED (human):
1. Add `APPROVED-PLAN-SHA256: 3db1780cb01142ae45fb11f6872af862a68bf2b41f7048e09e48e0574e0d36e6` to human-gate.md.
2. Apply with the deployment role. The flags are checked against the deploy.sh usage (`--env dev --stack <stack> --phase NN`); a bounded timeout is advised:
   `AWS_PROFILE=scholarchain-tf timeout 30m bash scripts/deploy.sh --env dev --stack compute --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-compute-3.txt; echo "exit ${PIPESTATUS[0]}"`
   Expected result: "0 added, 1 changed, 0 destroyed" and a revision check OK at 48e171a.
3. Then the 25k pipeline rerun, which builds and uploads the 48e171a jars.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human's gate line and the compute apply, then the pipeline rerun.

Notes:
- The github MCP server failed to connect (400); this step did not need it.
- The aws-api MCP server (not used here) is at end of development. Migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
