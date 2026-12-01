HARNESS: claude-code
MODEL: claude-opus-5-5 (tier high, mapped to Claude Code `opus`, effort high in `.agents/models.json`)

STATUS: COMPLETE
OWNER: incident-responder
WORK ORDER: Phase 17 task T3. Write docs/incidents/INC-001.md as a retrospective of one real incident: Phase 15 experiment B (run-20261129t161529z-383004d, 100k snapshot). The Neptune loader ran out of Java heap, the 4 h cap ended the run (TIMED_OUT), and the EMR cluster sat WAITING until the human terminated it. No AWS calls, no rollback, no recovery action. Timebox 30 minutes.

FILES CREATED:
- /home/ajcreator/scholarchain/docs/incidents/INC-001.md
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/reports/step-0c-incident-responder-report.md (this report)

FILES MODIFIED: none

COMMANDS RUN (read-only, output observed):
- ls of docs/incidents, docs/agent-runs/phase-15, docs/agent-runs/phase-16, releases, experiments; cat .agents/models.json
- find over experiments/b-emr-burst, experiments/derived, experiments/phase-16; cat sc2-cleanup-checks.txt
- cat or cut of the B1 raw files: describe-execution.json, run-end.json, meta.json, pipeline-run-start.txt, experiment-record.txt, errors.jsonl, emr/<cluster>/steps.json, instances.json (grep), neptune-load step stdout.txt, stderr.txt, controller.txt
- grep of event timestamps in B1 execution-history.json
- sed of A1 capacity-samples.jsonl lines 9, 10, 88, 89, 126; cat A1 run-end.json; tail of A1 console.log; cat derived/scaling-events.csv and runs.csv; grep derived/missing.csv
- grep for heap, idle-timeout and timeout controls in scripts/ and infra/ (one attempt was blocked by guard-dangerous because a tfvars glob could match a secret file; rerun without the glob succeeded)
- git log for scholarchain-step.sh and the compute stack; git show 383004d:scripts/emr/scholarchain-step.sh (grep); git diff 383004d HEAD --stat over scripts, infra, experiments/lib and modules/storage (empty)
- sed of scripts/emr/scholarchain-step.sh lines 318 to 385; grep of pipeline.tf, variables.tf defaults and experiments/lib/pipeline_watch.py
- grep for ExitOnOutOfMemoryError, CrashOnOutOfMemoryError, kill-after and event rules in scripts, infra and modules/storage/src; ls scripts and tests/module-unit/storage
- grep of the new INC-001.md for 12-digit numbers, `arn:` and email shapes (no match)
- No AWS calls (no aws-api MCP use), no sbt, no Python.

TEST RESULTS: none run. This is a documentation-only incident record and the work order says no sbt.

VALIDATION RESULTS:
- Incident report: /home/ajcreator/scholarchain/docs/incidents/INC-001.md, ID INC-001.
- Start: 2026-11-29 11:57:44 CST (17:57:44 UTC), when the neptune-load step starts (raw). The first OOM comes after this, but its time is not recorded.
- End of impact: 2026-11-29 14:22:48.643 CST (20:22:48.643 UTC), when the last EMR instances end (raw).
- Closed: about 23:10 CST, sc2 teardown (human-reported). Direct checks were empty at 23:15:18 CST.
- Time zone: CST = UTC-6; both CST and UTC are given.
- Detection source: no automatic detection. The observability stack, with its ExecutionsTimedOut alarm, was never applied in sc2, and budget alerts did not work. The live watcher went blind at 12:41 CST when its AWS login expired. The human noticed the WAITING cluster, but how is not recorded. The OOM was diagnosed in the evening from the step logs.
- Impact: no end users, because the app was never deployed in sc2. Experiment B failed (TIMED_OUT). load-dynamo and the enqueue never ran. The graph was very probably not loaded (inferred). The EMR cluster idled about 7 minutes, roughly 0.07 USD (inferred, list price). The 2.18 USD Neptune figure is flagged as unreliable, following the Phase 16 gate.
- Trace and run IDs: pipeline run run-20261129t161529z-383004d. Job runs: Hadoop run-8f46260ecd2efb18, ER run-5c802b508ee56a63, Spark run-72330a1a8e651ef2. Cluster j-00958253RGZVH6EVRQG6, step s-03675111VMFYRITRC4QA. Experiment runs exp-20261129t161731z and exp-20261130t041558z. Neptune load ID: not recorded. Trace ID: not recorded.
- Timeline: 22 rows, each with a file path. Four conflicts are stated, with the raw value marked:
  1. neptune-load start: raw 11:57:44 CST. The Phase 15 gate says 12:57, and the Phase 16 gate corrects it.
  2. Spark step: raw 4068.417 s, but agent-report.md says 4108 s.
  3. Human termination: reported as "about 14:25", but the raw instance end is 14:22:48.643, which is earlier.
  4. The human's absence ends at 20:00 in the gate but 20:48 in agent-report.md.
  It also separates the SparkAnalytics state exit (11:57:44.041) from the Spark step end (11:56:17.130), which agent-report.md line 36 runs together.
