# Phase 14 run log

HEAD at phase start: `8e62b2a7c3521d9deffbd4671410046e39a3ed5e`. It must not move until every
apply is done.

Tasks, in order: for each stack (foundation, data, compute, app, observability) plan, human
approval, apply, verify. Then smoke test, deployment report, archive, one code-reviewer check.

Checkpoint note: `STATUS.md` is not edited until every apply is done, because any change
outside `docs/agent-runs/phase-14/` (and new files under `releases/`) makes the tree dirty
and `deploy.sh` refuses. This file is the checkpoint until then.

Orchestrator model: Sonnet 5.5 (below the high tier in `.agents/models.json`).

| Step | Agent | Harness | Model and effort | Start / end | Report | STATUS |
|---|---|---|---|---|---|---|
| 01 | deploy-engineer (foundation plan) | claude-code | opus, high | 2026-11-27 | step-01-deploy-engineer-report.md | BLOCKED-ON human: TF_VAR inputs and AWS session not set |
| 02 | deploy-engineer (foundation plan, rerun) | claude-code | opus, high | 2026-11-27 | step-02-deploy-engineer-report.md | COMPLETE: READY-FOR-APPROVAL foundation, plan 75ca42dbf92b68c6ddfd00ef5b5989c75b02484a4cb8204bfb3bf1ab313d51a6 |
| 03 | deploy-engineer (verify foundation, data plan) | claude-code | opus, high | 2026-11-27 | step-03-deploy-engineer-report.md | BLOCKED-ON human: Terraform cannot load the AWS profile chain; foundation verified |

Step 02 session: resumed in a fresh orchestrator session (Sonnet 5.5). `TF_VAR_owner`,
`TF_VAR_budget_alert_email`, `TF_VAR_state_bucket_name` and `AWS_PROFILE` are set (names
checked only, no values read).
| 04 | deploy-engineer (data plan, window on) | claude-code | opus, high | 2026-11-27 | step-04-deploy-engineer-report.md | COMPLETE: READY-FOR-APPROVAL data (window on), plan 518f738c01b523ceb92f7b40aa69f5d13eddfe9764215bdb8ab81f9846bd276c |
| 05 | deploy-engineer (verify data, compute plan) | claude-code | opus, high | 2026-11-27 | step-05-deploy-engineer-report.md | COMPLETE: data verified; READY-FOR-APPROVAL compute, plan 20900f402db746a467dc6c5e3ceff25dc4208eb57edf5b9beb7318df42af9efc |
| 06 | deploy-engineer (verify compute, smoke-data path, app plan) | claude-code | opus, high | 2026-11-27 | step-06-deploy-engineer-report.md | COMPLETE: compute verified; smoke data LOADABLE WITH conditions; app plan 1889bdaec61e98f71310d2d3300a56cb2b339c74d55c54931ae7b5cb3353b1e7 made, not recommended for apply (no serving manifest) |
| 07 | deploy-engineer (check pipeline results, app replan) | claude-code | opus, high | 2026-11-27 | step-07-deploy-engineer-report.md | COMPLETE: app plan 0296ceff3a1e395dca31dc764ce46089ef35716e8da917aad609c104c16a39b3 READY-FOR-APPROVAL; smoke query expected to abstain, so the evidence-backed gate item cannot be met |
| 08 | deploy-engineer (read-only inventory of the partial app apply) | claude-code | opus, high | 2026-11-27 | step-08-deploy-engineer-report.md | COMPLETE: 15 resources in app state, Cognito domain tainted, no lock; NAT and EIP billing; Cloud Map namespace unverified. Corrects step 07: `--window off` does NOT park app services |
| 09 | infra-engineer (bounded repair: IAM, token validity, Java 17) | claude-code | opus, high | 2026-11-27 | step-09-infra-engineer-report.md | COMPLETE (resumed run): three repairs made, `sbt check` passed (agent-observed); not committed, planned or applied |

Step 09 resume (fresh orchestrator session, Sonnet 5.5): the first step 09 agent left no
report and no tracked change (HEAD 8e62b2a, `git diff --stat HEAD` empty), so it is restarted
fresh under the same authorization. Human-reported (chat, 2026-11-27, admin credentials): no
Service Discovery namespace and no Route 53 hosted zone exists for dev.scholarchain.internal.
Nothing to delete or import; the next app apply can create it. This closes the UNVERIFIED
Cloud Map item of step 08. Two empty untracked files, `./--model-id` and `./--region`
(0 bytes, 17:32:01), are at the repository root; origin not established; not touched.

Step 09 orchestrator check: HEAD 8e62b2a; changed and new files outside phase-14 are the 9 the
report lists, plus the two stray files; IAM and app diffs read and match the report (script,
check.sh and README diffs not read); `.claude/.last-test-run` 18:18:19 is later than the
source edits. A pattern scan of this directory (12-digit numbers, access key IDs, email
addresses, JWT prefixes) found no match. No code-reviewer check of the repair diff was run.
Next: human commit, then the foundation plan at the new HEAD (compute and app follow).

Step 10 (human decision, chat, 2026-11-27): one fresh code-reviewer check before the commit,
narrowed to the deployment-iam diff, the token-validity change and the Java 17 lookup;
findings only, no repair round unless CRITICAL. This supersedes "No code-reviewer check"
above. Model: sonnet, medium (standard tier). Result: APPROVE, 0 CRITICAL, 0 MAJOR,
3 MINOR, carried unrepaired (`review-repair.md`). The configured EMR release is
`emr-spark-8.0.0`, not 7.x as the human's work order said.

