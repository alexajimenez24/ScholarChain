HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: BLOCKED-ON (foundation verified; the data plan failed at terraform init on the AWS credential chain, so there is no data plan and no READY-FOR-APPROVAL)
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 03. Verify the foundation apply, plan the data stack, give its cost, and report READY-FOR-APPROVAL.
FILES CREATED: none in the repo. `plan-data.txt` was not created. The console output (account ID already redacted by the script) is at /tmp/claude-1000/-home-ajcreator-scholarchain/780c7cc0-f4b6-4410-b9dd-904e7c624d50/scratchpad/plan-data-console.txt
FILES MODIFIED: none. My territory does not cover `docs/agent-runs/`, so this report comes back to you to save.
COMMANDS RUN:
- `git rev-parse HEAD` returned 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, before and after. `git status --porcelain` showed only `?? docs/agent-runs/phase-14/`.
- I read `deploy-foundation.txt` with grep and Read, and checked it for leaks.
- aws-api MCP, read-only, `--profile scholarchain-deploy`: sts, ssm, ec2 (VPCs, subnets, security groups, VPC endpoints, NAT gateways, addresses), iam get-role, budgets (budget and budget actions).
- `timeout 15m bash scripts/plan.sh --env dev --stack data --text-out docs/agent-runs/phase-14/plan-data.txt` exited 1. This is the failure.
TEST RESULTS: sbt check was not rerun. It last passed at this HEAD in step 01 (1139 passed, 0 failed, 1 ignored).
VALIDATION RESULTS (foundation):
- `deploy-foundation.txt`: tree clean at 8e62b2a. The gate read commit=8e62b2a, env=dev, cost=13.43, remaining=25.00. The plan 75ca42dbf92b68c6ddfd00ef5b5989c75b02484a4cb8204bfb3bf1ab313d51a6 matched the gate and was re-checked just before the apply. Caller: AccountFullAccessRole (admin). PLAN-SUMMARY add=120, change=0, destroy=0, replace=0, admin-changes=55. "Apply complete! 120 added, 0 changed, 0 destroyed". Landed revision OK. RELEASE applied-at=2026-11-27T18:47:59Z. Region us-east-2.
- Live state, read as assumed-role/scholarchain-dev-deployment (profile scholarchain-deploy). The MCP default profile `scholarchain-readonly` does not exist ("config profile (scholarchain-readonly) could not be found"), so no view-only role was used.
  - SSM `/scholarchain/dev/foundation/deploy/revision` = 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, Version 1, modified 2026-11-27T18:47:50Z. 32 parameters under `/scholarchain/dev/foundation`.
  - VPC vpc-0cfb39bb8f63d532b is available, 10.42.0.0/16. It has 4 subnets (us-east-2a and 2b, none auto-assigns public IPs), 10 security groups (9 project plus default) and 2 Gateway endpoints (s3 and dynamodb), all available. No NAT gateway, no Elastic IP.
  - The role scholarchain-dev-deployment exists. It has no permissions boundary attached (observed null; that may be by design).
  - Budget scholarchain-dev-project-cap: $25.0 USD, ANNUALLY, actual spend $0.0. Its action is APPLY_IAM_POLICY at the ABSOLUTE_VALUE threshold $20.0, AUTOMATIC, status STANDBY.
- The second, stale run is human-reported only. No output file exists in phase-14. SSM revision Version 1 is consistent with no second write.
- Not verified: the full set of IAM roles and policies, the policy contents, the budget alert subscriber, and the SSM values other than revision and budget name.
- Data stack: no plan, no checksum, no counts. Commit 8e62b2a, us-east-2, env dev.
- Data hourly cost, from the Phase 12 price file read 2026-11-26 (https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonNeptune/current/us-east-2/index.csv); I did not re-read it today:
  - Default plan (`--window off`, `enable_neptune=false`): about $0/h. S3, DynamoDB on-demand and S3 Vectors bill per request or per GB-month.
  - `--window on`: Neptune Serverless at 1 to 2.5 NCU costs $0.161 to $0.402/h. It bills while idle at a minimum of 1 NCU, so $3.86/day, against the $25 cap ($13.43 already signed for the window).
ASSUMPTIONS: I planned the committed default (window off), because the work order named no window. If Neptune is wanted now, the plan must be rerun with `--window on`, which gives a different SHA.
RISKS:
- Nothing was applied, created or left running. Foundation costs about $0/h. The init failed before any backend write, and no plan files for data exist.
- `deploy-foundation.txt` line 346 holds the owner tag value (a person's name) in a Terraform warning. The human should decide whether to keep it in evidence.
- The aws-api MCP has no view-only profile. My reads used the deployment role, and I made no secret reads.
MANUAL ACTION REQUIRED (human; the AWS login is yours):
1. Give Terraform a credential chain it can load. One option: a profile with `credential_process = aws configure export-credentials --profile scholarchain-deploy --format process` and `region = us-east-2`. Then set AWS_PROFILE to that profile and restart the session.
2. Optionally create the `scholarchain-readonly` view-only profile for the MCP.
3. Say whether the data plan is window off (default) or window on (Neptune).
BLOCKED-ON OWNER: human (AWS login and profile setup). If the documented deployment identity in `infra/README.md` needs changing, that goes to infra-engineer.
BLOCKED-ON EVIDENCE (verbatim, redacted): `Error: failed to load assume role arn:aws:iam::<account-id>:role/scholarchain-dev-deployment, of profile default, <nil>` / `==> [plan] FAILED step=init line=245 exit=1 command: terraform -chdir=infra/stacks/data init`. Likely cause: in `~/.aws/config` (key names only read), `[default]` uses `login_session`, and `scholarchain-deploy` is `role_arn` plus `source_profile`. Terraform v1.17.2's S3 backend cannot use a login_session profile as the source profile for an assume-role. The AWS CLI can, which is why the identity check passed.
NEXT GATE: Fix the credentials, then a fresh deploy-engineer reruns the data plan: `timeout 15m bash scripts/plan.sh --env dev --stack data [--window on] --text-out docs/agent-runs/phase-14/plan-data.txt`. After that comes READY-FOR-APPROVAL, then the gate lines APPROVED-PLAN-SHA256 (data), with APPROVED-COMMIT, APPROVED-ENVIRONMENT, COST-ESTIMATE-USD and BUDGET-REMAINING-USD. Deploy command after approval: `timeout 30m bash scripts/deploy.sh --env dev --stack data --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-data.txt`.
Note: the aws-api MCP server is at end of development; the migration guide is https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
