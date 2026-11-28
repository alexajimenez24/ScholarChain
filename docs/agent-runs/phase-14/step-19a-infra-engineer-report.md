HARNESS: claude-code
MODEL: opus 5.5, effort high (infra-engineer high tier per .agents/models.json)

The human's diagnosis is right. The Neptune group (sg-09774b8e678a42e76) has 4 ingress rules on tcp 8182 and no egress rules at all. I added one egress rule, tcp 443 to the S3 prefix list, plus a Terraform test for it. `scripts/check.sh` passed all 8 gates, including `sbt check` with 1172 tests passed. The other loader prerequisites I could check are met. Nothing outside the authorized scope is needed.

**Decision for the human:** the expected foundation plan has no admin changes (admin-changes=0). Because of that, `deploy.sh` refuses to apply it with admin credentials, so the human must **plan as admin but apply with `AWS_PROFILE=scholarchain-tf`** (exact commands under MANUAL ACTION REQUIRED).

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 14 step 19a, repair round 4: Neptune security group egress for the bulk loader (HEAD 48e171a1cf85c8b710da00cbee71233ebbae9d2e).

FILES CREATED:
- infra/stacks/foundation/tests/security_groups.tftest.hcl: offline test (mock provider, apply mode, no AWS call). It asserts that `neptune_to_s3` belongs to the neptune group and allows tcp 443 to `var.s3_prefix_list_id` only, with no CIDR or group target. It also checks every egress rule in the module: exactly 1 belongs to the neptune group, and none of those is all-traffic, a CIDR, a group or a non-S3 prefix list. Neptune ingress must stay 4 rules on tcp 8182 with no CIDR.

FILES MODIFIED:
- infra/modules/security-groups/main.tf: new resource `aws_vpc_security_group_egress_rule.neptune_to_s3` (security_group_id = aws_security_group.this["neptune"].id; ip_protocol tcp; from_port 443; to_port 443; prefix_list_id = var.s3_prefix_list_id). Also a header note on the flow with the documentation quotes, and the `s3_prefix_list_id` description changed to "EMR and Neptune egress". No other resource changed.

COMMANDS RUN (all observed to succeed):
- `AWS_PROFILE=scholarchain-tf` read-only calls; caller assumed-role/scholarchain-dev-deployment: sts get-caller-identity; ec2 describe-prefix-lists (pl-7ba54012); neptune describe-db-clusters --db-cluster-identifier scholarchain-dev-graph; neptune describe-db-subnet-groups; ec2 describe-route-tables, describe-vpc-endpoints, describe-security-group-rules, describe-security-groups, describe-network-acls; iam get-role, list-role-policies, list-attached-role-policies, get-role-policy, get-policy, get-policy-version (boundary); s3api get-bucket-encryption, get-bucket-policy, get-bucket-location, list-objects-v2, head-object (one load CSV); s3 cp of the load manifest JSON to stdout; ssm get-parameter /scholarchain/dev/data/neptune/loader-role-arn.
- One read failed: the wildcard `rds:DescribeDBClusters` was AccessDenied. The call by cluster identifier then succeeded.
- Not used: the aws-api MCP server (its profile could not be confirmed) and admin credentials.
- Terraform on foundation: `timeout 300s terraform fmt -check -recursive -diff infra`; `terraform -chdir=infra/stacks/foundation init -backend=false -lockfile=readonly`; `validate`; `test`.
- Mutation check on a scratch copy (repository untouched).
- `python3 -I scripts/lib/plan_summary.py --stack foundation` on a synthetic plan JSON of the expected changes.
- `timeout 75m scripts/check.sh` (contains `timeout 45m sbt -batch check`). sbt takes about 24 minutes, longer than the tool's 10-minute foreground limit, so it ran as a harness background task. I started nothing else and waited for its exit notice.

TEST RESULTS:
- foundation `terraform test`: 2 passed, 0 failed (deployment_iam, neptune_egress).
- Mutations: 5 of 5 caught by assertion failures, not crashes; the unmutated baseline passed: port 80; CIDR 0.0.0.0/0 instead of the prefix list; extra neptune 443-to-0.0.0.0/0 rule (via https_clients); DynamoDB prefix list; rule moved to another group.
- `scripts/check.sh`: RESULT PASS, 8 of 8 gates, at 48e171a: constitution, json (9 files), hooks, shell (19 files pass bash -n, 17 pass shellcheck), schema, terraform, scripts, sbt.
  - terraform gate: fmt clean; all 5 stacks validate; foundation tests 2 passed, app tests 3 passed.
  - sbt: 11 test summaries, 1172 passed, 0 failed, 1 ignored. markTestRun touched; total time 1435 s.

VALIDATION RESULTS:

1. Stateful replacements: none expected. Only a new security group rule and the revision SSM parameter change. Neptune, its subnet group and the security group itself are untouched.

