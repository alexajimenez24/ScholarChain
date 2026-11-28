HARNESS: claude-code
MODEL: sonnet, effort medium (standard tier, .agents/models.json; running model ID claude-sonnet-5-5)

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 14 review of the step 09 diff, HEAD 8e62b2a: the IAM, token-validity and Java 17 items only
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: git status/diff/show; reads and greps; curl of public AWS docs, SAR JSON and provider v6.74.0 source into the scratchpad; `timeout 200s bash scripts/emr/test-scholarchain-step.sh`
TEST RESULTS: helper test 5/5 PASS, rc 0 (stub Javas; checks 4 and 5 only match script text). No sbt, terraform or AWS calls.
VALIDATION RESULTS: APPROVE. **No CRITICAL, no MAJOR.** Three MINOR. (V = checked in source or docs, not live AWS; I = inferred.)
Sources: SAR = https://servicereference.us-east-1.amazonaws.com/v1/<svc>/<svc>.json; TF = https://github.com/hashicorp/terraform-provider-aws/tree/v6.74.0/internal/service
- MINOR-1, infra-engineer, deployment-iam/main.tf:896-901. Removing GetNamespace's tag condition is not shown to be needed. TF private_dns_namespace.go sends Tags in the create call, waits on GetOperation, and only then calls GetNamespace (V). The deploy log denies only GetOperation. So any untagged or foreign namespace in this account and Region becomes readable. Failing input: GetNamespace on another project's namespace is now allowed. Impact: small, read-only. That the tag condition would match after create is I.
- MINOR-2, infra-engineer, main.tf:754-759. The alarm scope for DescribeAlarms is unproven. SAR gives it the `alarm` resource type (V). AWS's ECS example grants PutMetricAlarm, DescribeAlarms and DeleteAlarms on "*" (V): https://docs.aws.amazon.com/autoscaling/application/userguide/security_iam_id-based-policy-examples.html . I found nothing saying which ARN AWS checks when Application Auto Scaling describes alarms. If it checks alarm:* or "*", the three scaling policies fail with AccessDenied (fails closed; I). The API reference requires "*" only to return composite alarms: https://docs.aws.amazon.com/AmazonCloudWatch/latest/APIReference/API_DescribeAlarms.html
- MINOR-3, infra-engineer, scholarchain-step.sh:300 (line predates this diff). The CLI's exit code is not passed through. `die` always exits 1, although line 19 says the CLI's code is the step's code. Input: CLI exits 3 or 124, the step exits 1. It stays a failure, and the real code appears only in the message (V, by reading).

1. IAM
- DescribeUserPoolDomain on "*" with aws:RequestedRegion: needed (TF domain create, read and delete waiters; the logged denial). SAR lists no resource type and no service key, so this is as tight as documented keys allow (V). Moving it out of the tag statement is right.
- DeleteUserPoolDomain: needed to replace the tainted domain. SAR gives resource `userpool`, which supports aws:ResourceTag (V). The Describe denial on "*" does not suggest Delete is checked there. CreateUserPoolDomain has the same resource type and sits in the same statement (line 871). The log shows the failure only in the create waiter, so Create passed under userpool/* with the tag condition (I, strong). Delete itself has never been observed.
- GetOperation without a tag condition: needed (logged denial on a namespace ARN; also used by the delete waiter). SAR resources are exactly `namespace` and `service`, with no action condition key, so the ARN list is right (V). Only the resource-tag key applies. `StringEqualsIfExists` on it might exclude differently tagged resources, but how AWS would evaluate that here is untested (I). service/* does nothing for GetNamespace and is there for GetOperation.
- DeregisterInstance, tagged service/*: needed only for destroy. TF service.go with force_destroy lists instances, then deregisters them. SAR gives resource `service` with aws:ResourceTag (V). The ServiceArn key would be no tighter, as IDs are unknown in advance. The permissions page also lists Route 53 health-check actions (V): https://docs.aws.amazon.com/cloud-map/latest/dg/cloud-map-api-permissions-ref.html . Leaving them out because these services use custom health checks is reasonable but unobserved (I).
- Target-tracking alarms: the three actions match AWS's ECS example. TF appautoscaling/policy.go makes no CloudWatch calls found by grep, so the need comes from the AWS docs. The AWS CLI example shows names `TargetTracking-service/<cluster>/<service>-AlarmHigh-<uuid>`, and the cluster name is scholarchain-<env>, so the ARN pattern matches (V). https://docs.aws.amazon.com/cli/latest/reference/application-autoscaling/put-scaling-policy.html . For DescribeAlarms evaluation see MINOR-2.
- I saw no evidently missing action for the Cognito domain and client, Cloud Map or scaling alarms (I; not a call-by-call audit).

2. Token validity (edge.tf:103-111, variables.tf:161-181): no finding.
- Access and ID 60 minutes are within 5 minutes to 1 day; refresh 30 days is within 60 minutes to 10 years. Units are valid. TF user_pool_client.go validators have the same limits, with a refresh maximum of 315360000 s, exactly 3650 days (V). https://docs.aws.amazon.com/cognito-user-identity-pools/latest/APIReference/API_TokenValidityUnitsType.html
- The variable limits stay within those ranges.
- I found no rule linking access, ID and refresh values in the API pages, refresh-token guide or provider validators. That none exists server-side is I; defaults satisfy refresh > access and ID. Settings allow access 1440 minutes with refresh 1 day (equal), which is untested.
- I saw no conflict with ALLOW_REFRESH_TOKEN_AUTH (a valid value), client_credentials (must be the only OAuth flow, as here) or revocation (I). The cause of the original error is still I until Cognito accepts a create.

3. Java 17: no fail-open path.
- **Mismatch:** the configured release is `emr-spark-8.0.0` (environments/dev/compute.json:7, compute/variables.tf:71, used at pipeline.tf:125), not EMR 7.x. Instance type is m6g.xlarge. I judged against 8.0.0.
- Its release page shows Spark 17; Livy 17, 11, 8; Hadoop 17, 11, 8 (V): https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-spark800-release.html
- `/usr/lib/jvm/jre-17` appears in the Hadoop override example (V), but I did not establish that the example applies to 8.0.0: https://docs.aws.amazon.com/emr/latest/ReleaseGuide/configuring-java8.html
- The only launch uses "$java_bin". If none is found, `|| die` stops before the jar download, with no PATH fallback. "1.8.0" parses as 1, and "17-ea" or unreadable output is rejected. The `|| true` on the probe still requires a version of 17. The IFS setting does not affect the home-list split. SC_JAVA17_HOMES is not an allowed configuration word; an inherited variable could change the homes, but each must still report 17. A failing CLI sets rc through pipefail, so the step fails (MINOR-3).
- Not verifiable without a node: that jre-17 or either Corretto directory exists on 8.0.0 arm64, the real version banner, and the cause of PATH java being 8 (the failed run is reported evidence). If no path matches, it fails closed, but only at the load step, after the earlier paid stages.

ASSUMPTIONS: the current public docs reflect AWS behaviour; the step 09 report was treated as claims only.
RISKS: not reviewed: README.md, check.sh, both tftest files, other IAM statements and guard denies, managed policy size limits, the author's sbt and terraform results, the stray `--model-id` and `--region` files. Nothing ran against live AWS or a node. DeleteUserPoolDomain, MINOR-2 and the Java paths can only be settled there.
MANUAL ACTION REQUIRED: none from this review
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: human decision on the MINORs, then human commit. No repair brief, since nothing is CRITICAL.

Note: the aws-api MCP server, which the reviewer did not use, is reaching end of development. Migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
