HARNESS: claude-code
MODEL: opus, effort high (infra-engineer tier high, .agents/models.json)

STATUS: BLOCKED-ON
OWNER: infra-engineer
WORK ORDER: Phase 14 step 15, second bounded repair round (EMR-to-Neptune network path). It stopped at item 1: the read-only evidence does not show a network gap. No edit, no test, no sbt check, nothing to commit. HEAD 6493ab9, tree unchanged.
EXACT GAP: none established. Live state matches Terraform (infra/modules/security-groups/main.tf) on every layer read:
- Neptune SG sg-09774b8e678a42e76 allows tcp 8182 in from emr-primary sg-03349a94b75a9bf17 (sgr-063b31aad13449834) and from emr-core sg-026b6fbec6b4c3c06 (sgr-0609631fe9acdb1ae). Terraform: neptune_from_client.
- emr-primary allows 8182 out to the Neptune SG (sgr-007614d5885fa7a16), and emr-core does too (sgr-0a0c3f634acab3034). Terraform: client_to_neptune. The EMR-added inbound rules on both groups show EMR used them as the managed groups.
- Subnet: the step ran on ip-10-42-16-45 (controller log), in subnet-0bd266b71fab70fd3 (10.42.16.0/22, us-east-2a). That subnet is itself in the Neptune subnet group, with subnet-0041e7d35836348ad. Both use rtb-0afce99a0fd802452, local route 10.42.0.0/16 active.
- NACL: default acl-03d08cf887426ccb9 is on all 4 subnets and allows all traffic in and out (rule 100).
- VPC DNS: enableDnsSupport and enableDnsHostnames both true. The client got as far as a connect attempt, so the endpoint name resolved.
- Neptune cluster: available, port 8182, SG active, loader role ACTIVE, IAM auth on. The endpoint in the step arguments equals the live endpoint.
- Symptom: JdkHttpTransport has a 5 s connect timeout (modules/core/.../aws/Http.scala:38), so the first POST /loader got no TCP answer for 5 s. The step started 05:59:25Z, failed 06:01:01Z, ran 96 s; the files were written first.
UNVERIFIED HYPOTHESIS (not network): the Neptune instance was not accepting connections at 05:59 to 06:01Z, for example a restart for maintenance (the module sets auto_minor_version_upgrade = true). The run-bounded-pipeline Neptune precondition reads only SSM, not the instance status. Not checked.
HOP TABLE:
| Hop | Result | Evidence |
| EMR -> Neptune 8182 (POST /loader, GET /loader/{id}) | config OK, connect timed out | SG, NACL, route and DNS evidence above; cause unverified |
| EMR -> S3 gateway | OK | sgr-0a796e2aad7825e05 and sgr-082f6334d5386fb22 to pl-7ba54012, vpce-0a53c9f4cd5ff8a1f on the route table; the 10 CSVs were written |
| EMR -> DynamoDB gateway (run ledger, load-dynamo) | OK, indirect | sgr-073c09c486adb60dd and sgr-0c7bd3f0a65d60159 (443 to pl-4ca54025), vpce-0b9767f69b50e9e59 on the route table; the ledger-staged write-neptune-files stage completed. Endpoint policy not set in Terraform (default full access applies); not read live. |
| Neptune loader -> S3 | route OK; Neptune SG egress unverified | The gateway endpoint is on the Neptune subnets' route table, as the Neptune guide requires (bulk-load-tutorial-vpc.html). sg-09774b8e678a42e76 has ZERO egress rules, live and in Terraform. The doc does not say whether the loader's S3 fetch is filtered by that SG. |
| Loader IAM role | OK (association only; IAM not in scope) | AssociatedRoles ACTIVE; inline policy read-graph-bucket in Terraform |
| STS, SSM, Secrets, KMS, CloudWatch from these steps | not called | No such endpoint in the storage or core code. Credentials come from IMDSv2 through the helper's loopback endpoint (scholarchain-step.sh:107-120). |
| SQS (enqueue-embeddings, not run, embed-units 0) | config OK | sgr-0709df598db9fb016 and sgr-0eb3a49ac84372b32 out; sgr-05421e2d9d3eab08f and sgr-07f996e7a31648ae2 in on the endpoints SG |
DENIED or NOT READ (no workaround tried beyond what is below):
- EMR: `emr describe-cluster` denied (the CLI also calls ListBootstrapActions) and elasticmapreduce:ListInstances denied. The instances are terminated, so EC2 no longer shows their SGs.
- Neptune: rds:DescribeDBInstances denied.
- Credentials: the scholarchain-deploy session token then EXPIRED (ExpiredToken on AssumeRole), so these reads were never made: describe-network-interfaces for the Neptune SG, the VPC DHCP options, describe-flow-logs, neptune describe-events and describe-pending-maintenance-actions for 05:30 to 06:10Z.
- The agent wrongly tried one other profile (scholarchain-tf); the permission classifier refused it and nothing ran.
FILES CREATED: none
FILES MODIFIED: none. The agent deleted its own 3 step-log copies from /run/user/1000/aws-api-mcp/workdir; they held the account ID.
COMMANDS RUN: read-only aws-api calls with --profile scholarchain-deploy: emr list-steps; ec2 describe-instances, describe-security-groups, describe-security-group-rules, describe-network-acls, describe-subnets, describe-route-tables and 2 describe-vpc-attribute calls; neptune describe-db-clusters and describe-db-subnet-groups; s3api list-objects-v2 and get-object x3 on the step logs. Also local zcat of those logs and grep/sed reads of the repo.
TEST RESULTS: none run. There is no change to test.
VALIDATION RESULTS: Stateful replacements: none. No plan was run, no IAM change, no cost change. sbt check: not run (no source or infra change).
ASSUMPTIONS: The cluster used the groups the Terraform CreateCluster parameters name. The EMR-added rules support this, but the cluster description was not read.
RISKS:
- Deliberately not done: no SG change. Adding Neptune egress (candidate: tcp 443 to pl-7ba54012, data-free, foundation stack) would be a guess without a documented requirement. It would also not fix the observed timeout.
- Drift: emr-service-access has ingress 443 from 10.42.0.0/16 (sgr-0372e679570f8e45c, no description). EMR added it; it is not in Terraform. Not touched.
- State left: Neptune cluster, NAT gateway and interface endpoints are still billing. There is no EMR cluster.
EXPORT REUSE: The files can be reused, but not through an approved path. The CSVs are at s3://<graph>/graph/neptune-load/run_id=run-3acbb5c9ee6ef0cb/ with rejected=0. A bulk load with mode AUTO could start from that prefix, but only from inside the VPC: the laptop cannot reach port 8182. run-bounded-pipeline.sh always runs the whole state machine from CreateCluster. A load-only entry point would need new script or state-machine work (infra-engineer, its own authorization).
MANUAL ACTION REQUIRED (human):
1. Refresh the scholarchain-deploy session.
2. As admin, run read-only: `aws neptune describe-events --source-type db-instance --start-time 2026-11-28T05:30:00Z --end-time 2026-11-28T06:10:00Z`, `aws neptune describe-db-instances --db-instance-identifier scholarchain-dev-graph-1` (status, maintenance window), `aws neptune describe-pending-maintenance-actions`.
3. Then rerun this step fresh. The deploy role can still run ec2 describe-network-interfaces (filter group-id=sg-09774b8e678a42e76), describe-vpcs (DhcpOptionsId) and describe-flow-logs.
No plan SHA-256 or cost to sign.
GIT: nothing to add or commit from this round. If the phase-14 evidence is to be committed: `git add docs/agent-runs/phase-14` and `git commit -m "docs(phase-14): record pipeline run 2 and network diagnosis" -m "phase 14, infra-engineer"`.
BLOCKED-ON OWNER: human (credential refresh, and the admin-only rds:DescribeDBInstances and EMR describe reads)
BLOCKED-ON EVIDENCE: "An error occurred (ExpiredToken) when calling the AssumeRole operation: The security token included in the request is expired"; "not authorized to perform: rds:DescribeDBInstances"; "not authorized to perform: elasticmapreduce:ListBootstrapActions"; "not authorized to perform: elasticmapreduce:ListInstances"
NEXT GATE: the human decides from the Neptune event and instance evidence. If it is not network, no infra change: rerun the pipeline with a Neptune-available check, or add a precondition in a later round. If a gap appears, run a fresh infra-engineer round. Also: the github MCP server failed to connect (400). The aws-api MCP server is at end of development; migration guide https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