2. Network requirements from current AWS docs (read 2026-11-28):
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-data.html#bulk-load-prereqs-s3: "The Neptune loader requires a Gateway VPC endpoint for Amazon S3." It also says to select "the route tables that are associated with the subnets related to your cluster".
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-tutorial-vpc.html: "find the subnets in your cluster's DB subnet group ... Select every route table that your cluster's subnets use."
- https://docs.aws.amazon.com/vpc/latest/privatelink/gateway-endpoints.html (Security): "The security groups for these instances must allow traffic to and from the service." The example outbound rule is prefix_list_id / TCP / 443. The page adds: "The network ACLs for the subnets ... must also allow traffic to and from the service."
- https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html: "If your security group has no outbound rules, no outbound traffic is allowed." Also: "Security groups cannot block DNS requests to or from the Route 53 Resolver."
- https://docs.aws.amazon.com/neptune/latest/userguide/bulk-load-tutorial-chain-roles.html: "The Neptune loader requires a VPC endpoint for AWS STS when you are chaining IAM roles." Not needed here: the loader request sends one role ARN (NeptuneAdapters.scala, `iamRoleArn`), so there is no chain.
- No document requires anything else network-wise: no KMS or STS endpoint, and nothing that costs money. So nothing beyond the one rule was added.
- The docs do not explain "Dependency Timeout" (load-api-reference-load-errors.html does not list it). Linking it to the missing egress is an inference that matches the docs, not a documented mapping.

3. Live checks (read-only):
- pl-7ba54012 is named "com.amazonaws.us-east-2.s3".
- The Neptune DB subnet group scholarchain-dev-neptune is Complete, with 2 subnets: subnet-0bd266b71fab70fd3 (us-east-2a) and subnet-0041e7d35836348ad (us-east-2b). Both are associated with route table rtb-0afce99a0fd802452, which has an active route pl-7ba54012 -> vpce-0a53c9f4cd5ff8a1f. It also has pl-4ca54025 to the DynamoDB endpoint and 0.0.0.0/0 to a NAT.
- vpce-0a53c9f4cd5ff8a1f: Gateway type, com.amazonaws.us-east-2.s3, state available, attached to that route table.
- The Neptune subnets use the default NACL (acl-03d08cf887426ccb9): rule 100 allows all traffic in and out.
- The Neptune security group has 4 ingress rules (8182 from the emr-primary, emr-core, query and graph groups) and 0 egress rules. This confirms the human's diagnosis.

4. Other loader prerequisites (read-only; all met or unverified, none NOT met):
- S3 gateway endpoint policy allows the reads: MET (Allow, Principal *, Action *, Resource *).
- Loader role attached to the cluster: MET. Cluster scholarchain-dev-graph is available, engine 1.4.8.1. AssociatedRoles holds scholarchain-dev-neptune-loader, Status ACTIVE, the same ARN as SSM data/neptune/loader-role-arn.
- Loader role trust policy names rds.amazonaws.com: MET (sts:AssumeRole with an aws:SourceAccount condition).
- Loader role can Get/List the graph bucket: MET. Inline policy read-graph-bucket allows ListBucket and GetBucketLocation on the bucket and GetObject on its objects. The workload permissions boundary allows the same on scholarchain-dev-*. No managed policies attached.
- KMS: MET (not applicable). Bucket default encryption is AES256 (SSE-S3, SSE-C blocked), and the load CSV checked (nodes-Researcher.csv) is AES256. No kms:Decrypt grant or key policy is needed.
- Bucket policy does not deny the endpoint path: MET. Its only statement is DenyInsecureTransport; no aws:SourceVpce condition.
- Bucket is in the cluster's Region: MET (us-east-2).
- Load files present: MET. 10 CSVs under graph/neptune-load/run_id=run-0d7edcabde38565a/.
- No other documented outbound need: MET as far as the docs say. DNS is not filtered by security groups, connection tracking allows replies to the 8182 clients, STS is only for chaining.
- UNVERIFIED: that the loader's S3 client uses port 443 only. The docs' example rule is 443, and plain HTTP would be denied by the bucket policy anyway.

5. Expected foundation plan (an expectation, not a plan):
- `module.security_groups.aws_vpc_security_group_egress_rule.neptune_to_s3` will be created.
- `module.published.aws_ssm_parameter.string["deploy/revision"]` will be updated in place, from 6493ab9719ee1856f8c103d5fc777a9d6d783ab2 to the new commit.
- Plan: 1 to add, 1 to change, 0 to destroy. PLAN-SUMMARY add=1 change=1 destroy=0 replace=0 stateful-destroy=0 iam-changes=0 guard-changes=0 admin-changes=0.
- Basis: deploy-foundation-2.txt shows foundation was last applied at 6493ab9; `git diff --stat 6493ab9 48e171a -- infra scripts` is empty; the only infra change is this one resource, with no for_each; the SSM revision parameter is set from HEAD; plan_summary.py on the synthetic plan printed exactly the summary line above.
- If the real plan shows anything else, it is drift: do not sign it.
- Plan file and SHA-256: none from the agent. The human makes the plan, because the deployment role cannot plan foundation (iam:GetRole on AWSServiceRoleForEMRCleanup).

