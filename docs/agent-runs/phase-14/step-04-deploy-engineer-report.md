HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE (READY-FOR-APPROVAL, data stack, Neptune window ON). Nothing was applied.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 04. Plan the data stack with the Neptune window on, then report READY-FOR-APPROVAL.
FILES CREATED: /home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-data.txt (3604 lines, written by plan.sh through `--text-out`). Outside the repo: ~/.scholarchain/plans/dev/data.tfplan and data.tfplan.meta. The console copy is /tmp/claude-1000/-home-ajcreator-scholarchain/db3ace5f-b4a1-43dd-a4f8-a1a3f4863b90/scratchpad/plan-data-console.txt
FILES MODIFIED: none. I did not write a step-04 report file because `docs/agent-runs/` is outside my territory. Please save this report as step-04-deploy-engineer-report.md.
COMMANDS RUN:
- `git rev-parse HEAD` gave 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, before and after. `git status --porcelain` showed only `?? docs/agent-runs/phase-14/`. AWS_PROFILE=scholarchain-tf (the name only).
- `timeout 15m bash scripts/plan.sh --env dev --stack data --window on --text-out docs/agent-runs/phase-14/plan-data.txt` exited 0.
- I ran grep, read-only, over the plan text: a leak scan, resource types and cost attributes. I also read the Phase 12 price evidence.
TEST RESULTS: sbt check was not rerun. It last passed at this HEAD in step 01 (1139 passed, 0 failed, 1 ignored).
VALIDATION RESULTS:
- Caller: arn:aws:sts::<account-id>:assumed-role/scholarchain-dev-deployment/<session>. Region us-east-2, env dev, commit 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, dirty=false, window=on.
- PLAN-SHA256: 518f738c01b523ceb92f7b40aa69f5d13eddfe9764215bdb8ab81f9846bd276c
- PLAN-SUMMARY: add=108 change=0 destroy=0 replace=0 stateful-destroy=0 iam-changes=6 guard-changes=6 admin-changes=n/a. Terraform says "Plan: 108 to add, 0 to change, 0 to destroy."
- IAM changes (all creates, inline aws_iam_role_policy): neptune loader, plus five on roles: emr-instance, runtime-graph, runtime-query, runtime-worker and step-functions.
- Stateful resources (the saved text has no separate list, so it is here; all are creates and none is destroyed or replaced):
  - Neptune: 1 cluster plus 1 db.serverless instance, engine 1.4.8.1, 1 to 2.5 NCU, IAM auth on, encrypted, backup_retention 1, deletion_protection=false, skip_final_snapshot=true.
  - 6 DynamoDB tables (PAY_PER_REQUEST).
  - 6 S3 buckets (force_destroy=false).
  - 1 S3 Vectors bucket (force_destroy=true) with 5 indexes.
  - Also: 38 SSM parameters (none SecureString), plus Neptune subnet and parameter groups and the S3 bucket settings.
- High-cost resources (the saved text has no separate list): only Neptune Serverless bills by the hour. Everything else bills per request or per GB-month.
- Leak scan of plan-data.txt: no 12-digit number, no AKIA/ASIA key, no secret, password or session-token match. The owner tag value stays in, as you decided.
COST (Phase 12 price file https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonNeptune/current/us-east-2/index.csv, read 2026-11-26 by Phase 12. I did not re-read it today):
- Neptune Serverless costs $0.1608 per NCU-hour, so the data stack costs $0.161/h at idle (minimum 1 NCU) to $0.402/h at 2.5 NCU, about $3.86/day even if idle. Everything else is about $0/h.
- Against the signed 13.43 USD window: Phase 12 budgeted Neptune at 6 h and 1.25 NCU, $1.21. The real range for 6 h is $0.96 to $2.41.
- Against the $25 cap: actual spend was $0.0 in step 03 (not re-read today). Each extra day Neptune stays up adds $3.86 to $9.65.
ASSUMPTIONS: I used the Phase 12 price without re-reading it. The deployment role holds iam:PutRolePolicy for these role names (infra/modules/deployment-iam), as designed; this is not live-verified.
RISKS:
- Once applied, Neptune bills every hour until a window-off plan (STATEFUL-DESTROY) or cleanup.sh removes it. With deletion_protection off and no final snapshot, its graph data is lost when it is destroyed.
- DEVIATION (human decision): there is no scholarchain-readonly profile. The identity check and live reads use the deployment role, and no secret values are read.
- What was not done: no apply and no AWS write. State left behind: foundation at about $0/h; no new resources.
MANUAL ACTION REQUIRED (human): to approve, append this one line to the end of docs/agent-runs/phase-14/human-gate.md and leave the existing foundation line in place:
`APPROVED-PLAN-SHA256: 518f738c01b523ceb92f7b40aa69f5d13eddfe9764215bdb8ab81f9846bd276c`
How deploy.sh reads the file, so the lines must stay this way:
- It accepts any number of APPROVED-PLAN-SHA256 lines.
- It needs exactly one APPROVED-COMMIT and exactly one APPROVED-ENVIRONMENT. Do not add a second of either, or deploy.sh refuses.
- It reads only the first COST-ESTIMATE-USD and BUDGET-REMAINING-USD lines (`head -1`). To change them, replace the existing values in place, never append. The current 13.43 and 25.00 already pass (cost <= remaining <= 25).
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Your approval line. After it, a fresh deploy-engineer runs:
`timeout 30m bash scripts/deploy.sh --env dev --stack data --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-data.txt`
It runs as the deployment role through AWS_PROFILE=scholarchain-tf, and HEAD stays 8e62b2a.
Note: the aws-api MCP server is at end of development. The migration guide is https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
Note: the github MCP server failed to connect (400, badly formatted Authorization header). I did not need it for this step.
