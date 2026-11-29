HARNESS: claude-code
MODEL: opus, effort high (infra-engineer, tier high, per .agents/models.json)

## 1. What failed and why

Root cause, verified from the history. The pipeline was not stopped by a Step Functions timeout, a payload limit, a ResultPath problem or an IAM denial. EMR's own auto-termination policy shut the cluster down while neptune-load was running. When the state machine then tried to add load-dynamo, the cluster was already shutting down, so the add failed and the catch routed to the Fail state.

The cluster's final status in event 43 (TerminateAfterFailure result) is TERMINATED with `StateChangeReason {Code: USER_REQUEST, Message: "Terminated according to the attached auto-termination policy after 1800 idle seconds"}`. EndDateTime 21:26:25Z.

Event sequence, run-20261128t195548z-bc4d671:

| Event | Time (Z) | What happened |
|---|---|---|
| 28 | 20:37:05.135 | TaskStateEntered NeptuneBulkLoad |
| 29 | | TaskScheduled addStep.sync, args `pipeline-cli ... neptune-load <spark out> 3600 ...` |
| 30 / 31 | 20:37:05 | TaskStarted / TaskSubmitted |
| 32 | 21:26:03.761 | TaskSucceeded; step neptune-load COMPLETED (EMR start 20:37:05, end 21:25:09) |
| 33 | 21:26:03.772 | TaskStateExited NeptuneBulkLoad |
| 34-36 | 21:26:03.8 | TaskStateEntered LoadDynamo, TaskScheduled addStep.sync, TaskStarted |
| 37 | 21:26:03.896 | TaskFailed |
| 38 | 21:26:03.905 | TaskStateExited LoadDynamo (Catch States.ALL, ResultPath $.error) |
| 39-43 | to 21:27:00.185 | TerminateAfterFailure; terminateCluster.sync succeeded on the already-terminating cluster (ResultPath $.terminate) |
| 45 | 21:27:00.195 | FailStateEntered PipelineFailed |
| 46 | 21:27:00.222 | ExecutionFailed |

- Event 37 error: `EMR.AmazonElasticMapReduceException`.
- Event 37 cause: "A job flow that is shutting down, terminated, or finished may not be modified. (Service: AmazonElasticMapReduce; Status Code: 400; Error Code: ValidationException; ...)".
- Event 46: error `ScholarChain.PipelineFailed`, cause "A pipeline stage failed; the cluster was terminated. Evidence: the execution history and the EMR step logs under the logs bucket."
- describe-execution.json: status FAILED, redriveStatus REDRIVABLE. A redrive would not help: the cluster is gone.

Matching Terraform lines:
- infra/stacks/compute/pipeline.tf:133: `AutoTerminationPolicy = { IdleTimeout = var.emr_idle_timeout_seconds }`
- infra/stacks/compute/variables.tf:108-117: default 1800; validation accepts only 60 to 1800, citing the "addendum: 30 minutes" (Phase 12 prompt line 142).
- pipeline.tf:89-111 (loader_step): `TimeoutSeconds = var.step_timeout_seconds`, `Catch = local.catch_to_terminate` (lines 48-52, Next TerminateAfterFailure).
- pipeline.tf:265: `LoadDynamo = merge(local.loader_step["load-dynamo"], { Next = "ChooseEnqueue" })`

Mechanism: inferred, not verified.
- The EMR Management Guide ("Using an auto-termination policy", read through aws-docs) defines idle as no active YARN applications, HDFS use under 10%, no notebook or Studio connections, no on-cluster UIs in use and no pending steps; it says shell scripts or non-YARN applications should touch `/emr/metricscollector/isbusy`.
- neptune-load is a command-runner bash script running a local JVM (PipelineCli) on the primary node. It starts no YARN application, so the idle clock kept running from the end of Spark's YARN work (at the latest 20:35:05Z).
- 1800 s after that was about 21:05Z, during the step. Termination came within about 55 s of the step completing (21:25:09Z), in the Step Functions `.sync` polling gap before load-dynamo was added.
- This fits "a running step defers termination but does not reset the idle clock". Not verified: the CloudWatch IsIdle metric and the EMR step logs were not read (no AWS calls).

Durations and bounds:

| Stage | EMR step time | State time | Bound |
|---|---|---|---|
| CreateCluster | - | 292 s | state timeout 2700 |
| hadoop-ingest | 412 s | 465 s | step timeout 5400 |
| entity-resolution | 266 s | 303 s | step timeout 5400 |
| spark-analytics | 1294 s | 1414 s | step timeout 5400; helper spark-submit `timeout 5400s` |
| neptune-load | 2884 s (48m04s) | 2938 s | CLI wait 3600 (pipeline.tf:87); helper process bound 4500 (step.sh:260); step timeout 5400 |
| Whole execution | steps 4856 s | 5470 s (91m10s) | execution timeout 14400 |

- Idle timeout is 1800 s. The neptune-load step alone (2884 s) exceeds it.
- The human-reported "about 57 minutes" does not match the verified 48m04s for the whole neptune-load step, which also includes writing the load files. The loader-only time is not in the history.
- Side finding: in runs 213754z, 052312z and 173716z the cluster's final reason is "Terminated by user request" during TerminateAfterFailure. That fits carried defect 2 being already fixed but does not prove it (a human termination gives the same code).

## 2. What did not run, and what was left running

