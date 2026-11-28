HARNESS: claude-code
MODEL: sonnet, effort medium (standard tier, .agents/models.json; model ID claude-sonnet-5-5)

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 14 step 19b. Read-only review of the uncommitted infra diff at HEAD 48e171a1cf85c8b710da00cbee71233ebbae9d2e.
FILES CREATED: none
FILES MODIFIED: none

COMMANDS RUN (all succeeded):
- git rev-parse, status and diff; `git diff --stat 6493ab9 48e171a -- infra scripts` (output empty)
- read-only cat, sed, grep, ls and wc on infra, scripts, .agents/models.json and phase-14 evidence (the gate file was not opened or named)
- `timeout 120s terraform fmt -check -recursive -diff infra` (rc 0)
- `timeout 300s terraform -chdir=infra/stacks/foundation test` (rc 0), with AWS config and credential files pointed at /dev/null, metadata disabled, the existing .terraform directory and no init

TEST RESULTS: foundation terraform test: 2 passed, 0 failed (deployment_policies, neptune_egress). git status listed the same entries after the run.

VALIDATION RESULTS: APPROVE. No CRITICAL or MAJOR findings. Three MINOR findings, none of which blocks the commit or apply.

Findings (owner of all three: infra-engineer)

1. MINOR: the test cannot see all new Neptune egress. infra/stacks/foundation/tests/security_groups.tftest.hcl:50-85.
- Both "no other egress" assertions use a hand-written list of eight resource addresses. The comment's "across every egress rule resource of the module" is true only for today's code.
- These changes would still pass (by reading the assertions; no mutations run):
  - a new `aws_vpc_security_group_egress_rule "neptune_extra"` on the neptune group, protocol -1 to 0.0.0.0/0, single or for_each;
  - an `aws_security_group_rule` with `type = "egress"`;
  - an inline or dynamic `egress {}` block on `aws_security_group.this`;
  - egress added from the data or compute stack through the published `sg/neptune` ID;
  - wiring the module's `s3_prefix_list_id` to the DynamoDB output at foundation/main.tf:55 (the test supplies its own placeholder variables).
- Impact: a later change could open Neptune egress while the check stays green. The remaining backstops are diff review and the human's plan review.
- There is no such egress today: compute rules are only on the EMR groups, no inline egress, no legacy rules; Neptune uses only this group (neptune-serverless/main.tf:167).
- The author's report discloses new egress resource names, but not the inline, legacy, cross-stack or wiring cases.
- What the test does catch (static reasoning): changed protocol or port on the new rule; a CIDR, group or different prefix list as target; the rule moved to another group; rule removal (unresolved reference); Neptune added to https_clients, emr_nodes or neptune_clients, or another for_each in the listed resources that yields a rule owned by the neptune group.

2. MINOR: the ingress assertion claims more than it checks. Same file, lines 87-94.
- It checks only that `neptune_from_client` has 4 entries, each on port 8182 with a null cidr_ipv4. It does not check source groups, protocol, cidr_ipv6 or prefix_list_id.
- Failing case: changing the neptune_clients entry `query-service = "query-service"` to `"vpc-link"` keeps the count at 4 and passes, although the message says "from the four client groups". A separate 0.0.0.0/0 ingress resource on Neptune would also pass.
- The diff does not change ingress.

3. MINOR: stale comment. scripts/check.sh:24 still says the foundation tests are "deployment IAM" only. Documentation only; the author disclosed it.

(a) Rule scope: confirmed. security-groups/main.tf:238-245 is on the neptune group, tcp 443 to 443, with only prefix_list_id = var.s3_prefix_list_id; no CIDR or group target. The value traces from foundation/main.tf:55 to network/main.tf:170-171, aws_vpc_endpoint.gateway["s3"].prefix_list_id; DynamoDB uses a separate output. The only other diff changes are comments and a variable description. No resource argument that could force replacement changes. "1 add, 1 change, 0 destroy" is an expectation (no real plan; assumes no drift); the SSM deploy/revision update comes from the new commit SHA.

(c) Comments: consistent with the code (exceptions: findings 1 to 3). Not verified: the AWS documentation quotes, the connection-tracking and DNS statements as AWS behaviour, that the loader uses only 443, that the missing egress caused "Dependency Timeout", or that no other prerequisite is missing.

(d) Deployment-role apply: the author's statement holds.
- Verified: plan_summary.py:37-45 lists both aws_vpc_security_group_egress_rule and aws_ssm_parameter as role-applicable, so lines 83-84 count neither; deploy.sh:204-215 then requires the deployment role when admin-changes=0, so an admin caller is refused.
- Verified in deployment-iam/main.tf: ec2:AuthorizeSecurityGroupEgress on the existing group with ResourceTag project and environment (lines 545-566; the group gets those tags through default_tags); the new rule with RequestTag (530-543); CreateTags on create (568-578); ec2:Describe* in-region (519-528); SSM put, get, tag, list-tags (658-667) and DescribeParameters (669-682); state list, get, put, delete including the lock object (1055-1074); GetCallerIdentity (1086-1092). No Deny in the guards policy covers these, and the budget deny list does not include them.
- Live policy and tags: inferred from the repo (infra and scripts unchanged from 6493ab9, applied by admin per evidence); no live check.
- Saved-plan apply needing an extra permission: UNVERIFIED live. By normal Terraform behaviour, applying a saved plan does not refresh unchanged managed resources, so the iam:GetRole call that blocked the role's plan should not recur. No module-level depends_on was found that would make an API data source read during apply (the one depends_on is resource-level, in budget-guard). No successful foundation apply by the role was found in the evidence checked. KMS or bucket-policy requirements on the state bucket (outside Terraform) are also unverified. If the apply is denied, stop and escalate.

(e) Apply command: matches deploy.sh. --env, --stack and --phase 14 are required; the default plan path matches where plan.sh writes under the same HOME and SCHOLARCHAIN_PLAN_DIR; tee output under phase-14 is exempt from the clean-tree check; the .tf change and new test must be committed before planning. deploy.sh checks the role ARN, not the profile name (the run log records scholarchain-tf as the deployment role; infra/README.md names it scholarchain-dev-deploy; ~/.aws was not checked, including whether default is the admin profile).
- Gate notes (common.sh:319-355, deploy.sh:83-95): exactly one APPROVED-COMMIT line and one APPROVED-ENVIRONMENT line (replace, do not append); COST-ESTIMATE-USD and BUDGET-REMAINING-USD are required and the first matching line of each wins (replace); the plan SHA must match an APPROVED-PLAN-SHA256 line.
- `| tee` makes the shell's exit status that of tee: judge success by the `deployed dev/foundation` OK line, not by `$?`.

ASSUMPTIONS: the human's repair-round-4 decision is as the work order states. The existing .terraform directory matches the lock file.

RISKS (not reviewed or not run): no mutation tests (the author's 5 of 5 is unverified); sbt and check.sh not rerun (1172 tests and 8 gates unverified); no terraform plan or apply and no AWS calls (the author's live checks are unverified); no AWS documentation fetch; unrelated code and other phase-14 evidence not reviewed. The aws-api MCP server (not used) is entering end of development: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md

MANUAL ACTION REQUIRED: none from this review beyond the existing sequence: human commit, admin foundation plan, check the summary (add=1 change=1 destroy=0 replace=0 admin-changes=0, only the two expected addresses), sign the gate, apply with the deployment role.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: human commit and the admin foundation plan. Findings 1 to 3 can go to infra-engineer now or be deferred; changing files before the commit would need a fresh look at that delta.
