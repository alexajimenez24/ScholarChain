HARNESS: claude-code
MODEL: opus 5.5, effort high (deploy-engineer tier high, `.agents/models.json`)

Foundation is NOT APPLIED: the Neptune security group still has no egress rule. The compute plan is READY-FOR-APPROVAL with SHA-256 `5091c62cb0971adefe674c4047c79df429b8b60909feb413b8ef05f60f73a3d1`, bound to bc4d671. Nothing was applied.

STATUS: COMPLETE
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 20. Task A: read-only check of the live foundation state. Task B: plan only of the compute stack in dev (us-east-2), window on, at HEAD bc4d6715ed213e57c85ceef9a86a52f66310a2b1.
FILES CREATED: docs/agent-runs/phase-14/plan-compute-4.txt (113 lines, written by plan.sh). Outside the repo, plan.sh overwrote ~/.scholarchain/plans/dev/compute.tfplan and its .meta file. The old plan 3db1780… had already been applied.
FILES MODIFIED: none.

COMMANDS RUN (all output observed, every AWS call with AWS_PROFILE=scholarchain-tf, caller assumed-role/scholarchain-dev-deployment):
- git rev-parse HEAD; git status --short
- aws sts get-caller-identity; ec2 describe-security-group-rules for sg-09774b8e678a42e76
- ssm get-parameter for foundation and compute deploy/revision
- ls and sha256sum of ~/.scholarchain/plans/dev/
- `timeout 5m bash scripts/plan.sh --env dev --stack compute --window on --text-out docs/agent-runs/phase-14/plan-compute-4.txt --dry-run`: rc 0, every check PASS
- the same command without --dry-run under `timeout 15m`: rc 0
- sha256sum of the plan file; read of the .meta file; `terraform show -json` of the saved plan, parsed with python3 -I
- grep leak scan of the plan text
- emr list-clusters --active; ec2 describe-nat-gateways, describe-vpc-endpoints, describe-addresses; neptune describe-db-instances; ecs describe-clusters
- grep of infra/stacks/compute/*.tf, scripts/deploy.sh and scripts/run-bounded-pipeline.sh
- The aws-api MCP server and the admin profile were not used. No read was denied.

TEST RESULTS: sbt check not run (no source change).

VALIDATION RESULTS:
- Task A, NOT APPLIED. Evidence:
  - sg-09774b8e678a42e76 has 4 rules, all ingress (tcp 8182, from the emr-primary, emr-core, query and graph groups). It has 0 egress rules, so there is no 443 rule to pl-7ba54012.
  - SSM /scholarchain/dev/foundation/deploy/revision is still 6493ab9719ee…, version 2, last modified 2026-11-27 19:58 -06:00.
  - ~/.scholarchain/plans/dev/foundation.tfplan exists (written 13:34:23 local) and its sha256sum is 41532a59a3bec24792566399a8b6746adf2e8a41fb188e243ff028de13bed9b5, as in the plan text. It is still valid for the apply.
  - Cause: line 14 of the gate file is still `APPROVED-PLAN-SHA256: <plan sha256>`, so deploy.sh stopped at plan-check.
- Task B, the compute plan:
  - "Plan: 0 to add, 1 to change, 0 to destroy".
  - PLAN-SUMMARY add=0 change=1 destroy=0 replace=0 stateful-destroy=0 iam-changes=0 guard-changes=0.
  - Plan JSON: 43 resource_changes (42 no-op, 1 update), 0 resource_drift.
  - The only change is `module.published.aws_ssm_parameter.string["deploy/revision"]`, an update of insecure_value only, 48e171a1… -> bc4d6715….
- Binding: the .meta file reads env=dev, stack=compute, revision=bc4d671…, dirty=false, window=on, serving_manifest=none, created 2026-11-28T19:42:16Z, Terraform v1.17.2. The file sha256sum equals the .meta sha256 and the PLAN-SHA256 line.
- Valid after the foundation apply: yes, verified from the code, not by a re-plan.
  - Compute reads foundation only through SSM: vpc/id, subnets/private, sg/emr-primary, sg/emr-core, sg/emr-service-access, sg/endpoints (main.tf:40-66). Its other data sources are two IAM policy documents.
  - The foundation plan changes only foundation deploy/revision and adds one rule to the Neptune group. Compute reads neither.
  - deploy.sh checks only the stack's own deploy/revision (deploy.sh:232). The plan is bound to the compute state, which the foundation apply does not touch.
- Leak scan of plan-compute-4.txt: 0 twelve-digit numbers, 0 access key IDs, 0 emails, 0 JWT prefixes, 0 signed-URL parameters, 0 owner tags; 6 `<account-id>` placeholders; 0 drift, Warning or Error lines.
- Live state (read-only, about 19:45Z): EMR 0 active clusters; 1 NAT gateway and 1 EIP; interface endpoints emr-service-cell01 and sqs available; Neptune scholarchain-dev-graph-1 available (db.serverless); ECS scholarchain-dev ACTIVE, 0 running, 0 pending; compute deploy/revision 48e171a…, version 3.
- Cost:
  - Either apply adds $0 (one SSM String parameter, one security group rule).
  - Run-rate unchanged at about $0.231–0.472/h, about $5.5–11.3 per day: Neptune serverless $0.161–0.402, NAT $0.045, 2 endpoints $0.02, EIP $0.005. Resources confirmed live; prices are the step-13 price-file figures, not rechecked.
  - Gate: COST-ESTIMATE-USD 13.43 ≤ BUDGET-REMAINING-USD 21.50 ≤ 25.

ASSUMPTIONS: the saved-plan apply by the deployment role will not trip the foundation iam:GetRole denial (step-19a assumption, still not verified live).

RISKS:
- run-bounded-pipeline.sh checks only the compute revision (line 322), not foundation. A rerun before the foundation apply would start EMR and fail again at neptune-load. Apply foundation first.
- plan-foundation-4.txt (written by the human's plan) contains a person name in an `owner` tag (line 221). The agent suggests redacting it before commit; it did not edit it.
- Billing continues (about $0.23–0.47/h) until a window-off plan or cleanup.sh.
- Not done: no deploy.sh, apply, destroy, pipeline run, cleanup or AWS write; no releases/ record; no other file written; the gate file was not touched.

MANUAL ACTION REQUIRED (human, in order):
1. In the gate file, replace the placeholder line with `APPROVED-PLAN-SHA256: 41532a59a3bec24792566399a8b6746adf2e8a41fb188e243ff028de13bed9b5` and add `APPROVED-PLAN-SHA256: 5091c62cb0971adefe674c4047c79df429b8b60909feb413b8ef05f60f73a3d1`.
2. Apply foundation: `AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack foundation --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-foundation-4.txt; echo "exit ${PIPESTATUS[0]}"`. Expect "1 added, 1 changed, 0 destroyed", the revision OK, and one egress rule on the Neptune group (tcp 443 to pl-7ba54012).
3. Apply compute: `AWS_PROFILE=scholarchain-tf bash scripts/deploy.sh --env dev --stack compute --phase 14 2>&1 | tee docs/agent-runs/phase-14/deploy-compute-4.txt; echo "exit ${PIPESTATUS[0]}"`. Expect "0 added, 1 changed, 0 destroyed" and the revision OK at bc4d671.
4. Then the 25k pipeline rerun.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the human's gate lines, then the foundation apply and the compute apply, then one pipeline rerun.

Note: the github MCP server failed to connect (400); not needed. The aws-api MCP server (not used) is at end of development: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