- Root cause (observed):
  - PipelineCli neptune-load ran with -Xmx4g (scholarchain-step.sh line 370 at 383004d) and ran out of heap on the 100k graph. It logged no load ID.
  - The process did not exit. It ran 8274 s, past its own 8100 s bound.
  - The NeptuneBulkLoad state timeout of 9000 s lay past the execution cap, because the state was entered 6134 s into the run. So the uncatchable 14400 s cap ended the run.
  - TerminateAfterFailure therefore did not run. The designed backstop is the 1800 s idle termination, and the human terminated the cluster first.
- Root cause (inferred, marked as such): SIGTERM could not be handled under OOM, and the CLI's `timeout` has no --kill-after.
- Root cause (not established): why 4 GiB is not enough at 100k.
- Recovery action:
  - System: the execution cap ended the run and the step was cancelled.
  - Human: terminated the cluster, decided against a rerun, and tore sc2 down.
  - Agents: read-only diagnosis only.
  - Incident-responder: no action.
- Data-integrity assessment, by store:
  - Inputs and the Hadoop, ER and Spark outputs were not affected.
  - Neptune was very probably not loaded; a partial load cannot be excluded. This is moot now, because the cluster was destroyed.
  - DynamoDB and the vectors were very probably empty. Whether a run-ledger entry was written is not recorded.
  - The raw files are intact. No repair is needed.
- Follow-up owners and preventive controls: section 9 lists the controls that existed, verified by reading the files: the cap, the step cancel, the idle policy, the helper bound, and the alarm defined but not applied. It then gives six proposed controls, each marked NOT implemented after a repository check:
  1. storage-engineer: fix the heap use of the loader and log the load ID, with a fixed-heap unit test at B size.
  2. infra-engineer: -XX:+ExitOnOutOfMemoryError and timeout --kill-after, with test-scholarchain-step.sh assertions.
  3. infra-engineer: terminate on TIMED_OUT, or keep state timeouts inside the time left, with a Terraform test. Any IAM goes to the human.
  4. infra-engineer: ListBootstrapActions, which is an IAM change for the human, and the ECS exit-guard distinction.
  5. experiment-engineer: the rejected list-instance-groups call and loud failure on login expiry.
  6. human: whether observability with an alarm action must be applied before any unattended run, and whether to rerun at 100k.
- Hygiene: no account IDs, ARNs or emails in INC-001.md (grep found no match). The bucket names and the Neptune endpoint are left out.

ASSUMPTIONS:
- docs/incidents/README.md does not exist; the folder held only .gitkeep. The format follows the work order's required fields and the incident-responder role report fields.
- The file name is INC-001.md as the work order says, not the role file's `<YYYY-MM-DD>-<slug>.md` pattern. The work order's explicit name takes precedence.
- The code at HEAD is the code that ran: `git diff 383004d HEAD` over scripts, infra, experiments/lib and modules/storage is empty. Repository code was read only to check which controls existed and their bounds, not to claim new facts about the incident.
- "Start" is the neptune-load step start because the OOM time is not recorded. "End of impact" is the last instance end.
- The cost of the WAITING interval uses the manifest's 0.1925 USD per node-hour list price; it is an estimate, not a bill.

RISKS:
- Deliberately not done: no AWS calls (both accounts are torn down), no rollback, no scaling, no restart, no data action, and INC-002 was not written.
- The Phase 15 files that contain the conflicting times (human-gate.md, agent-report.md) were not edited. They are frozen human evidence; INC-001 states the conflicts instead.
- The OOM's true cause is not established. Proposal 1 depends on storage-engineer investigating modules/storage (no code was read for this record).
- Whether the S3 data-lake outputs of the run still exist was not re-verified.
- The proposed controls in section 9 are proposals only. None is implemented, and items 3 and 4 involve IAM, so they need the human first.

MANUAL ACTION REQUIRED:
- Human: review and ratify INC-001.
- Human: decide item 6. Should the observability stack with an alarm action be required before any unattended bounded run, and is a 100k rerun worth its cost after the fixes?
- Orchestrator: route items 1 to 5 to their owners as work orders if the human wants them in a later phase.
- Orchestrator: route the creation of docs/incidents/README.md, if a format file is wanted. It is in incident-responder territory and can be a later task.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: Fresh code-reviewer check of /home/ajcreator/scholarchain/docs/incidents/INC-001.md: trace every time and number to its cited file, and check the hygiene scan. Then the Phase 17 human gate.