Step 11: the human committed the repair, 6493ab9719ee1856f8c103d5fc777a9d6d783ab2 (the
chat message held the placeholder `<short SHA>`; the hash was read from git).
`human-gate.md` APPROVED-COMMIT equals HEAD. The stray files are gone. The human accepts
the 3 MINOR findings as recorded; none is repaired in Phase 14. Work order: plan
foundation at this HEAD and stop at READY-FOR-APPROVAL. HEAD stays at this commit until
the re-applies are done (this replaces the 8e62b2a statements below).

Step 11 result (deploy-engineer, opus high, `step-11-deploy-engineer-report.md`):
BLOCKED-ON. The foundation plan exited 1: the deployment role lacks `iam:GetRole` on
AWSServiceRoleForEMRCleanup, which refresh now reads because the role is in state
(`foundation.json` create_emr_service_linked_role=true). No plan checksum. The partial output
(`plan-foundation-2.txt`) shows 0 add, 3 change, 0 destroy: deploy-edge, deploy-runtime,
the revision parameter. Waiting on the human: plan with admin credentials, or a new repair.

Step 12: human-reported (chat, 2026-11-27), the human planned foundation with admin
credentials (`AWS_PROFILE=default`), text in `plan-foundation-3.txt`. The chat message held
the placeholder `<code>` for the exit code, so no exit code is recorded from the human.
- DEVIATION (human decision): the foundation plan at 6493ab9 was made by the human with
  admin credentials. `prompt.md` has deploy-engineer run `scripts/plan.sh`.
- CARRIED, Phase 15 / limitations: the deployment role lacks `iam:GetRole` on
  AWSServiceRoleForEMRCleanup, so it cannot plan foundation. Not repaired in Phase 14.
  To move into STATUS.md and the limitations document through documentation-engineer once
  the applies are done (editing them now would dirty the tree).

Step 12 result (deploy-engineer, opus high, `step-12-deploy-engineer-report.md`):
READY-FOR-APPROVAL foundation, plan
bdf909445075edb39a680570662656011094955e5f4348209bf44f62d34d86c5: 0 add, 3 change,
0 destroy, matching the repair diff. This apply adds about $0/h (prices not re-read).
Waiting on the human (no polling): gate line and admin apply.

Step 13: the human applied foundation with admin credentials; `deploy-foundation-2.txt` shows
"Apply complete! Resources: 0 added, 3 changed, 0 destroyed", the revision verify OK,
applied-at 2026-11-28T01:58:12Z. The chat message held the placeholders `<code>` and
`<number>`: no exit code is recorded from the human, and the budget figure is read from the
gate: BUDGET-REMAINING-USD 13.43 (human: Billing console minus a lag allowance),
COST-ESTIMATE-USD 13.43. Work order: verify foundation, plan compute, stop at
READY-FOR-APPROVAL.

Step 13 result (deploy-engineer, opus high, `step-13-deploy-engineer-report.md`):
foundation verified. READY-FOR-APPROVAL compute (window on), plan
a3b8d4b18915c771f778d4675d5b8edd5431d083dbc8e28f4bd3993b7ba2bb93: 0 add, 1 change
(deploy/revision), 0 destroy. BUDGET FLAG: estimate equals remaining (13.43), no margin;
recorded burn $0.231–0.472/h now. The agent found `AWS_PROFILE=default` in its shell and
set the deployment role for its own commands. Waiting on the human (no polling).

Step 14: compute applied by the human; `deploy-compute-2.txt` shows deployment-role caller,
0 added, 1 changed, 0 destroyed, revision verify OK, applied-at 2026-11-28T02:34:08Z (chat
held the placeholder `<code>`; no exit code recorded from the human). Gate:
BUDGET-REMAINING-USD 23.00 (human: console shows no charges yet, $2 assumed for lag),
COST-ESTIMATE-USD 13.43. Human-reported Bedrock check: Haiku agreement AVAILABLE, still
NOT_AUTHORIZED, so app is planned with LLM_ENABLED=false. The human will run app, the 25k
pipeline and the smoke test back to back tonight, then scale the services to zero. Work
order: plan app, stop at READY-FOR-APPROVAL.

Step 14 result (deploy-engineer, opus high, `step-14-deploy-engineer-report.md`):
READY-FOR-APPROVAL app, plan
1a5cc44bfb65105ab1a4bff0f13be6a80132f2712878f00cfa1cb787b7091fd3: 48 add, 0 change,
1 destroy (the tainted Cognito domain, replaced), no IAM or stateful change. It serves the OLD
run manifest. The agent recommends not signing it: pipeline first, replan app with the new
manifest, then apply, smoke test, scale to zero (commands in the report). Waiting on the
human's choice of option (no polling). Scaling services to zero does not stop NAT, EIP,
Neptune or the interface endpoints. A release record is still owed after the smoke test.
Resume point for a fresh session: this entry and that report.

Step 15 (2026-11-28), pipeline `run-20261128t052312z-6493ab9`, run by the human at 6493ab9
(human-reported; `pipeline-start-2.txt`, `pipeline-finish-2.txt`): hadoop-ingest,
entity-resolution and spark-analytics COMPLETED; neptune-load FAILED. The Java 17 fix worked
(/usr/lib/jvm/jre-17/bin/java). Export written, rejected=0, 10 files. Failure:
HttpConnectTimeoutException on POST to the Neptune endpoint, port 8182, from the EMR node.
- Defect 2 ("a failed step leaves the cluster running") was NOT reproduced: the cluster
  terminated itself after the failure; no active cluster remains (human-reported; the finish
  guard also reports no active cluster for this run).
