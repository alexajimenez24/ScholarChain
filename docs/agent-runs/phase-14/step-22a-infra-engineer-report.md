HARNESS: claude-code
MODEL: opus, effort high (high tier, .agents/models.json)

Saved by the orchestrator from the agent's hand-back.

Summary: the CreateHostedZone grant was attached in the live policy with the right VPC value, but a `Null route53:VPCs = false` condition ruled out the call Cloud Map makes. I removed that check for CreateHostedZone only and added four documented Cloud Map dependent actions. The foundation plan this needs must be applied with admin credentials: deploy.sh refuses it as scholarchain-tf. check.sh passed 8 of 8 gates, sbt check included. No separate `timeout 45m sbt check` was run because time ran out (see TEST RESULTS).

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 14 repair round 5. Find the root cause of the route53:CreateHostedZone denial (deploy-app-4.txt). Add, in one change, every missing deployment-role action for the remaining app resources and the observability stack, create, update and delete. Answer (a) and (b) read-only.

FILES CREATED: none

FILES MODIFIED:
- infra/modules/deployment-iam/main.tf (edge policy only)
- infra/stacks/foundation/tests/deployment_iam.tftest.hcl (2 new asserts)

ROOT CAUSE OF THE CreateHostedZone DENIAL
- Verified (live IAM, read-only, AWS_PROFILE=scholarchain-tf, which is the deployment role):
  - The edge managed policy is attached to scholarchain-dev-deployment. I read its ARN from list-attached-role-policies, then read the default version.
  - It contains Sid CreatePrivateZoneInProjectVpc: route53:CreateHostedZone on "*", with two conditions:
    - `ForAllValues:StringEquals route53:VPCs = "VPCId=vpc-0cfb39bb8f63d532b,VPCRegion=us-east-2"`
    - `Null route53:VPCs = "false"`
  - The VPC id equals the live scholarchain-dev-vpc (describe-vpcs).
  - So foundation was applied with this statement, the resource is right ("*"; the SAR lists no resource type for CreateHostedZone) and the value format matches the documented one (lowercase `VPCId=<id>,VPCRegion=<region>`).
- Verified: the error says "no identity-based policy allows". That is a missing Allow, not an explicit Deny, a permissions boundary or an SCP.
- Inferred, the only remaining explanation: Cloud Map creates the zone asynchronously (operation FAIL) with the caller's identity, and that request carries no route53:VPCs key. The `Null = false` check therefore fails.
  - The Route 53 guide and the SAR list route53:VPCs for CreateHostedZone, but they do not say a call made by Cloud Map fills it in.
  - I could not confirm this from CloudTrail: `cloudtrail:LookupEvents` was denied to the deployment role ("no identity-based policy allows the cloudtrail:LookupEvents action"). I did not work around it.
  - The aws-api MCP could not use the scholarchain-tf profile ("Error when retrieving credentials from custom-process"), so the live reads used the shell aws CLI with that profile.
- Fix: CreateHostedZone keeps `ForAllValues:StringEquals` on the project VPC and loses the Null check.
  - Per IAM rules, ForAllValues is true when the key is absent. A request that names VPCs must name only the project VPC.
  - Association (Associate/DisassociateVPCWithHostedZone) keeps both checks, because neither Terraform nor Cloud Map calls it.
  - Residual: if Cloud Map does send the key but in some other format, this round fails again. That is not verifiable from the docs.

ADDED OR CHANGED ACTIONS

