HARNESS: claude-code
MODEL: opus, effort high (deploy-engineer tier high, `.agents/models.json`)

STATUS: COMPLETE. Read-only inventory done. I ran no apply, plan, deploy.sh, rollback.sh, smoke test, init, state write or AWS write, and edited no file.
OWNER: deploy-engineer
WORK ORDER: Phase 14 step 08: read-only inventory of the partially applied app stack (plan 0296ceff…).
FILES CREATED: none. FILES MODIFIED: none. No release record was written; releases/ holds only .gitkeep.
COMMANDS RUN: git rev-parse HEAD and git status, before and after (8e62b2a7…, only `?? docs/agent-runs/phase-14/`). `timeout 3m terraform -chdir=infra/stacks/app state list`. `timeout 3m terraform … show -json`, piped to `python3 -I` that printed addresses and taint flags only. The stack was already initialized by deploy.sh at 17:13, so I ran no init. grep scans of deploy-app.txt and of the scripts and Terraform. aws-api MCP calls with `--profile scholarchain-deploy`, all of which succeeded: s3api list-objects-v2 (state prefix), cognito-idp describe-user-pool, servicediscovery list-namespaces and list-operations, ec2 describe-nat-gateways, describe-addresses, describe-vpcs, describe-vpc-endpoints, describe-network-interfaces and describe-instances, ecs describe-clusters, apigatewayv2 get-vpc-links and get-apis, emr list-clusters --active, ecr describe-images ×3.
Denied, no workaround tried: cognito-idp ListUserPools, DescribeUserPoolDomain and ListUserPoolClients; servicediscovery GetNamespace; route53 ListHostedZones and ListHostedZonesByVPC; ecs ListClusters, ListServices and ListTasks; elbv2 DescribeLoadBalancers; cloudtrail LookupEvents.
TEST RESULTS: not run (no source change).
VALIDATION RESULTS:
- (1) State: 15 managed resources. apigatewayv2_api, stage.default and vpc_link; 4 log groups; cognito_resource_server; cognito_user_pool; cognito_user_pool_domain (TAINTED); ecs_cluster; eip.nat[0]; iam_role_policy.execution; nat_gateway[0]; route.private_default[0].
  - Not in state: the user pool client, the Cloud Map namespace, and the 45 resources the apply never attempted (62 planned, 14 completed, 3 errored).
  - Lock: none left. The only object under the state prefix is terraform.tfstate (modified 23:17:19Z), with no .tflock (S3-native locking, `use_lockfile`). No terraform CLI process is running.
