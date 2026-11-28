HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE (data apply verified; READY-FOR-APPROVAL for compute, window ON). I applied nothing and wrote nothing to AWS.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 05. (1) Verify the data stack apply and its outputs. (2) Plan the compute stack and report READY-FOR-APPROVAL. I did not run deploy.sh, as the human decided.
FILES CREATED: /home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-compute.txt (1339 lines, written by plan.sh). Outside the repo: ~/.scholarchain/plans/dev/compute.tfplan and compute.tfplan.meta. Console copy: /tmp/claude-1000/-home-ajcreator-scholarchain/db3ace5f-b4a1-43dd-a4f8-a1a3f4863b90/scratchpad/plan-compute-console.txt
FILES MODIFIED: none. No release file was written, because I applied nothing. Please save this report as step-05.
COMMANDS RUN:
- `git rev-parse HEAD` gave 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, before and after. `git status --porcelain` showed only `?? docs/agent-runs/phase-14/`. `releases/` holds only .gitkeep.
- I read deploy-data.txt with grep and sed, including a leak scan.
- aws-api MCP, read-only, `--profile scholarchain-deploy`: sts, ssm, neptune, dynamodb, s3api (public access block and encryption), s3vectors, budgets, and ec2 describe-vpc-endpoint-services.
- `timeout 15m bash scripts/plan.sh --env dev --stack compute --window on --text-out docs/agent-runs/phase-14/plan-compute.txt` exited 0. I re-checked the plan file with sha256sum.
TEST RESULTS: sbt check was not rerun. It last passed at this HEAD in step 01 (1139 passed, 0 failed, 1 ignored).
VALIDATION RESULTS (data):
- deploy-data.txt, lines 1-11:
  - Tree clean at 8e62b2a. Gate: commit=8e62b2a, env=dev, cost=13.43, remaining=25.00, 2 approved plans.
  - Plan 518f738c…276c matched the gate and was re-checked just before the apply (line 26).
  - The data stack was applied by `assumed-role/scholarchain-dev-deployment` (lines 10-11), so the $20 budget action covers it. Observed: the action is APPLY_IAM_POLICY, AUTOMATIC, STANDBY, ABSOLUTE_VALUE $20, and its target role is scholarchain-dev-deployment. Inferred, not read: the content of the deny policy.
- Apply: "108 added, 0 changed, 0 destroyed" (line 375). Neptune instance created in 11m30s. Landed revision OK (line 454). RELEASE applied-at=2026-11-27T20:07:21Z. No error, warning or failure lines.
- Leaks in deploy-data.txt: none. The account ID appears only as `<account-id>` (7 times). No AKIA/ASIA key, secret, password or token. No owner tag value in this file.
- Live state (caller: deployment role):
  - SSM data revision = 8e62b2a…, Version 1. 38 String parameters, matching the outputs; none is SecureString.
  - Neptune cluster: available, neptune 1.4.8.1, 1.0 to 2.5 NCU, IAM auth on, encrypted, backup retention 1, deletion protection off, 1 writer (in-sync).
  - Neptune instance scholarchain-dev-graph-1: available, db.serverless, PubliclyAccessible=false, encrypted.
  - DynamoDB: 6 tables, all ACTIVE and PAY_PER_REQUEST. SSE is the AWS-owned default (SSEDescription null). Deletion protection off.
  - S3: all 6 buckets have the public access block on (4/4 true) and SSE-S3 (AES256).
  - S3 Vectors: scholarchain-dev-vectors (AES256) with all 5 indexes.
  - Budget: $25 ANNUALLY, actual spend $0.0.
- The `scholarchain-tf` profile fails inside the MCP: its bundled CLI is v1 and cannot run `export-credentials` ("Invalid choice"). I used `scholarchain-deploy` instead, which is the same deployment role.
VALIDATION RESULTS (compute plan):
- Commit 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, us-east-2, env dev, dirty=false, window=on. Caller: deployment role.
- PLAN-SHA256: 20900f402db746a467dc6c5e3ceff25dc4208eb57edf5b9beb7318df42af9efc
- PLAN-SUMMARY: add=43, change=0, destroy=0, replace=0, stateful-destroy=0, iam-changes=0, guard-changes=0, admin-changes=n/a. Terraform says "Plan: 43 to add, 0 to change, 0 to destroy."
- Resources:
  - 23 SSM String parameters
  - 3 ECR repositories (IMMUTABLE tags, scan on push, force_delete=true) plus 3 lifecycle policies
  - 2 SQS queues (jobs and DLQ, SSE on) with 2 queue policies and 1 redrive-allow policy
  - 1 Step Functions STANDARD state machine
  - 1 log group (14 days)
  - 1 EMR security configuration
  - 2 interface VPC endpoints (EMR `aws.api.us-east-2.emr-service-cell01` and SQS), 1 AZ each
  - 4 security group rules
- Both endpoint services exist in us-east-2a, 2b and 2c (live check).
- Stateful: the SQS queues and ECR repositories are created; nothing is destroyed or replaced.
- What bills hourly: only the 2 endpoints. Nothing runs at apply time: no EMR cluster and no schedule or trigger; the state machine runs only when started.
- deploy.sh will accept this plan from the deployment role: compute is not foundation, and deploy.sh requires the deployment role for it (`sc_require_deployment_role`). No admin credentials are needed.
- Leaks in plan-compute.txt: none (no 12-digit ID, ARN account, key or SecureString; "secret" appears only in the SSM description "not a secret"). The owner tag value appears on 36 lines (from line 167 on), which you decided to keep.
COST (Phase 12 price file https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonVPC/current/us-east-2/index.csv, read 2026-11-26; I did not re-read it today):
- Compute: 2 endpoints × $0.01/h = $0.02/h, plus $0.01/GB processed. ECR, SQS, Step Functions and logs bill per use, about $0/h.
- Running total once compute is applied: foundation ~$0 + Neptune $0.161 to $0.402 + compute $0.02 = $0.181 to $0.422/h (about $4.34 to $10.13/day).
ASSUMPTIONS: The prices are the Phase 12 values, not re-read. The EMR endpoint service name is infra-engineer's documented choice (compute/main.tf:197-205); I confirmed only that the service exists.
RISKS:
- Neptune is billing now. It runs at $0.161/h minimum while idle, until a window-off plan or cleanup.sh removes it. With deletion protection off and no final snapshot, its data is lost when it is removed.
- The aws-api MCP cannot use `scholarchain-tf` (CLI v1).
- DEVIATION (human decision): there is no readonly profile. I read with the deployment role and read no secret values.
- Not done: no apply, no deploy.sh, no AWS write. Left running: foundation (~$0/h) and data (Neptune, $0.161 to $0.402/h).
MANUAL ACTION REQUIRED (human): append this one line to docs/agent-runs/phase-14/human-gate.md and keep the other lines as they are:
`APPROVED-PLAN-SHA256: 20900f402db746a467dc6c5e3ceff25dc4208eb57edf5b9beb7318df42af9efc`
Do not add a second APPROVED-COMMIT or APPROVED-ENVIRONMENT line. Change COST-ESTIMATE-USD and BUDGET-REMAINING-USD only by editing them in place.
Then, from the repo root, with AWS_PROFILE=scholarchain-tf (the deployment role, not admin) and HEAD at 8e62b2a:
`timeout 30m bash scripts/deploy.sh --env dev --stack compute --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-compute.txt`
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Your approval line and compute apply. Then a fresh deploy-engineer verifies the compute apply and plans the app stack.
Note: the aws-api MCP server is at end of development; the migration guide is https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md. The github MCP failed to connect (400, Authorization header badly formatted); this step did not need it.
