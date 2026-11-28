HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: BLOCKED-ON
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 11: plan only the foundation stack at HEAD 6493ab9, dev, us-east-2, and stop at READY-FOR-APPROVAL. That point was not reached: terraform plan exited 1, so there is no plan checksum to approve.
FILES CREATED: `docs/agent-runs/phase-14/plan-foundation-2.txt`, 355 lines, written by plan.sh `--text-out` (the step 02 route). It holds the errored plan output and has no PLAN-SUMMARY or PLAN-SHA256 line. Outside the repo, plan.sh wrote an errored `~/.scholarchain/plans/dev/foundation.tfplan` (19:38) but no `.meta` file, because plan.sh deleted the old one first (line 164). deploy.sh cannot use it. The committed `plan-foundation.txt` is untouched.
FILES MODIFIED: none.
COMMANDS RUN:
- `git rev-parse HEAD` gave 6493ab9719ee1856f8c103d5fc777a9d6d783ab2. `git status --porcelain` showed only the two modified phase-14 files, plus the new text file afterwards.
- `timeout 5m bash scripts/plan.sh --env dev --stack foundation --text-out docs/agent-runs/phase-14/plan-foundation-2.txt --dry-run` passed every local check (inputs set, dirty=false), rc 0.
- The same command without `--dry-run` under `timeout 15m`, in the foreground, gave rc 1: `==> [plan] FAILED step=plan: terraform plan exited 1`.
- Read-only `aws ec2 describe-nat-gateways`, `describe-vpc-endpoints` and `describe-addresses`, and `aws emr list-clusters --active`, as the deployment role, all rc 0.
TEST RESULTS: sbt check was not run; no approved script needed it. The infra-engineer (step 09) reported it green before the commit.
VALIDATION RESULTS:
- Commit 6493ab9…, environment dev, region us-east-2, caller `assumed-role/scholarchain-dev-deployment`, account shown as `<account-id>`. No plan SHA-256, because the plan errored.
- Verbatim error: `Error: reading IAM Service Linked Role (arn:aws:iam::<account-id>:role/aws-service-role/elasticmapreduce.amazonaws.com/AWSServiceRoleForEMRCleanup): operation error IAM: GetRole, https response error StatusCode: 403 ... api error AccessDenied: User: arn:aws:sts::<account-id>:assumed-role/scholarchain-dev-deployment/... is not authorized to perform: iam:GetRole on resource: role AWSServiceRoleForEMRCleanup because no identity-based policy allows the iam:GetRole action` (with aws_iam_service_linked_role.emr_cleanup[0], main.tf line 98).
- Before the error, Terraform printed `Plan: 0 to add, 3 to change, 0 to destroy`, but this is not a complete or approvable plan. The 3 changes:
  - deploy-edge, in place:
    - The tag-condition statement loses servicediscovery:GetOperation, servicediscovery:GetNamespace and cognito-idp:DescribeUserPoolDomain, and gains servicediscovery:DeregisterInstance. Its resources and conditions are unchanged (hidden).
    - New ReadNamespacesAndOperations: GetOperation and GetNamespace on `service/*` and `namespace/*` in this account and us-east-2, with no condition.
    - New DescribeDomainsNoResourceType: DescribeUserPoolDomain on `*` with aws:RequestedRegion=us-east-2.
  - deploy-runtime, in place: new TargetTrackingAlarmsOfProjectServices, which grants cloudwatch:PutMetricAlarm, DescribeAlarms and DeleteAlarms on `alarm:TargetTracking-service/scholarchain-dev/*`, with no condition. Nothing is removed.
  - SSM `/scholarchain/dev/foundation/deploy/revision`, in place: 8e62b2a… -> 6493ab9….
- Compared with what the author expected (2 policies): the IAM changes match the step 09 report exactly. The third change, the revision parameter, is not in the step 09 diff. It is explained by the HEAD move (step 02 saw the same), so it is not drift.
- Stateful resources, destroys and replacements: none in the partial plan. The service-linked role was not refreshed, so its drift is unknown.
- Leak scan of the text file: no 12-digit number, access key ID, email address or JWT. It does contain the VPC ID (not a secret).
- Cost once applied: foundation is about $0/h (step 02 resource types, Phase 12 figure; not re-verified). This change adds $0/h, since IAM policy and Standard SSM updates are free.
- Billing now (read-only):
  - Observed: 1 NAT gateway available, 1 Elastic IP, 2 interface endpoints available, 2 gateway endpoints (free), no active EMR cluster.
  - Neptune is UNVERIFIED: AccessDenied on rds:DescribeDBInstances and rds:DescribeDBClusters. Step 05 says it is billing.
  - Rates from AWS public pricing, recalled and not re-read today (2026-11-27): NAT $0.045/h plus data, public IPv4 $0.005/h, interface endpoint about $0.01/h per AZ (AZ count not checked).
ASSUMPTIONS: The AccessDenied comes from a fixed policy, not a passing fault, so I did not retry it. In step 02 the stack was empty, so no refresh needed GetRole.
RISKS:
- Nothing was applied and no AWS write was made. HEAD did not move.
- The step 02 `foundation.tfplan` and its `.meta` file were replaced by plan.sh with an errored, meta-less plan. That plan was already applied, so nothing is lost.
- The aws-api MCP calls failed: profile `scholarchain-readonly` not found (the step 04 deviation).
- A shell error message showed the raw account ID in my session only. It was redacted in the later call and is in no file.
- NAT, EIP, the endpoints and probably Neptune keep billing.
MANUAL ACTION REQUIRED (human), choose one:
- (a) Plan foundation yourself with administrator credentials (same command, admin AWS_PROFILE, same TF_VAR_* inputs). You already apply foundation as admin.
- (b) Have infra-engineer give the deployment role iam:GetRole on the EMR cleanup service-linked role. This is an IAM change in foundation itself, so it still needs one admin apply.
BLOCKED-ON OWNER: human (admin-credential plan); infra-engineer if you choose (b)
BLOCKED-ON EVIDENCE: the verbatim error above; plan.sh rc 1 at `==> [plan] FAILED step=plan`.
NEXT GATE: a complete foundation plan with a PLAN-SHA256, then your gate line and admin apply.

The github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