| Action | Scope | Needed by (operation) | Doc source |
|---|---|---|---|
| route53:CreateHostedZone (changed: Null condition removed) | "*" (no resource type), ForAllValues route53:VPCs = project VPC | aws_service_discovery_private_dns_namespace create (Cloud Map CreatePrivateDnsNamespace) | https://docs.aws.amazon.com/cloud-map/latest/dg/cloud-map-api-permissions-ref.html ; https://docs.aws.amazon.com/service-authorization/latest/reference/list_route53.html ; https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/specifying-conditions-route53.html |
| route53:GetHealthCheck | arn:aws:route53:::healthcheck/* (no account, Region or tag key exists for this type) | aws_service_discovery_service update and delete (Cloud Map UpdateService; DeregisterInstance through force_destroy) | cloud-map-api-permissions-ref.html ; list_route53.html |
| route53:UpdateHealthCheck | healthcheck/* | same | same |
| route53:DeleteHealthCheck | healthcheck/* | same, plus cleanup.sh destroy | same |
| servicediscovery:UpdatePrivateDnsNamespace | namespace/*, existing aws:ResourceTag project-tag condition (statement TaggedPoolsAndNamespaces) | namespace in-place update | list_servicediscovery.html ; cloud-map-api-permissions-ref.html (its route53:ChangeResourceRecordSets is already granted, name-scoped) |

Deliberately NOT added: route53:CreateHealthCheck.
- It has no resource type, so it would have to be "*".
- It creates a billable health check.
- The Cloud Map docs list it for RegisterInstance (done by the ECS service-linked role, not the caller) and UpdateService.
- These services use health_check_custom_config only (app main.tf:273), so Cloud Map has no Route 53 health check to create.
- If AWS ever asks for it on UpdateService, that is a new item for the human.

APIs CHECKED AND FOUND ALREADY COVERED
- Cloud Map CreatePrivateDnsNamespace:
  - servicediscovery:CreatePrivateDnsNamespace and TagResource (RequestTag).
  - route53:GetHostedZone (HostedZoneReadAndDelete) and route53:ListHostedZonesByName (edge NoResourceType).
  - ec2:DescribeVpcs and ec2:DescribeRegions (network ec2:Describe* on us-east-2).
  - GetOperation and GetNamespace (no condition).
- Cloud Map CreateService: the SAR requires namespace* and service*. namespace/* is allowed with ResourceTag (the namespace carries the default tags) and service/* with RequestTag.
- Cloud Map GetService, UpdateService, DeleteService, DeleteNamespace, ListInstances, DeregisterInstance: covered. The zone's delete side is covered by route53:DeleteHostedZone, ListResourceRecordSets, GetChange and ChangeResourceRecordSets (namespace record names).
- ECS CreateService: the SAR API-operations table lists ecs:TagResource (granted) and iam:PassRole (not used: no role is passed). UpdateService, DescribeServices and DeleteService are granted. ecs:DeregisterTaskDefinition and DeleteTaskDefinitions are granted for the task-definition replacements.
- Application Auto Scaling:
  - RegisterScalableTarget, DeregisterScalableTarget, PutScalingPolicy and DeleteScalingPolicy are granted with the documented service-namespace condition.
  - The tag actions and the Describe actions are granted.
  - The dependent actions from the user guide's ECS policy are granted: ecs:DescribeServices and UpdateService, and cloudwatch:PutMetricAlarm, DescribeAlarms and DeleteAlarms on TargetTracking-service/<cluster>/*.
  - The ecs.application-autoscaling service-linked role is in ServiceLinkedRolesForUsedServices.
  - Source: https://docs.aws.amazon.com/autoscaling/application/userguide/security_iam_id-based-policy-examples.html and list_application-autoscaling.html.
- API Gateway v2 (CreateIntegration, CreateRoute, CreateAuthorizer, CreateStage and their deletes): apigateway:POST, PUT, PATCH, GET and DELETE on apis/*. The SAR's only dependent action is iam:PassRole when credentials are set; no credentials_arn is set (edge.tf). Source: list_apigatewayv2.html.
- CloudWatch metric alarms and dashboard: PutMetricAlarm, DescribeAlarms, DeleteAlarms and the tag actions on alarm:scholarchain-dev-*; PutDashboard, GetDashboard and DeleteDashboards on dashboard/scholarchain-dev-*. The names come from local.name = scholarchain-dev. alarm_action_arns defaults to [], so no SNS action is called and the observability stack has no SNS, budget or metric-filter resource. Source: list_cloudwatch.html.
- SSM PutParameter: its dependent ssm:AddTagsToResource is granted on /scholarchain/dev/*, as are GetParameter (data sources), DeleteParameter and ListTagsForResource. Source: list_ssm.html.
- Cognito domain, client and delete, log groups, inline role policies, NAT, EIP and route: these are earlier grants. They are in state or were created in apply 4, and were not re-derived this round.

NOT VERIFIABLE FROM DOCS
- Whether Cloud Map's own CreateHostedZone call carries route53:VPCs. This is the inferred root cause above.
- Whether ECS CreateService with service_registries makes any caller-credential Cloud Map call. My inference is that the ECS service-linked role does the registration; no doc page found within the time box.
- Whether Cloud Map's DeleteNamespace calls route53:DeleteHostedZone with the caller's credentials. It is granted anyway.

COMMANDS RUN
- `date -u` (03:51:39Z start, 04:17:10Z last check)
- Read-only AWS calls with AWS_PROFILE=scholarchain-tf: iam list-attached-role-policies, iam list-policy-versions, iam get-policy-version, sts get-caller-identity, ec2 describe-vpcs. All succeeded.
- cloudtrail lookup-events: DENIED, see above.
- `terraform fmt -check -recursive infra/` (exit 0)
- `timeout 10m terraform -chdir=infra/stacks/foundation test` (2 passed, 0 failed)
- `timeout 45m scripts/check.sh` (exit 0, "RESULT PASS: 8 of 8 gates passed at bc4d6715ed213e57c85ceef9a86a52f66310a2b1")

TEST RESULTS
- check.sh gates, all PASS: constitution, json, hooks, shell, schema, terraform, scripts (5 of 5), sbt.
- Terraform gate:
  - validate passed on all five stacks.
  - foundation tests: 2 passed (deployment_iam, with the 2 new asserts, and security_groups).
  - app tests: 3 passed.
- sbt gate (`sbt check` inside check.sh, 1042 s), "Passed" totals: 166, 133, 15, 39 and 240 (1 ignored). 0 failed, 0 errors.
- I did not run a second, standalone `timeout 45m sbt check`. The sbt gate of check.sh is that same `sbt check` run, and a second 17-minute run would not fit before 04:21Z.

VALIDATION RESULTS
- Stateful replacements: none. The change is an in-place IAM policy update.
- Plan counts, plan file and SHA-256: none from me. The work order has the human plan foundation; expect `aws_iam_policy.deployment["edge"]` update in place.
- IAM changes: deploy-edge only (5 rows above).
  - No guard, boundary or explicit Deny was changed.
  - Still 6 policies; the test asserts each is at most 6,144 characters, and it passes.
- High-cost resources: none added. Cost of the change: $0.
- Script gates: bash -n and shellcheck passed in check.sh; no script was changed.

ASSUMPTIONS
- The Cloud Map async call lacks route53:VPCs (inferred).
- Account values come from live reads that were redacted in output.

RISKS
- If the inferred root cause is wrong (key present but in another format), the namespace create fails again with the same message. The next step would then be CreateHostedZone on "*" with no condition, which is the human's call.
- Not done: no plan, apply, AWS write, commit or cleanup.
- The partial app state from apply 4 is unchanged: Cognito client, 3 task definitions, JWT authorizer and the replaced domain. No namespace or hosted zone was created (human-reported).

ANSWER (a): HEAD moves while compute stays at bc4d671
- plan.sh and deploy.sh for app and observability do not check the compute revision.
  - They need HEAD == the plan's revision, a clean tree and the gate's APPROVED-COMMIT.
  - After the apply, deploy.sh checks only `/scholarchain/dev/<that stack>/deploy/revision == HEAD`, plus the app images at HEAD.
  - For app, deploy.sh reads compute/ecr/* SSM values, which exist. It builds and pushes the images at the new HEAD.
- `run-bounded-pipeline.sh --finish` does NOT refuse.
  - The finish branch (lines 189-218) has no clean-tree, gate, HEAD or compute-revision check.
  - label_ok accepts any `run-...-<sha7>`.
  - The ECS scale to zero runs from the exit guard.
- Only START refuses. Line 323: `sc_die "compute stack is at $c_rev, HEAD is $HEAD_SHA: deploy compute first"`.
  - Smallest safe option without a code change: do not start a new run until compute is re-planned and deployed at the new HEAD. The compute plan should be only its deploy/revision SSM change.
- smoke-test.sh checks app/deploy/image-tag and the ECS images against `--expect-commit`, which defaults to HEAD. After the app deploys at the new HEAD this matches. It never reads the compute revision.

ANSWER (b): deploy.sh REFUSES this foundation plan as scholarchain-tf
- plan_summary.py counts every foundation change whose type is not in ROLE_APPLICABLE as an admin change. ROLE_APPLICABLE is aws_eip, aws_nat_gateway, aws_route, aws_vpc_endpoint, the two SG rule types and aws_ssm_parameter.
- So the aws_iam_policy update gives admin-changes >= 1.
- deploy.sh then fails as the deployment role (line 215): "this foundation plan has N change(s) the deployment role may not apply ... the human applies it with administrator credentials".
- Independently, guard NeverTouchTheGuards denies iam:* on the deploy-* policies to that role.
- Who may apply: the human, through `scripts/deploy.sh` with administrator credentials. With admin-changes > 0 and a non-deployment caller, it proceeds.

MANUAL ACTION REQUIRED
- The human plans foundation as admin, signs the plan SHA-256 and cost ($0) in the phase 14 human gate file, and applies it with admin credentials, not scholarchain-tf.
- Then the app plan goes to its own gate.
- Code-reviewer pass on this diff.

Proposed commit:
```
fix(infra): let Cloud Map create its private zone and clean up health checks

phase 14, infra-engineer
```

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: code-reviewer on this diff, then the human foundation plan and admin apply, then the app plan.

The aws-api MCP server is being deprecated; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