- (2) Orphans:
  - Cognito domain: it EXISTS in AWS (the user pool's Domain field names it) and is tainted in state. The next app apply replaces it: destroy, then create under the same name, which comes from a hash of the pool ID (edge.tf:80).
    - That replacement needs DescribeUserPoolDomain and DeleteUserPoolDomain to be allowed on resource `*`.
    - Inference from deployment-iam/main.tf:850-865 and the error text: these actions sit in a statement scoped to `userpool/*` with an `aws:ResourceTag` condition, but AWS evaluated DescribeUserPoolDomain on `*`, so that statement can never match.
  - User pool client: CreateUserPoolClient failed synchronously with a 400, so I infer nothing was created. I could not verify it (ListUserPoolClients denied).
  - Cloud Map namespace ns-jy5h6xmgqv5qzuuv: UNVERIFIED. About 8 min after the failure, ListNamespaces and ListOperations (all statuses) both returned empty, and GetNamespace, Route 53 and CloudTrail were denied.
    - GetOperation and GetNamespace sit in the same tag-conditioned statement (main.tf:862-863).
    - If the namespace or its private zone does exist, the next create fails with an already-exists or conflicting-domain error. Someone with read access (admin) would have to check it, and then delete or import it. Import is blocked for agents, and no approved script does it.
  - Probably also uncovered by the deployment role, not checked by me: the async namespace create may need the caller's route53:CreateHostedZone, which is conditioned on route53:VPCs.
- (3) Billing now (Phase 12 prices read 2026-11-26, NOT re-read; pricing is denied to the role; sources: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonVPC/current/us-east-2/index.csv, the AmazonEC2 and AmazonECS files, phase-12 agent-report.md:45, egress.tf:12):
  - NAT nat-0fe0d2c035ed4c40b: available since 23:15:08Z, $0.045/h plus $0.045/GB processed.
  - Its EIP (associated, public IPv4): $0.005/h.
  - ECS cluster scholarchain-dev: ACTIVE with 0 services, 0 running and 0 pending tasks, so $0. No task is failing or restarting.
  - VPC link tzo7yy (AVAILABLE, 2 managed ENIs) and the HTTP API: $0/h, billed per request.
  - Cognito: $0/h. Cloud Map: none listed. Load balancers: not checked (denied); the plan creates none.
  - 2 interface endpoints (emr, sqs; available, verified): $0.02/h.
  - Neptune: $0.161 to $0.402/h, from step 05; not re-verified, rds is denied.
  - EMR: 0 active clusters. EC2: 0 running instances.
  - Total ≈ $0.231 to $0.472/h. The app's share is $0.050/h.
- (3) Stop path: there is NO usable approved path for the app NAT now. Step 07's claim that "--window off parks the services" is wrong:
  - `sc_tf_plan_vars` (common.sh:274-290) adds no park toggle for app, and park_services comes only from the committed infra/environments/dev/app.json:6 (false). Parking needs an infra-engineer edit, so HEAD moves.
  - Any app plan also refreshes the tainted domain, which needs DescribeUserPoolDomain, so I expect it to fail until the IAM fix is applied in foundation (inference, not run).
  - rollback.sh does not apply: there are no services and no earlier images.
  - The only other ways are cleanup.sh (human only) or the repaired HEAD. Data and compute `--window off` plans are approved paths for Neptune and the endpoints, but they need a gate whose APPROVED-COMMIT equals HEAD.
- (4) deploy-app.txt, 426 lines:
  - Error lines: 401 (domain, AccessDenied), 408 and 414-417 (client, InvalidParameterException "Invalid range for token validity"), 419 (namespace GetOperation, AccessDenied), 425-426 (deploy FAILED step=apply, exit 1). There is no error beyond the 3 reported.
  - Apply counts: 17 "Creating...", 14 "Creation complete". There is no "Apply complete", ==> RELEASE or verify line.
  - Images: built, tagged 8e62b2a7c3521d9deffbd4671410046e39a3ed5e and pushed (lines 254-320). The digests match ECR live: query-service 9e03f6e5…7a, graph-service c690e7d4…64, embedding-worker 2f370e66…bd.
  - Leak scan: 0 twelve-digit numbers, 0 AKIA/ASIA keys, `<account-id>` 7 times. Line 417 contains the word "token" (an error text, no value). Lines 226-227 are a Docker warning that registry credentials are stored unencrypted in the local config (a path only, no value).
ASSUMPTIONS:
- Prices are not re-read.
- The IAM causes are read from the source policy and the error text; the policy actually deployed was not read.
- "The plan refresh would fail" is inferred, not run.
RISKS:
- About $0.231 to $0.472/h is billing until the human acts, about $5.5 to $11.3 per day.
- The namespace and hosted zone state is unknown.
- The tainted domain forces a replacement on the next app apply.
- Note for the orchestrator: the MCP output I received showed the account ID unredacted; I have not repeated it here.
- Not done: no fix, no plan, no cleanup.
MANUAL ACTION REQUIRED:
- Human: decide whether to stop the cost now with cleanup.sh or by human means, or to accept the hourly burn until the repaired HEAD is applied.
- Human, optional: with admin access, check Cloud Map namespaces and Route 53 private zones for dev.scholarchain.internal.
BLOCKED-ON OWNER: none for this inventory. Repair (a) goes to infra-engineer: DescribeUserPoolDomain, DeleteUserPoolDomain and the domain actions on `*`; GetOperation and GetNamespace without a tag condition the async namespace can satisfy; also cover the read and list calls the provider makes.
BLOCKED-ON EVIDENCE: deploy-app.txt lines 401, 414-417 and 419; deployment-iam/main.tf:850-865; common.sh:274-290; app.json:6.
NEXT GATE: infra-engineer repairs (a), (b) and (c), plus a source-controlled park option. Then sbt check, the human's commit, a foundation plan and apply, and an app replan at the new HEAD, where the tainted domain is replaced. The github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
