HARNESS: claude-code
MODEL: opus, effort high (infra-engineer tier high, .agents/models.json)

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 14 step 09, one bounded repair round: (a) deployment IAM, (b) Cognito token validity, (c) Java 17 for PipelineCli. HEAD is still 8e62b2a. Nothing was committed, planned or applied.
FILES CREATED:
- infra/stacks/foundation/tests/deployment_iam.tftest.hcl: offline plan test of modules/deployment-iam. It overrides the identity data sources and uses placeholder keys, so it makes no AWS call. It checks the 6,144-character limit, every new grant, that no waiter action has a tag condition, and that the guards are intact.
- infra/stacks/app/tests/app.tftest.hcl: mock-provider plan test. It checks the three token validities and units, and that out-of-range values are rejected.
- scripts/emr/test-scholarchain-step.sh: offline test of Java 17 selection, 5 checks, using stub Java homes.
FILES MODIFIED:
- infra/modules/deployment-iam/main.tf: the IAM additions listed below.
- infra/stacks/app/edge.tf: sets id_token_validity (60 min) and refresh_token_validity (30 days) explicitly.
- infra/stacks/app/variables.tf: access_token_minutes now validated to 5–1440; new refresh_token_days (default 30, validated to 1–3650).
- scripts/emr/scholarchain-step.sh: new java17_bin() that resolves the first home reporting major version 17 (/usr/lib/jvm/jre-17, then the Corretto 17 aarch64, x86_64 and plain directories) and fails hard if none is found, with no fallback to the java on PATH. pipeline-cli runs "$java_bin". New `java17` diagnostic command.
- scripts/check.sh: runs `terraform test` for stacks that have a tests/ directory, and a new `scripts` gate for the helper test (7 gates become 8).
- infra/README.md: the IAM scope table now lists the new grants with their sources.
IAM ACTIONS (all in foundation's deployment policies; checked against the Service Authorization Reference, read 2026-11-27):
- deploy-edge DescribeDomainsNoResourceType: cognito-idp:DescribeUserPoolDomain on "*" with aws:RequestedRegion=us-east-2. The reference lists no resource type for it. I removed it from the userpool/* tag statement, where it could never match.
- DeleteUserPoolDomain needs no change. The reference scopes it to userpool* with aws:ResourceTag, and the existing tag statement already grants it on the tagged pool.
- deploy-edge ReadNamespacesAndOperations: servicediscovery:GetOperation and GetNamespace on this account's and Region's namespace/* and service/*, with no condition. Both actions take namespace*, but the async create is polled before the namespace exists with its tags, so the tag condition failed. I removed both from the tag statement.
- deploy-edge tag statement: added servicediscovery:DeregisterInstance on service/* with the tag condition. force_destroy deregisters leftover instances.
- deploy-runtime TargetTrackingAlarmsOfProjectServices: cloudwatch:PutMetricAlarm, DescribeAlarms and DeleteAlarms on alarm:TargetTracking-service/scholarchain-dev/*. Target-tracking scaling policies create their alarms with the caller's rights (Application Auto Scaling user guide, "ECS services"; the alarm name format is from the AWS CLI example). This was missing; without it the 3 aws_appautoscaling_policy would fail.
- Checked and already covered:
  - Route 53 for the namespace create (Cloud Map permissions reference: CreateHostedZone with the route53:VPCs condition, whose format is verified, plus GetHostedZone, ListHostedZonesByName, ec2:DescribeVpcs and DescribeRegions).
  - The ECS service and task definition actions, and PassRole.
  - Application Auto Scaling, SSM, logs, API Gateway, EC2 NAT/EIP/route.
  - Service-linked roles: ECS and ECS auto scaling are allowed; Cloud Map and Route 53 need none.
- Not granted: route53 Get, Update and DeleteHealthCheck. They apply only to services with a Route 53 health check; ours use custom checks, and the health-check ARN has no scope key.
- Managed policy sizes in characters, measured with the placeholder account: edge 4033→4418, runtime 4928→5189; network 2303, data 3562, control 3104, guards 3753. All are under the 6,144 limit.
COMMANDS RUN:
- terraform fmt -check -recursive infra: rc 0.
- bash -n and shellcheck -x -P scripts on check.sh, scholarchain-step.sh and test-scholarchain-step.sh: OK.
- The helper test passed 5/5. Against a deliberately broken scratch copy it reports 3 FAIL.
- In a scratch copy of infra/ (the repo's .terraform and state untouched): init -backend=false -lockfile=readonly, then validate (foundation and app both valid), then terraform test (foundation 1 passed; app 3 passed). Against HEAD's files both tests fail, as they should.
- timeout 45m sbt check: success in 1238 s. Every suite passed (263, 48, 100, 119, 39, 123, 166, 31, 217 + 1 ignored, 15, 18), and markTestRun touched the marker.
TEST RESULTS: see COMMANDS RUN. Every new test failed on the old code and passes on the new code.
VALIDATION RESULTS:
- Stateful replacements: none. No plan was run.
- Expected app plan at the new HEAD (inferred, not verified): about 48 to add, 0 to change, 1 to destroy. The replaced resource is aws_cognito_user_pool_domain.this (tainted, no data); the user pool itself is kept. The other creates are the 47 resources not yet in state.
- Changes in the IAM policies: deploy-edge and deploy-runtime are updated in place.
- Cost: this change adds none. App billing resumes as in plan 0296ceff.
ASSUMPTIONS:
- Root cause of (b): with the units block set and the ID and refresh validities unset, Cognito rejected the range. Setting all three explicitly removes it either way.
- /usr/lib/jvm/jre-17 comes from the EMR Release Guide's JVM override example. The release page confirms emr-spark-8.0.0 ships Java 17, but I did not observe the path on a node; the Corretto directories are the fallbacks.
- `./--model-id` and `./--region`: origin unknown. They date from 17:32, after the app apply and around the human's Bedrock test; a mangled CLI command is likely, but unproven.
RISKS:
- Why the earlier namespace create failed is still UNVERIFIED. The policies look sufficient; GetOperation now lets the next apply show the real reason.
- The tftests run in each stack directory after check.sh's init -backend=false. A stack initialized only by deploy.sh needs init before `terraform test` (it reports "Module not installed").
- Not done (out of scope): a park or window option for app (the NAT and EIP keep billing), terminating the cluster after a failed step, refusing a duplicate start, and the observability stack (I read it and saw no gap; not checked call by call).
- State left: 15 app resources in state, the domain tainted, the NAT billing.
MANUAL ACTION REQUIRED:
- Human: delete or move ./--model-id and ./--region. deploy.sh counts untracked files (status --untracked-files=all), so they make the tree dirty and it will refuse.
- Human: commit. HEAD moves only through your commit:
  `git add infra/README.md infra/modules/deployment-iam/main.tf infra/stacks/app/edge.tf infra/stacks/app/variables.tf infra/stacks/app/tests/app.tftest.hcl infra/stacks/foundation/tests/deployment_iam.tftest.hcl scripts/check.sh scripts/emr/scholarchain-step.sh scripts/emr/test-scholarchain-step.sh docs/agent-runs/phase-14`
  `git commit -m "fix(infra): deployment IAM waiters, Cognito token validity, Java 17 for PipelineCli" -m "Add DescribeUserPoolDomain on *, untagged Cloud Map GetOperation/GetNamespace, DeregisterInstance and the target-tracking alarm rights; set every client token validity; run PipelineCli on Java 17. phase 14, infra-engineer"`
  - Including docs/agent-runs/phase-14 follows the earlier phase commits; drop it if this round's records are committed separately.
- After the commit:
  1. Plan and apply foundation with admin credentials. It is the only carrier of the deployment IAM; expect 2 policies changed in place.
  2. Re-plan app. The new HEAD means new image tags, so deploy.sh rebuilds and pushes the images. No ECS service exists yet, so nothing is replaced except the domain.
  3. Before the 25k pipeline rerun, apply compute: revision change only, because run-bounded-pipeline requires compute deploy/revision == HEAD.
  - The helper change (c) needs no stack change and no extra packaging: run-bounded-pipeline uploads the helper per HEAD.
  - Data and observability: no change needed.
- Each plan's SHA-256 and cost must be signed in human-gate.md.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Human commits, then foundation plan, gate and admin apply, then app plan at the new HEAD. Also: the github MCP server failed to connect (400), and the aws-api MCP server is at end of development; migration guide https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