- Not run: load-dynamo (the step was never added). ChooseEnqueue, EnqueueEmbeddings (embedUnits "0", would have been skipped), TerminateCluster and Succeeded were never entered.
- Missing in dev: the DynamoDB researcher-metric items for this run and load-dynamo's run-ledger entries. No embedding jobs, by design with embedUnits 0, so no vectors are expected.
- Written: Hadoop, ER and Spark outputs and run manifests (run-manifests.txt, 6 files); the Neptune bulk load (human-reported: 8,149,564 records, LOAD_COMPLETED; not in the history); from the code, the neptune-load run-ledger entry (not verified live).
- Cluster: EMR's auto-termination policy terminated it, not the state machine; TerminateAfterFailure only confirmed TERMINATED. pipeline-finish-4.txt: "OK: no active EMR cluster".
- pipeline-finish-4.txt: "SERVICES-KEPT ... the ECS services keep running (--keep-services)". The files do not show whether any ECS tasks exist (app only partly applied). Per run-log step 18, Neptune, NAT, EIP and 2 interface endpoints keep billing. Nothing was checked live.

## 3. Smallest fix (Phase 15, not applied)

Owner: infra-engineer. File: scripts/emr/scholarchain-step.sh, pipeline-cli branch, lines 286-299.

Change:
- Before launching PipelineCli, start a background loop that touches `${SC_ISBUSY_PATH:-/emr/metricscollector/isbusy}` every 60 s, bounded by the same max_seconds.
- Stop it right after the CLI exits, and in the EXIT trap at line 286.
- This marks the node busy while a non-YARN step runs, as the AWS doc recommends. The gap between steps (up to 120 s observed) stays far below 1800 s.
- Unverified: whether the `hadoop` user may write that file on emr-spark-8.0.0 (may need sudo), and whether that release honours it (doc: "6.4.0 and later").

Test:
- Offline: a new case in scripts/emr/test-scholarchain-step.sh (run by scripts/check.sh gate `scripts`), using SC_ISBUSY_PATH and a stub java that sleeps a few seconds. Assert the file's mtime advances during the run, no heartbeat process is left after exit (success and failure), and the default path is /emr/metricscollector/isbusy. The existing SC_IMDS_BASE and SC_JAVA17_HOMES hooks plus an aws stub cover the rest.
- Live: the next run shows the LoadDynamo step added and the cluster ending with "Terminated by user request" from TerminateCluster.

Rejected alternative: raising emr_idle_timeout_seconds. The validation (variables.tf:114) and the 30-minute addendum forbid it, it would need a human decision, and a 100k load would outgrow it.

Bounds likely hit next (linear extrapolations, unverified; Neptune capped at 2.5 NCU):

At 25k after the fix: Neptune wait 3600 vs at most 2884 s (margin at least 716 s); helper bound 4500 (margin 1616 s); step timeout 5400 (margin 2516 s); execution 14400 vs 5470.

At 100k (about 4x, roughly 32.6M records):
- P15-1: Neptune CLI wait 3600 (pipeline.tf:87, min(3600, step-600)): a load of about 11,500 s overruns it and exits 4.
- P15-2: helper process bound wait+900 (step.sh:260) and credential endpoint lifetime max+120 (step.sh:198).
- P15-3: step_timeout_seconds 5400 (variables.tf:125-129) for neptune-load; Spark about 5200 s, close to the step timeout and the helper's `timeout 5400s` spark-submit (step.sh:240).
- P15-4: pipeline_timeout_seconds 14400 (variables.tf:119-123): about 300 + 1650 + 1060 + 5200 + 11500, roughly 19,700 s, overruns it.
- P15-5: Neptune max NCU 2.5 (spec addendum; human cost decision) drives P15-1 to P15-4.
- P15-6: load-dynamo and enqueue process bound 3600 s (step.sh:255) for 4x the metrics; load-dynamo time unknown (never run).
- P15-7: the isbusy heartbeat also matters for load-dynamo and enqueue-embeddings (non-YARN).
- P15-8: CreateCluster 2700 s and --max-input-mb 1024 (about 400 MB at 100k) look fine.

Cannot determine: the split of the 2884 s between writing load files and the loader, the load-dynamo duration, the IsIdle timeline, isbusy permissions on the node, 100k Spark scaling.

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 14 step 21a, read-only root-cause analysis of run-20261128t195548z-bc4d671 (no AWS calls, no terraform, no file changes)
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: ls of evidence directories; grep of run-log headings, variables.tf, main.tf, the pipeline-run script, the step helper test and PipelineCli.scala; python3 -I parsing of execution-history.json, describe-execution.json and 4 earlier runs' histories; account-ID-redacted views of run-manifests.txt, run-start.txt, pipeline-finish-4.txt, pipeline-start-4.txt; aws-docs search and read (public auto-termination page). One grep was blocked by guard-dangerous because its pattern named *.tfvars; rerun without that pattern.
TEST RESULTS: none run (read-only task)
VALIDATION RESULTS: no plan made. Verified from the history: event 37 with error and cause, the termination reason, step timelines and durations, the states never entered. Inferred: the idle-clock mechanism.
ASSUMPTIONS: the evidence files are already redacted; Spark's YARN work ended by 20:35:05Z; the 100k extrapolation is linear at 2.5 NCU.
RISKS: EMR step logs, CloudWatch IsIdle and live ECS, Neptune and DynamoDB state not read. Fix not applied (Phase 15); isbusy permission and support on emr-spark-8.0.0 unverified. DynamoDB metrics for this run are absent. State left: per the evidence, no active cluster; ECS services kept; Neptune and network endpoints still billing.
MANUAL ACTION REQUIRED: none for this step. The human decides on Phase 15 bounds versus the 2.5 NCU and 30-minute idle addendum limits, and whether to scale ECS to zero with --finish without --keep-services.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the fix goes to Phase 15 (infra-engineer: isbusy heartbeat plus the P15-1 to P15-8 bound review); step 21c app plan proceeds independently.