- SERVING-MANIFEST:
  `s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261128t052312z-6493ab9/spark/run-manifests/run-3acbb5c9ee6ef0cb.json`
- HUMAN DECISION: a SECOND bounded repair round, the EMR-to-Neptune network path only:
  (1) read-only diagnosis and the exact gap; (2) fix only that gap and check the step's other
  targets (load-dynamo, the Neptune loader endpoint) the same way; (3) `sbt check`, a
  narrowed code-reviewer pass on this diff, the commit command. After the commit: plan the
  owning stack (foundation: the human plans and applies as admin), then compute for the
  revision, stopping at each READY-FOR-APPROVAL.

Step 15 result (infra-engineer, opus high, `step-15-infra-engineer-report.md`): BLOCKED-ON.
No network gap established: SG rules on 8182 both ways, subnets, routes, NACL and VPC DNS
read live match Terraform. No file changed, so no `sbt check`, no review, no commit.
Neptune SG has no egress rule (whether the loader's S3 fetch needs one is unverified).
UNVERIFIED hypothesis: the Neptune instance was not accepting connections 05:59–06:01Z.
Not read: rds:DescribeDBInstances and EMR describe calls (denied); the deployment session
then expired. The agent reports it also tried the `scholarchain-tf` profile and the
permission classifier refused the call; nothing ran. Waiting on the human (no polling):
admin read-only Neptune checks. The agent's optional evidence-only commit is NOT advised
now: it would move HEAD away from APPROVED-COMMIT and the applied revisions.

Step 16: human checks (admin, read-only, human-reported): Neptune cluster available, attached
to sg-09774b8e678a42e76, whose 8182 ingress allows both EMR groups; both have egress 8182 to
it, plus 443 to the endpoints and the S3 prefix list; the failed cluster ran in
subnet-0bd266b71fab70fd3 (a Neptune subnet) with no additional security groups; no Neptune
events 05:30–06:10Z. Human conclusion: the network path is open both ways and the cause is
in the client or JVM environment. Work order: read-only code inspection, no AWS calls, no
code change. Routed to storage-engineer (owner of the loader client).

Step 16 result (storage-engineer, sonnet medium, `step-16-storage-engineer-report.md`): the
code does NOT establish a client or JVM cause. URL, signing and settings show no mismatch
with Neptune's requirements; S3 and Neptune share one HttpClient, and the S3 writes worked.
The logged exception class does not prove a TCP connect failure (it can also, by inference,
come from a TLS stall at the 30 s request timeout), so step 15's "no TCP answer for 5 s" is
overstated. Leading class, LOW confidence: the connection to 8182 did not complete. No
proven functional fix; proposed diagnostics (domain-engineer, then storage-engineer).
No code changed. Waiting on the human (no polling).

Step 17: free checks (human, admin, human-reported): no "Picked up", proxy, timeout,
resolve or UnknownHost lines in stderr, stdout or controller, apart from the one
HttpConnectTimeoutException line. The cluster endpoint from describe-db-clusters and SSM
pipeline/neptune-endpoint are identical.
HUMAN DECISION: bounded repair round 3, neptune-load only: (1) diagnostics on failure: DNS,
TCP connect, TLS handshake and proxy selection as separate checks, plus the full exception
chain and elapsed time, no credentials or signatures in logs; (2) bounded retries for
connection-level failures only: 3 attempts, exponential backoff, connect timeout 20 s; no
retry on HTTP 4xx. Offline tests for both, `sbt check`, narrowed code-reviewer pass, commit
command. After the commit: plan compute (revision only), stop at READY-FOR-APPROVAL. The
human reruns the 25k pipeline once. App is planned once, after a loaded run. FALLBACK if the
rerun fails: record the Neptune load as a Phase 14 limitation with the diagnostics, plan app
with the latest manifest, finish the phase.
Tasks: 17a domain-engineer (core transport), 17b storage-engineer (loader, retries,
diagnostics, `sbt check`), 17c code-reviewer. STATUS.md is not edited (tree rule above).

Step 17 results: 17a domain-engineer (sonnet medium) COMPLETE; 17b storage-engineer
(sonnet medium) COMPLETE, `sbt check` 1172 passed, 0 failed, 1 ignored (agent-observed);
17c code-reviewer (sonnet medium) APPROVE, 0 CRITICAL, 0 MAJOR, 4 MINOR, carried
unrepaired (`review-repair-3.md`). Limits: a TLS stall is not retried (delivery MaybeSent);
any 4xx on the status poll, 429 included, now ends the step although the Neptune load may
still run (check the loadId first). The root cause is unknown; this change does not claim
to fix it. No repair round (no CRITICAL). Orchestrator check: HEAD 6493ab9; the source
changes are 6 modified and 4 new files; none under modules, tests, build.sbt or project is
newer than the test marker. A scan of this directory (12-digit numbers, access key IDs,
email addresses, JWT prefixes, signed-URL signature or token parameters) found no match; a
secret-key-name pattern was left out because guard-dangerous blocks the command that names
it. Next: human commit, then the compute plan.

Step 18: the human committed round 3. Orchestrator check: HEAD
48e171a1cf85c8b710da00cbee71233ebbae9d2e equals APPROVED-COMMIT; the commit changes the 10
expected source and test files outside this directory; only the gate file is uncommitted.
Gate BUDGET-REMAINING-USD is now 21.50, COST-ESTIMATE-USD 13.43. HUMAN DECISION: the 4
minor findings are accepted; on any 4xx status result the load is treated as unknown and
the human is consulted. The Bedrock status in the message was an unfilled placeholder:
not reported; needed before the app plan. Task: deploy-engineer plans compute and stops at
READY-FOR-APPROVAL.

Step 18 results: deploy-engineer (opus high) COMPLETE (`step-18-deploy-engineer-report.md`,
`plan-compute-3.txt`). READY-FOR-APPROVAL, plan
3db1780cb01142ae45fb11f6872af862a68bf2b41f7048e09e48e0574e0d36e6: 0 add, 1 change (SSM
compute deploy/revision 6493ab9 -> 48e171a), 0 destroy or replace, no IAM change. New jars
are built and uploaded at pipeline start, not by this apply. No active EMR cluster; NAT,
EIP, 2 interface endpoints and Neptune are still billing (about $0.23-0.47/h, prices not
rechecked). Orchestrator check: HEAD, the plan file hash and the plan text lines match.
Waiting on the human (no polling): gate line, compute apply, one pipeline rerun.

Step 19: the human applied compute (`deploy-compute-3.txt`: 0 added, 1 changed, 0
destroyed; revision OK at 48e171a; seen by the orchestrator) and ran the pipeline once:
run-20261128t173716z-48e171a ended FAILED (`pipeline-finish-3.txt`). Human-reported:
hadoop, entity resolution and spark COMPLETED; neptune-load FAILED; the loader connected,
POST /loader attempt 1/3 returned HTTP 503 after 18986 ms (InternalFailureException,
"Dependency Timeout"); the cluster terminated itself; no active cluster. SERVING-MANIFEST
s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261128t173716z-48e171a/spark/run-manifests/run-0d7edcabde38565a.json
Human diagnosis: the Neptune security group has no egress rule, so the bulk loader's S3
requests from Neptune's interfaces time out.
Correction: step 15 reported no network gap. It checked the EMR-to-Neptune path only;
step 16 listed the missing Neptune egress as unverified, and the orchestrator did not
raise it as a risk before either paid rerun.
HUMAN DECISION: repair round 4, this only: (1) confirm from current AWS docs the loader's
network needs, and that pl-7ba54012 is com.amazonaws.us-east-2.s3 (read-only); (2) add tcp
443 egress from the Neptune group to the S3 prefix list plus anything else the docs require
for the loader, nothing else; (3) check the Neptune subnets' route table has the S3
gateway endpoint route. `sbt check` and terraform tests, narrowed code-reviewer, commit
command. Then the human plans and applies foundation as admin; then compute plan (revision
only) to READY-FOR-APPROVAL; then one 25k rerun.
Tasks: 19a infra-engineer, 19b code-reviewer.

Step 19 results: 19a infra-engineer (opus high) COMPLETE
(`step-19a-infra-engineer-report.md`): one rule added (neptune_to_s3, tcp 443 to the S3
prefix list) and one terraform test; agent-observed `scripts/check.sh` 8 of 8 gates, `sbt
check` 1172 passed, 0 failed, 1 ignored, foundation terraform tests 2 passed; pl-7ba54012
confirmed as the S3 list; Neptune subnet route table has the S3 gateway route; no other
loader prerequisite found unmet (port 443 only: unverified). 19b code-reviewer (sonnet
medium) APPROVE, 0 CRITICAL, 0 MAJOR, 3 MINOR, unrepaired (`review-repair-4.md`).
The foundation plan is expected to be admin-changes=0, so deploy.sh requires the
deployment role to apply it: the human plans as admin and applies as scholarchain-tf, not
admin as the work order said. The role's saved-plan apply of foundation is unverified
live. Deviation to record: foundation planned with admin. Next: human commit.

Step 20: the human committed round 4 (HEAD bc4d6715ed213e57c85ceef9a86a52f66310a2b1, equals
APPROVED-COMMIT; the 2 infra files outside this directory). Foundation plan, admin
(`plan-foundation-4.txt`): add=1 change=1 destroy=0 replace=0 admin-changes=0, the two
expected addresses, SHA-256
41532a59a3bec24792566399a8b6746adf2e8a41fb188e243ff028de13bed9b5, dirty=false. The human
reported the foundation apply as exit 0. MISMATCH: `deploy-foundation-3.txt` ends FAILED
step=plan-check, because that SHA is not an APPROVED-PLAN-SHA256; the last such line in
the gate file is still the unfilled placeholder. The gate file's modification time
(13:35:14 local) is older than that output (13:35:22), so it was not changed afterwards.
No successful foundation apply is on record. DEVIATION (to carry): foundation planned with
admin. Bedrock (human-reported): agreement AVAILABLE, NOT_AUTHORIZED, unchanged, so
LLM_ENABLED=false. Task: deploy-engineer reads the Neptune group's egress rules live
(read-only) and plans compute, then stops at READY-FOR-APPROVAL.

Step 20 results: deploy-engineer (opus high) COMPLETE (`step-20-deploy-engineer-report.md`,
`plan-compute-4.txt`). Foundation NOT APPLIED (live, deployment role): the Neptune group
has 4 ingress and 0 egress rules; SSM foundation deploy/revision is still 6493ab9. The
saved foundation plan (41532a59…) is intact. Compute READY-FOR-APPROVAL, plan
5091c62cb0971adefe674c4047c79df429b8b60909feb413b8ef05f60f73a3d1: 0 add, 1 change (SSM
compute deploy/revision 48e171a -> bc4d671); stays valid after the foundation apply
(verified from code, not by re-plan). The pipeline script checks only the compute
revision, so foundation must be applied before the rerun. Orchestrator check: both saved
plan file hashes and the compute plan text lines match. The owner tag in
`plan-foundation-4.txt` is covered by the earlier decision above (the owner tag value
stays in the evidence). Waiting on the human (no polling).

Step 21: the human applied foundation (`deploy-foundation-4.txt`: 1 added, 1 changed, 0
destroyed; revision OK) and compute (`deploy-compute-4.txt`: 0 added, 1 changed; revision
OK), both at bc4d671 (seen by the orchestrator), and ran the pipeline:
run-20261128t195548z-bc4d671, execution FAILED (`pipeline-finish-4.txt`). Human-reported:
hadoop, ER and spark COMPLETED; neptune-load COMPLETED, "load LOAD_COMPLETED
records=8149564 duplicates=0" (the S3 egress fix worked); the execution then failed
(ScholarChain.PipelineFailed) before load-dynamo was added to EMR; the cluster
terminated, none active; the 25k load took about 57 minutes pinned at 2.5 NCU.
SERVING-MANIFEST s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261128t195548z-bc4d671/spark/run-manifests/run-8e24fa699faa456f.json
HUMAN DECISION: (1) read-only, no AWS calls: from the archived execution history, find the
exact failing state and error and the smallest fix; no code change, the fix goes to Phase
15; (2) from code: can the smoke query return an evidence-backed answer with Neptune
loaded and DynamoDB metrics empty, or does it abstain; (3) then plan app with this
SERVING-MANIFEST and LLM_ENABLED=false, stop at READY-FOR-APPROVAL. No more pipeline runs
in Phase 14. CARRY TO PHASE 15: the fix from (1); Neptune max NCU sized for 100k; the
loader wait bound; the deployment role cannot plan foundation; duplicate starts are not
blocked; the round 3 and round 4 review minors.
Tasks: 21a infra-engineer (1), 21b rag-engineer (2), both read-only and in parallel; then
21c deploy-engineer (3).

Step 21 results.
21a infra-engineer (opus high) COMPLETE (`step-21a-infra-engineer-report.md`). From the
history: EMR's auto-termination policy ("after 1800 idle seconds") terminated the cluster;
AddStep for load-dynamo failed because the cluster was shutting down. The neptune-load step
took 48m04s (the human-reported 57 minutes differs; loader-only time is not in the
history). Inferred, not verified: the local non-YARN loader does not reset the idle clock.
PHASE 15 fix: an isbusy heartbeat in `scripts/emr/scholarchain-step.sh` with an offline
test; 100k bound items P15-1 to P15-8 in that report.
21b rag-engineer (opus high) COMPLETE (`step-21b-rag-engineer-report.md`). From code: the
smoke query ABSTAINS, so smoke-test.sh is expected to fail at line 191; the quoted name
stops the planner asking for coauthors (corrects step 07). An unquoted manual coauthors
query would likely answer (not tested). PHASE 15: accept quoted names in the planner
and/or run load-dynamo; inferred latent defect: Work year exported as Int, read as string.
21c deploy-engineer (opus high) COMPLETE (`step-21c-deploy-engineer-report.md`,
`plan-app-4.txt`). READY-FOR-APPROVAL, plan
03d65c8daac467bf461b90b984454001a9255e4045ea7e1a0be5d92153c75df5: 48 add, 1 replace
(tainted Cognito domain), 0 stateful destroy, no IAM change, LLM_ENABLED=false. deploy.sh
runs no smoke test and no automatic rollback; rollback.sh would refuse (no earlier
revision). Risk (inferred): query-service may run out of memory (about 185 MB of served
input, heap about 768 MiB). Orchestrator check: HEAD, plan file hash and plan text lines
match. Orchestrator correction to that report: `park_services` is an app variable, but
plan.sh has no option for it and `infra/environments/dev/app.json` sets it false, so there
is still no way to remove NAT and EIP without a commit, short of cleanup.sh. Waiting on
the human (no polling). Still owed after the app apply: smoke test and query task memory,
observability and alarm check, release record, deployment report, archive, review, docs.

## Repair round 5 (human decision, the LAST permissions round)

Human-reported and confirmed in `deploy-app-4.txt`: the app apply of 03d65c8d failed
(exit 1) at `aws_service_discovery_private_dns_namespace.this`: operation FAIL,
ACCESS_DENIED `route53:CreateHostedZone` for the deployment role. Created before the
failure: the Cognito client, 3 task definitions, the JWT authorizer, and the Cognito
domain (replaced). Human-reported: no namespace or hosted zone was created. The log shows
the three images pushed before the apply.

Correction: the step 21c report said deployment-iam grants CreateHostedZone scoped to the
project VPC. It judged the Terraform text only; the live call was denied.

HUMAN DECISION: repair round 5, time-boxed to 40 minutes of agent work. For every
create, update and delete API of the remaining app resources and the observability stack,
check the Service Authorization Reference "Dependent actions" column and the Cloud Map
API permissions reference; add every missing action in one change, as tightly scoped as
AWS allows, including delete-side actions for cleanup.sh; list each with its doc source.
Then `sbt check`, terraform tests, a code-reviewer pass on this diff only, and the commit
command. After the commit: the human plans foundation as admin and applies it as
`scholarchain-tf`; then the app is planned (compute is skipped in Phase 14) and stops at
READY-FOR-APPROVAL. Time box started 2026-11-29T03:51Z (infra-engineer deadline 04:21Z,
the rest for code-reviewer).

Round 5 results (agent work ended about 04:23Z, inside the time box):
- 22a infra-engineer (opus high), `step-22a-infra-engineer-report.md`. The old grant was
  live with the right VPC (agent-verified); the `Null route53:VPCs = false` check is the
  inferred blocker (CloudTrail read denied, not worked around). Removed it for
  CreateHostedZone only; added route53 Get/Update/DeleteHealthCheck and
  servicediscovery:UpdatePrivateDnsNamespace. check.sh 8/8 (includes sbt check, 0 failed,
  1 ignored); no separate second `sbt check` run. Foundation tests 2 passed. Not every
  earlier grant was re-derived (the report lists which).
- code-reviewer (fresh, sonnet), `review-repair-5.md`: CHANGES REQUIRED, no CRITICAL.
  F1 MAJOR: the role can now create public hosted zones of any name; the budget deny
  does not cover CreateHostedZone (human decision). F2 MAJOR: stale README and comment.
  F3-F5 MINOR, not repaired.
- F2 repaired by infra-engineer (documentation and comments only); fmt check and
  foundation tests passed again. Not re-reviewed; check.sh was not rerun after it.
  Orchestrator read the README diff and counted the non-comment changes in main.tf (50
  diff lines, matching the reviewed policy change in kind; no earlier snapshot to
  compare). Leak count on the files to commit (gate file excluded): no key or email
  pattern; the only 12-digit matches are placeholders already in the test file.
- (b) A foundation plan with the IAM change has admin-changes above 0, so deploy.sh
  refuses it as `scholarchain-tf` (orchestrator read deploy.sh): the human applies it
  with admin credentials, not as `scholarchain-tf` as the work order said.
- (a) With compute left at bc4d671, app and observability plan and apply are not
  blocked and `--finish` (scale to zero) does not check HEAD (agent-verified;
  orchestrator read the branch's first part). Only a pipeline START would refuse.
- HUMAN DECISION: both round-5 risks accepted (public hosted-zone creation; broad
  health-check access), to be tightened in Phase 15. Committed as
  69daf658fe54505aa9bc2631301096fca164add9.
- Foundation applied by the human with admin credentials. The message left the plan
  summary and exit code as placeholders; read from the files instead:
  `plan-foundation-5.txt` add=0 change=2 destroy=0 replace=0 iam-changes=1
  guard-changes=1 admin-changes=1, SHA-256 4724efac…, dirty=false; `deploy-foundation-5.txt`
  0 added, 2 changed, 0 destroyed, SSM revision == HEAD, RELEASE lines printed
  (applied-at 2026-11-29T04:49:01Z; the file holds no exit code).
- Step 23: deploy-engineer plans the app only (compute skipped).

Step 23 results: deploy-engineer (opus high) COMPLETE
(`step-23-deploy-engineer-report.md`, `plan-app-5.txt`). READY-FOR-APPROVAL, plan
00d35d0da97dd2df882dfa78b44e981008badfdf1e654f02d9f09420841db8e0: 45 add, 3 task
definition replacements (new image tag), nothing tainted, 0 stateful destroy, no IAM
change, LLM_ENABLED=false. Live policy has the round-5 change (agent-verified). The
namespace fix cannot be tested before apply. NEW: the deployment role has no
ecs:ListTasks or ecs:DescribeTasks, so deploy.sh silently skips the running-task digest
check and smoke-test.sh run as that role dies at its health step. Orchestrator check:
HEAD, plan file hash, .meta, plan summary lines; neither action is in deployment-iam;
read deploy.sh:238-256 and smoke-test.sh:105-130; grep found no deployment-role
requirement in smoke-test.sh. Carry to Phase 15: add both reads to the deployment role
and make deploy.sh fail, not skip, when list-tasks is denied. Waiting on the human.

## Partial app apply and repair authorization

Human-reported: the app apply failed partway (`deploy.sh` exit 1, `deploy-app.txt`):
1. AccessDenied `cognito-idp:DescribeUserPoolDomain`
   (`aws_cognito_user_pool_domain.this`, edge.tf:79).
2. InvalidParameterException "Invalid range for token validity"
   (`aws_cognito_user_pool_client.service`, edge.tf:84).
3. AccessDenied `servicediscovery:GetOperation`
   (`aws_service_discovery_private_dns_namespace.this`, main.tf:250).

HUMAN DECISION: ONE bounded repair round in Phase 14, overriding `prompt.md` ("no repair
round") and the earlier "no code change" decision. HEAD will move; the human commits.
First, read-only: list the app resources now in state and which bill by the hour. Repair
scope, nothing more:
- (a) Deployment-role IAM: check every resource type in the app plan, with the waiters and
  reads Terraform makes, against the deployment policies; add all missing actions in one
  change, scoped as tightly as the existing policy style allows (foundation, admin).
- (b) Fix the Cognito client token-validity values or units, from current provider
  documentation.
- (c) The EMR step helper must launch PipelineCli with Java 17 (explicit JAVA_HOME or
  binary path).

Then `sbt check`, a report of changed files and the exact commit command. After the
human's commit: plan only the stacks that need re-applying at the new HEAD (say which and
why; report tainted or replaced app resources), and stop at the first
READY-FOR-APPROVAL. The 25k pipeline is rerun afterwards.

Step 07 findings that qualify the notes below: `load-dynamo` never ran (the NeptuneBulkLoad
catch goes to TerminateAfterFailure), so DynamoDB metrics are not loaded either. No
smoke-test option records "graph not loaded". On carried defect 2: the execution history
shows TerminateAfterFailure ran (22:21:34Z to 22:23:26Z) and the cluster ended
22:22:32Z with reason USER_REQUEST, which does not show whether the human or the state
machine terminated it. Phase 15 should confirm the defect before fixing it.

## Pipeline results (run by the human, human-reported)

- `run-20261127t213754z-8e62b2a` (started 15:37): hadoop-ingest, entity-resolution and
  spark-analytics COMPLETED on EMR; neptune-load FAILED. Root cause from the step stderr:
  `java.lang.UnsupportedClassVersionError`: PipelineCli is compiled for class version 61
  (Java 17), the node's default java supports only 52 (Java 8), and the EMR step helper
  launches it with the default java. The cluster was left WAITING after the failure; the
  human terminated it with administrator credentials. Finish output:
  `pipeline-finish-213754z.txt`.
- SERVING-MANIFEST:
  `s3://scholarchain-dev-graph-eba597a055d07f12cc4abf7208/runs/run-20261127t213754z-8e62b2a/spark/run-manifests/run-241faa7cd30f19a7.json`
- `run-20261127t214149z-8e62b2a` (duplicate start at 15:41): ClusterStartFailed, the
  m6g.xlarge vCPU quota was exceeded because the first run's cluster held it. Finish
  output: `pipeline-finish.txt`.
- No active EMR clusters remain. EC2 On-Demand Standard vCPU quota (L-1216C47A) is 8; the
  human requested an increase to 32 (pending).
- Embedding-model test: EMBED FAILED (all Bedrock invocation is NOT_AUTHORIZED on the
  account).

Human decision: no code change in Phase 14; HEAD stays at 8e62b2a. The app stack is
planned with the serving manifest above and `LLM_ENABLED=false`. The smoke test records
that the graph is not loaded.

Defects carried to Phase 15:
1. The EMR step helper must launch PipelineCli with Java 17.
2. A failed step must still terminate the cluster (the idle policy alone left it
   WAITING).
3. `run-bounded-pipeline.sh` must refuse to start while another execution is RUNNING.

Step 06: the human reports applying compute (deploy.sh exit 0, 2026-11-27T20:47:16Z,
`deploy-compute.txt`) and that Docker is running. Human-reported (chat, 2026-11-27): the
Bedrock test call FAILED with ValidationException "Operation not allowed"; the Anthropic
use-case form says the account is not authorized to submit it; the human opened an AWS
Account-and-billing support case to request access.
- DEVIATION (human decision): the app stack is planned and the services deploy with
  `LLM_ENABLED=false`.
- The human asked for the smoke-data load path to be checked now, in this step.

Step 05: the human reports applying the data stack (deploy.sh exit 0,
`deploy-data.txt`). Human decision (chat, 2026-11-27): the human runs every apply and no
agent runs `deploy.sh`. This changes the `prompt.md` addendum, under which deploy-engineer
applied the four non-foundation stacks.

Step 04 session: fresh orchestrator session (Sonnet 5.5). Human decisions, given in chat
(2026-11-27):
- `AWS_PROFILE` is now `scholarchain-tf` (a `credential_process` wrapper around
  `scholarchain-deploy`). The human's CLI check showed
  `assumed-role/scholarchain-dev-deployment`.
- The data stack is planned with the Neptune window ON.
- DEVIATION: no `scholarchain-readonly` profile will be created. Live read-only checks
  continue with the deployment role, reading no secret values, although
  `docs/agents.md` section 5 calls for a view-only profile.
- The owner tag value (a person's name) stays in the evidence.

## Resume

Foundation applied by the human (2026-11-27T18:47:59Z) and verified in step 03. A second,
stale-plan deploy.sh run changed nothing (human-reported, no saved output). The step 03
data plan failed at terraform init; step 04 replanned it with the window on. Data applied
(2026-11-27T20:07:21Z, deployment role) and verified in step 05. Compute applied
(2026-11-27T20:47:16Z) and verified in step 06. Neptune and 2 interface endpoints are
billing. The pipeline ran (see "Pipeline results"); step 07 replanned app with the serving
manifest (plan 0296ceff…, which supersedes 1889bdae…). Waiting on the human (no polling):
whether to apply it although the smoke query is expected to abstain
(`step-07-deploy-engineer-report.md`). App and observability are not applied.
HEAD stays `8e62b2a7c3521d9deffbd4671410046e39a3ed5e`. No active EMR cluster at step 07.
Nothing half done.

(The section above is the step 07 checkpoint, kept as written. The current state is in
"Close" below.)

## Last app apply and scale to zero (run by the human)

The signed gate and `deploy-app-5.txt`: plan 00d35d0d… at 69daf65, deployment role. The
three images were built and pushed; the apply completed (45 added, 0 changed, 3
destroyed: task definition replacements); the SSM revision equals HEAD. Then `deploy.sh`
ended `FAILED step=verify: ECS services did not become stable within 20 minutes`.

Saved evidence: `services-5.txt` (all three services desired 1, running 0, "tasks failed
to start"); `stopped-tasks-5.txt` (4 stopped tasks per service, exit code 1);
`query-service-startup-5.txt` (`Error: Unable to access jarfile
/opt/scholarchain/app.jar`; query-service only). The cause of the jar error is not
verified (`agent-report.md`).

`pipeline-finish-5.txt` (`--finish`, exit 0, saved 2026-11-28 23:25 local): no active
EMR cluster for run-20261128t195548z-bc4d671; the three services scaled to 0. NAT still
bills and the app stack now shows drift. This run was `--finish` only, not a new
pipeline run.

No smoke test, rollback, release record or observability plan or apply is on record.

## Close

HUMAN DECISION (chat, 2026-11-28): close Phase 14 as a PARTIAL DEPLOYMENT. No more
applies or pipeline runs. Write the phase report and `versions.md`, finish this log,
scan this folder, and give the commit command for the evidence only. The human adds the
`human-gate.md` notes.

Closing session: orchestrator, `claude-sonnet-5-5`. No agent spawned, no AWS call, no
apply, no pipeline run, no source edit. Wrote `agent-report.md` and `versions.md`.

Not done at close: the fresh code-reviewer check of the report (`review-report.md`),
`archive-evidence.sh`, the smoke test, the release record, observability, and the
`STATUS.md` and notes update (documentation-engineer). `test-report.md` is absent: no
test-engineer step ran. `commit.txt` is the human's, after the commit.

State left: HEAD 69daf658fe54505aa9bc2631301096fca164add9. ECS services at 0. NAT, EIP,
2 interface endpoints and Neptune were billing at the last reading (step 23), about
$0.231 to $0.472/h by earlier price figures, not rechecked. Carried items C1 to C13 are
in `agent-report.md`.

## Step table, all steps

This completes the table at the top (README: one row per step). Harness: claude-code for
all. "Saved" is the report file's modification time, local (UTC-6); start times were not
recorded. Steps 10 and 17c, 19b and the round 5 review are code-reviewer steps. Steps
that were only a human action or decision have no report and are described above.

| Step | Agent | Model, effort | Saved | Report | Result |
|---|---|---|---|---|---|
| 01 | deploy-engineer | opus, high | 11-27 11:59 | step-01-deploy-engineer-report.md | BLOCKED-ON |
| 02 | deploy-engineer | opus, high | 11-27 12:29 | step-02-deploy-engineer-report.md | COMPLETE |
| 03 | deploy-engineer | opus, high | 11-27 13:26 | step-03-deploy-engineer-report.md | BLOCKED-ON |
| 04 | deploy-engineer | opus, high | 11-27 13:34 | step-04-deploy-engineer-report.md | COMPLETE |
| 05 | deploy-engineer | opus, high | 11-27 14:35 | step-05-deploy-engineer-report.md | COMPLETE |
| 06 | deploy-engineer | opus, high | 11-27 15:06 | step-06-deploy-engineer-report.md | COMPLETE |
| 07 | deploy-engineer | opus, high | 11-27 16:54 | step-07-deploy-engineer-report.md | COMPLETE |
| 08 | deploy-engineer | opus, high | 11-27 17:28 | step-08-deploy-engineer-report.md | COMPLETE |
| 09 | infra-engineer | opus, high | 11-27 18:19 | step-09-infra-engineer-report.md | COMPLETE |
| 10 | code-reviewer | sonnet, medium | 11-27 18:25 | review-repair.md | APPROVE, 3 MINOR |
| 11 | deploy-engineer | opus, high | 11-27 19:40 | step-11-deploy-engineer-report.md | BLOCKED-ON |
| 12 | deploy-engineer | opus, high | 11-27 19:54 | step-12-deploy-engineer-report.md | COMPLETE |
| 13 | deploy-engineer | opus, high | 11-27 20:24 | step-13-deploy-engineer-report.md | COMPLETE |
| 14 | deploy-engineer | opus, high | 11-27 21:11 | step-14-deploy-engineer-report.md | COMPLETE |
| 15 | infra-engineer | opus, high | 11-28 00:20 | step-15-infra-engineer-report.md | BLOCKED-ON |
| 16 | storage-engineer | sonnet, medium | 11-28 00:38 | step-16-storage-engineer-report.md | COMPLETE |
| 17a | domain-engineer | sonnet, medium | 11-28 01:21 | step-17a-domain-engineer-report.md | COMPLETE |
| 17b | storage-engineer | sonnet, medium | 11-28 01:57 | step-17b-storage-engineer-report.md | COMPLETE |
| 17c | code-reviewer | sonnet, medium | 11-28 02:00 | review-repair-3.md | APPROVE, 4 MINOR |
| 18 | deploy-engineer | opus, high | 11-28 11:32 | step-18-deploy-engineer-report.md | COMPLETE |
| 19a | infra-engineer | opus 5.5, high | 11-28 13:10 | step-19a-infra-engineer-report.md | COMPLETE |
| 19b | code-reviewer | sonnet, medium | 11-28 13:13 | review-repair-4.md | APPROVE, 3 MINOR |
| 20 | deploy-engineer | opus 5.5, high | 11-28 13:44 | step-20-deploy-engineer-report.md | COMPLETE |
| 21a | infra-engineer | opus, high | 11-28 15:38 | step-21a-infra-engineer-report.md | COMPLETE |
| 21b | rag-engineer | opus 5.5, high | 11-28 15:41 | step-21b-rag-engineer-report.md | COMPLETE |
| 21c | deploy-engineer | opus, high | 11-28 15:48 | step-21c-deploy-engineer-report.md | COMPLETE |
| 22a | infra-engineer | opus, high | 11-28 22:18 | step-22a-infra-engineer-report.md | COMPLETE |
| 22b | code-reviewer | sonnet, medium | 11-28 22:21 | review-repair-5.md | CHANGES REQUIRED (F1 accepted by the human; F2 repaired, no separate report, not re-reviewed) |
| 23 | deploy-engineer | opus 5.5, high | 11-28 23:01 | step-23-deploy-engineer-report.md | COMPLETE |
| close | orchestrator | claude-sonnet-5-5 | 11-28 | agent-report.md | PARTIAL |