6. IAM changes: none.

7. Cost: $0/h. Security group rules are free, and same-Region S3 traffic through a gateway endpoint has no endpoint or data-processing charge. Prices were not re-read from pricing pages.

8. Script gates:
- plan_summary.py counts `aws_vpc_security_group_egress_rule` and `aws_ssm_parameter` as changes the deployment role may apply, so admin-changes=0.
- deploy.sh then calls `sc_require_deployment_role`, so the apply must run as scholarchain-dev-deployment.
- That role's network policy covers this rule: ec2:AuthorizeSecurityGroupEgress on the security group (it has the project and environment tags, checked live); the security-group-rule tags sent by default_tags; TagOnCreate for ec2:CreateTags; ec2:Describe*; SsmProjectParameters for the SSM parameter.
- Service Authorization Reference (list_ec2.html): AuthorizeSecurityGroupEgress authorizes against security-group* and security-group-rule only, not the prefix list.
- No script was changed.

ASSUMPTIONS:
- The loader reaches S3 over HTTPS on 443.
- `terraform apply` of a saved plan does not refresh resources, so the deployment role will not hit the iam:GetRole denial that blocks its plan. Believed, not verified live.
- Foundation's live state still matches the 6493ab9 apply.

RISKS:
- Not done: no terraform plan, apply or deploy; no AWS write, commit or pipeline run; no edits to STATUS.md, MODULE.md, docs, the gate file or releases; no aws-api MCP calls; no admin profile.
- Not touched: the deployment role's carried gap (it cannot plan foundation); the `scripts/check.sh` header comment, which still lists the foundation tests as "deployment IAM" only.
- The tree has the 2 infra files uncommitted, plus the existing phase-14 evidence changes.
- If the deployment-role apply fails on a permission, deploy.sh has no admin path for an admin-changes=0 plan. Stop and escalate; never run a raw apply.
- The rule fixes the documented network gap. It does not prove that "Dependency Timeout" had no other cause, so the next run could still fail inside the loader (watch the loadId status).
- Compute needs a revision-only plan after the new commit.
- The new test covers this module's current egress resource names. A future new egress resource for Neptune would need to be added to the test's lists.

MANUAL ACTION REQUIRED:

1. Commit (human, draft):
```
git add infra/modules/security-groups/main.tf infra/stacks/foundation/tests/security_groups.tftest.hcl docs/agent-runs/phase-14
git commit -m "fix(infra): allow Neptune HTTPS egress to the S3 gateway endpoint for the bulk loader" -m "phase 14, infra-engineer"
```

2. Foundation plan, as admin (as for plan-foundation-3; TF_VAR_owner, TF_VAR_budget_alert_email and TF_VAR_state_bucket_name must be set, and the tree must be clean apart from evidence):
```
AWS_PROFILE=default scripts/plan.sh --env dev --stack foundation --text-out docs/agent-runs/phase-14/plan-foundation-4.txt
```
- Expect `==> PLAN-SUMMARY add=1 change=1 destroy=0 replace=0 stateful-destroy=0 iam-changes=0 guard-changes=0 admin-changes=0` and `PLAN-REVISION <new HEAD> dirty=false`.
- Sign `==> PLAN-SHA256` in the gate file as APPROVED-PLAN-SHA256, with APPROVED-COMMIT set to the new HEAD and the cost estimate for this apply at 0.00 against what remains.

3. Foundation apply, with the deployment role (deploy.sh refuses admin credentials for an admin-changes=0 plan):
```
AWS_PROFILE=scholarchain-tf scripts/deploy.sh --env dev --stack foundation --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-foundation-3.txt
```
- Expect "Apply complete! Resources: 1 added, 1 changed, 0 destroyed" and the revision verify OK.
- Optional read-only check afterwards:
```
AWS_PROFILE=scholarchain-tf aws ec2 describe-security-group-rules --region us-east-2 --filters Name=group-id,Values=sg-09774b8e678a42e76
```
  It should show exactly one egress rule: tcp 443 to pl-7ba54012.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: 19b code-reviewer (narrowed to this diff), then the human commit, the admin foundation plan, the gate line, the deployment-role foundation apply, a compute revision-only plan to READY-FOR-APPROVAL, and one 25k pipeline rerun.

Note: the aws-api MCP server is entering end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md. It was not used in this run.
