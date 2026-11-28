HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. The foundation apply is verified, and the compute plan is READY-FOR-APPROVAL with plan SHA-256 `a3b8d4b18915c771f778d4675d5b8edd5431d083dbc8e28f4bd3993b7ba2bb93`. Nothing was applied by this agent.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 13: (1) verify the foundation apply, (2) plan compute at 6493ab9 in dev, us-east-2, window on.
FILES CREATED: docs/agent-runs/phase-14/plan-compute-2.txt (113 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/compute.tfplan and its .meta; the old 20900f40 plan was already applied. A console copy is in the session scratchpad.
FILES MODIFIED: none. plan-compute.txt is untouched.
COMMANDS RUN:
- `git rev-parse HEAD` and `git status --porcelain`.
- grep counts on deploy-foundation-2.txt and plan-compute-2.txt.
- `AWS_PROFILE=scholarchain-tf timeout 5m bash scripts/plan.sh --env dev --stack compute --window on --text-out docs/agent-runs/phase-14/plan-compute-2.txt --dry-run` (rc 0), then without `--dry-run` under `timeout 15m` (rc 0).
- `sha256sum` of the plan, and a read of the .meta.
- aws-api MCP, read-only, `--profile scholarchain-deploy`: sts, ssm get-parameter, iam get-policy and get-policy-version, ec2 (VPC endpoints, NAT gateways, addresses), emr list-clusters, neptune describe-db-instances (named), budgets (named budget and its actions), ecs describe-clusters.
TEST RESULTS: sbt check was not run (no source change). It last passed in step 09 (agent-observed).
VALIDATION RESULTS:
- (1) Foundation:
  - deploy-foundation-2.txt: tree clean at 6493ab9, gate check passed (5 plans), plan bdf90944… re-checked just before the apply.
  - Caller: the admin role AccountFullAccessRole, as expected for 2 admin changes. "0 added, 3 changed, 0 destroyed", revision verify OK, applied-at 2026-11-28T01:58:12Z. No exit code is recorded.
- Live checks as the deployment role:
  - SSM foundation deploy/revision = 6493ab9…, Version 2, modified 01:58:09Z.
  - deploy-edge and deploy-runtime both have default version v2 (created 01:58:09Z). Statements match the plan: TaggedPoolsAndNamespaces with DeregisterInstance and without DescribeUserPoolDomain, GetNamespace or GetOperation; ReadNamespacesAndOperations with no condition; DescribeDomainsNoResourceType with RequestedRegion us-east-2; TargetTrackingAlarmsOfProjectServices on alarm:TargetTracking-service/scholarchain-dev/*.
  - Budget scholarchain-dev-project-cap: $25 ANNUALLY, ActualSpend $0.0 (stale or lagging). Its action is APPLY_IAM_POLICY, AUTOMATIC, STANDBY, $20 absolute.
- Denied to the role (no workaround): wildcard rds/neptune DescribeDBInstances (the named instance read works), and describe-budget by the name `scholarchain-dev` (the real name comes from SSM).
- Unverified: the content of the budget deny policy, and the `iam:GetRole` gap (still carried).
- Leak check of deploy-foundation-2.txt: 0 twelve-digit numbers, 0 access key IDs, 0 emails, 0 JWTs, 0 secret, password or token words, 0 error or warning lines. `<account-id>` appears 7 times.
- (2) Compute plan:
  - Commit 6493ab9719ee1856f8c103d5fc777a9d6d783ab2, us-east-2, dev, window=on, dirty=false, serving_manifest=none. Caller: assumed-role/scholarchain-dev-deployment.
  - The file's sha256sum equals PLAN-SHA256 and the .meta sha256.
  - "Plan: 0 to add, 1 to change, 0 to destroy". PLAN-SUMMARY: add=0 change=1 destroy=0 replace=0 stateful-destroy=0 iam-changes=0 guard-changes=0.
  - Only change: SSM compute deploy/revision, 8e62b2a… to 6493ab9…. Matches infra-engineer's expectation; `git diff 8e62b2a..6493ab9` touches nothing under infra/stacks/compute.
  - No IAM, stateful or endpoint change. Both live interface endpoints (emr-service-cell01, sqs) stay "available" and are not destroyed.
  - Leak check of plan-compute-2.txt: 0 on every pattern above, and 0 "changed outside", Warning or Error lines.
- Cost (Phase 12 price files read 2026-11-26, not re-read today; the role is denied pricing):
  - This apply adds $0. Compute stays $0.02/h for the 2 endpoints plus $0.01/GB.
  - Billing now (observed live): Neptune db.serverless, available, $0.161–0.402/h; 2 endpoints $0.02/h; NAT gateway (available) $0.045/h; associated EIP $0.005/h. ECS 0 running tasks, EMR 0 active clusters. Total ≈ $0.231–0.472/h, about $5.5–11.3 per day.
  - Not re-verified today: Neptune's actual NCU use and price, and the NAT data charges.
- Gate (common.sh:344): deploy.sh requires COST-ESTIMATE ≤ BUDGET-REMAINING ≤ 25. 13.43 ≤ 13.43 ≤ 25 passes. The gate also needs a new APPROVED-PLAN-SHA256 line for a3b8d4b1…, and the deployment role (compute is not foundation).
ASSUMPTIONS:
- The shell had `AWS_PROFILE=default` (the human's admin profile from step 12). `scholarchain-tf` was set for this agent's commands only, as the work order requires the deployment role.
- The figures in the budget flag are recorded figures (steps 05, 06 and 08), not re-measured.
RISKS:
- BUDGET FLAG: the remaining budget leaves no margin.
  - The gate's cost estimate equals the remaining budget, so the margin is zero by construction.
  - Recorded estimates still ahead: the app apply adds $0.074/h for the tasks, bringing the burn to $0.305–0.546/h (about $7.3–13.1 per day). The 25k pipeline rerun costs about $0.87 typical, $3.47 maximum.
  - At today's burn, $13.43 lasts about 28–58 hours before the app is applied, and about 25–44 hours after. Phase 15 has no estimate yet.
  - The live budget reads $0.0 spend, so the $20 deny action may fire late.
  - Neptune and the NAT gateway bill until a window-off plan or cleanup.sh removes them.
- Not done: no deploy.sh, apply or AWS write, and no edit to human-gate.md.
MANUAL ACTION REQUIRED (human):
1. Add `APPROVED-PLAN-SHA256: a3b8d4b18915c771f778d4675d5b8edd5431d083dbc8e28f4bd3993b7ba2bb93` to human-gate.md, and revisit COST-ESTIMATE-USD and BUDGET-REMAINING-USD.
2. Apply with `AWS_PROFILE=scholarchain-tf` (the deployment role, not admin): `timeout 30m bash scripts/deploy.sh --env dev --stack compute --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-compute-2.txt`
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human's gate line and the compute apply. Then the app replan, and a budget decision before the pipeline rerun and Phase 15.
Notes: the github MCP server failed to connect (400); this step did not need it. The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
