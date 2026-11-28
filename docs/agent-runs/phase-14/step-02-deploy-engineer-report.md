HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE (READY-FOR-APPROVAL: foundation)
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 02, a rerun of step 01. Plan only the foundation stack at HEAD 8e62b2a, save the plan to `plan-foundation.txt`, compare it with Phase 12, then stop and report READY-FOR-APPROVAL.
FILES CREATED: `/home/ajcreator/scholarchain/docs/agent-runs/phase-14/plan-foundation.txt` (written by `plan.sh`, 4851 lines). Outside the repository, `plan.sh` also wrote `~/.scholarchain/plans/dev/foundation.tfplan` and its `.meta` file. My comparison scripts and diffs are only in the scratchpad.
FILES MODIFIED: none.
COMMANDS RUN:
- `git rev-parse HEAD` gave 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, before and after. `git status --porcelain` showed only `?? docs/agent-runs/phase-14/`.
- `timeout 15m bash scripts/plan.sh --env dev --stack foundation --text-out docs/agent-runs/phase-14/plan-foundation.txt` exited 0 ("plan: changes present", "nothing was applied").
- `sha256sum` on the saved plan matched PLAN-SHA256 and the `.meta` file (revision=HEAD, dirty=false, window=off).
- I ran leak checks on the text and local Python diffs against Phase 12 (scratchpad scripts, `python3 -I`).
TEST RESULTS: sbt check was not rerun, because no approved script needed it. Step 01 passed at this HEAD: exit 0, 1139 passed, 0 failed, 1 ignored.
VALIDATION RESULTS:
- Stack foundation, environment dev, Region us-east-2. Commit 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, dirty=false.
- PLAN-SHA256: 75ca42dbf92b68c6ddfd00ef5b5989c75b02484a4cb8204bfb3bf1ab313d51a6
- PLAN-SUMMARY: add=120, change=0, destroy=0, replace=0, stateful-destroy=0, iam-changes=31, guard-changes=33 (31 IAM plus 2 BUDGET-CHANGE), admin-changes=55.
- The caller was shown as `<account-id>`. The text file has no 12-digit number, no email address, no access key ID and no secret or password field.
- The script summary does not list stateful or high-cost resources, so here they are:
  - Stateful resources: none (no bucket, table, database or volume). No stateful destroy or replacement.
  - High-cost resources: none. There is no NAT gateway, Elastic IP or interface endpoint. The two VPC endpoints are Gateway type.
  - Resource types: 32 SSM parameters (Standard), 1 VPC, 4 subnets, 1 internet gateway, 2 route tables, 4 route table associations, 1 route, 9 security groups, 30 security group rules, 1 default security group, 2 VPC endpoints, 10 IAM roles, 10 policies, 7 policy attachments, 2 inline policies, 1 instance profile, 1 service-linked role, 1 budget and 1 budget action.
- Differences from Phase 12 (`output-plan-foundation.txt`, add=121, SHA 1beed63a…663b, revision 7408c30):
  1. The SSM parameter `/scholarchain/dev/foundation/network/nat-enabled` and the output `nat_enabled = false` are gone (NAT moved to the app stack in Phase 13). That is why add is 121 -> 120.
  2. The value of `/scholarchain/dev/foundation/deploy/revision` is 7408c30… -> 8e62b2a….
  3. The `owner` tag value differs (it comes from TF_VAR_owner; not printed).
  4. PLAN-SHA256, PLAN-REVISION, and PLAN-FILE, which is now shown as `~/...` instead of an absolute path.
  5. Data-source read order differs (noise). The set of data sources and every data-source ID, including the policy-document hashes, are identical.
  6. The IAM, BUDGET and ADMIN-CHANGE lists and the counts other than add are identical.
- Hourly cost once applied: $0/h, reused from Phase 12 (`agent-report.md`, "foundation alone ... $0/h"). No pricing URL or date was verified in this step. The resource types above are consistent with it.
- Who applies: the human, with administrator credentials, because admin-changes=55 (IAM, budget and network structure). `deploy.sh` refuses this plan as the deployment role.
- Command proposed, from the repo root, with the same TF_VAR_* inputs and an administrator AWS_PROFILE, after the gate lines are in place:
  `timeout 30m bash scripts/deploy.sh --env dev --stack foundation --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-foundation.txt`
  (The 30m timeout is the agent's suggestion; the script does not set one.)
- Lines `human-gate.md` needs (not written by any agent): APPROVED-COMMIT 8e62b2a7c3521d9deffbd4671410046e39a3ed5e, APPROVED-ENVIRONMENT dev, APPROVED-PLAN-SHA256 (the value above), COST-ESTIMATE-USD and BUDGET-REMAINING-USD (the human's to set).
ASSUMPTIONS: The plan default path `~/.scholarchain/plans/dev/foundation.tfplan` is what `deploy.sh` reads. The human runs it from the same user account.
RISKS:
- Nothing was applied, created or left running. This step cost $0. HEAD did not move.
- `plan-foundation.txt` contains the TF_VAR_owner tag value (106 occurrences). The addendum allows it; the human should confirm it may appear in evidence. Phase 12's evidence file also holds an owner tag value.
- The plan binary outside the repo holds plan-time values. Never commit it.
- Re-planning changes the SHA. `deploy.sh` refuses any plan other than the approved one.
MANUAL ACTION REQUIRED (human):
1. Review `plan-foundation.txt`.
2. Write the gate lines into `docs/agent-runs/phase-14/human-gate.md`.
3. Run the deploy command with administrator credentials.
4. Then deploy-engineer verifies the foundation outputs.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Human approval of the foundation plan SHA-256 in `human-gate.md`, then the human's foundation apply, then deploy-engineer's verification, then the data stack plan.
Note: the aws-api MCP server is at end of development. Migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
