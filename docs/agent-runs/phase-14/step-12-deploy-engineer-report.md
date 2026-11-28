HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE, READY-FOR-APPROVAL. Plan SHA-256 `bdf909445075edb39a680570662656011094955e5f4348209bf44f62d34d86c5`. The human applies it with administrator credentials, not as the deployment role.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 12. Read-only check of the foundation plan the human made with admin credentials (`plan-foundation-3.txt`).
FILES CREATED: none in the repo. Two read-only filter scripts in the session scratchpad (`pdiff.py`, `drift.py`); they hold no plan data.
FILES MODIFIED: none.
COMMANDS RUN: `git rev-parse HEAD`, `git status --porcelain`, `git diff 8e62b2a..6493ab9 -- infra/modules/deployment-iam`, a diff of plan-2 against plan-3, `sha256sum` of the saved plan, a read of `.meta`, and `terraform -chdir=infra/stacks/foundation show -json <saved plan>` twice (rc 0, no init, no AWS write, no state write). The show output went through the filters with account IDs redacted. Also grep counts on the plan text and reads of `scripts/deploy.sh`, `scripts/lib/common.sh` and `scripts/lib/plan_summary.py`.
TEST RESULTS: sbt check was not run (no source change, no script needed it).
VALIDATION RESULTS:
- HEAD is 6493ab9719ee1856f8c103d5fc777a9d6d783ab2. The only tree changes are under `docs/agent-runs/phase-14/` (2 modified, 3 untracked).
- 1. The plan text is complete: `Plan: 0 to add, 3 to change, 0 to destroy`, `PLAN-SUMMARY add=0 change=3 destroy=0 replace=0 stateful-destroy=0 iam-changes=2 guard-changes=2 admin-changes=2`, `PLAN-SHA256 bdf90944…86c5`, `PLAN-REVISION 6493ab9… dirty=false window=off`. "Error" appears 0 times. Unlike plan-2, the refresh read the EMR cleanup service-linked role (line 19). No exit code is recorded anywhere; the files show a finished plan that wrote its checksum and `.meta`.
- 2. `sha256sum` of `~/.scholarchain/plans/dev/foundation.tfplan` equals both the text's PLAN-SHA256 and the `.meta` sha256. The `.meta` says env=dev, stack=foundation, revision=6493ab9…, dirty=false, window=off, created 2026-11-28T01:49:52Z, Terraform v1.17.2.
- 3. From the JSON: 3 updates, 117 no-ops, no create, no delete, `replace_paths` empty. The changes match the repair diff statement by statement:
  - deploy-edge:
    - TaggedPoolsAndNamespaces drops cognito-idp:DescribeUserPoolDomain, servicediscovery:GetNamespace and GetOperation, and adds DeregisterInstance. Resources (userpool/*, namespace/*, service/*) and condition (aws:ResourceTag environment=dev, project=scholarchain) unchanged.
    - New ReadNamespacesAndOperations: GetOperation and GetNamespace on service/* and namespace/* in us-east-2 and this account, no condition.
    - New DescribeDomainsNoResourceType: DescribeUserPoolDomain on `*` with StringEquals aws:RequestedRegion=us-east-2.
  - deploy-runtime: one new statement, TargetTrackingAlarmsOfProjectServices: PutMetricAlarm, DescribeAlarms, DeleteAlarms on `alarm:TargetTracking-service/scholarchain-dev/*`, no condition. Nothing removed.
  - SSM deploy/revision: only `insecure_value` changes, 8e62b2a… to 6493ab9…. `value` shows as unknown (sensitive mirror).
  - No-op: the EMR cleanup service-linked role, budget, budget action, deny_billable, budget action role, workload/EMR-service/pipeline boundaries, and the deploy-guards/control/data/network policies.
  - guard-changes=2 counts IAM plus budget resources, so it is the 2 policy updates. admin-changes=2 means those same 2 are changes the deployment role may not apply.
  - No "changed outside Terraform" note in the text. The JSON `resource_drift` lists 69 refresh-only differences, all in computed or read-only attributes (tags null to {}, inline_policy and managed_policy_arns filled in, attachment_count, SG ingress/egress and route lists filled from separate rule resources, budget `metrics` and the action `definition`). None drives a plan action.
- 4. Cost:
  - This apply adds about $0/h (IAM policy versions and Standard SSM parameters are free).
  - Foundation itself stays about $0/h: VPC, subnets, IGW, route tables, gateway endpoints, SGs, IAM, SSM, one budget. With window=off it has no interface endpoints or NAT.
  - Source: AWS public pricing as recalled, the Phase 12 figure and the step 11 report. None re-read today (2026-11-27); Budgets action pricing not re-verified.
  - Other stacks' NAT, EIP, endpoints and Neptune bill separately (step 11).
- What deploy.sh needs from the gate:
  - Exactly one APPROVED-COMMIT equal to HEAD (present) and exactly one APPROVED-ENVIRONMENT equal to dev (present).
  - COST-ESTIMATE-USD at or below BUDGET-REMAINING-USD at or below 25. 13.43 and 25.00 pass, so the script does not force either to change.
  - One APPROVED-PLAN-SHA256 line equal to bdf90944…86c5. Missing; the 4 existing lines are other plans.
  - `.meta` must say revision=HEAD and dirty=false.
  - No plan maximum age check.
  - Identity: because admin-changes=2, deploy.sh refuses the deployment role. The human runs `scripts/deploy.sh --env dev --stack foundation --phase 14` with administrator credentials.
- 5. Leak check of `plan-foundation-3.txt`: 0 bare 12-digit numbers, 0 access key IDs, 0 emails, 0 JWTs. `<account-id>` appears 31 times. The VPC ID is present (not a secret).
ASSUMPTIONS: `terraform show` of a saved plan is read-only (it reads the plan's own state snapshot). The tracked tree and the plan checksum were unchanged after it ran.
RISKS:
- BUDGET-REMAINING-USD 25.00 is stale, since spending has happened, but deploy.sh does not catch that.
- An admin apply is not covered by the budget deny action.
- The missing deployment-role `iam:GetRole` stays carried to Phase 15.
- Nothing was applied, planned or written. The other stacks' resources keep billing.
MANUAL ACTION REQUIRED (human): add `APPROVED-PLAN-SHA256: bdf909445075edb39a680570662656011094955e5f4348209bf44f62d34d86c5` to human-gate.md, and refresh COST-ESTIMATE-USD and BUDGET-REMAINING-USD. Then apply foundation with administrator credentials through deploy.sh.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human's gate line, then the admin foundation apply, then the re-applies of the other stacks.

The github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
