HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; `sonnet` in `.agents/models.json`)

# Phase 16 Part 2, task P2-T3 (E1): groups 3 and 5

Paths are relative to `/home/ajcreator/scholarchain-p16`.
CST = UTC-6.
`B1/` means `experiments/b-emr-burst/raw/exp-20261130t041558z/`, `A1/` means `experiments/b-emr-burst/raw/exp-20261129t161731z/`, and `<cl>` means `B1/emr/j-00958253RGZVH6EVRQG6`.
"A1" and "B1" are labels of the two collections of experiment B. A1 is not experiment A.

---

# Group 3: retrieval. MISSING DATA

**Cause.** Experiment G (benchmark capture) never ran.
Phase 15 records the reason as: app not deployed (budget); Neptune graph very probably missing because B failed (`docs/agent-runs/phase-15/agent-report.md` lines 104 and 106).
"Graph very probably missing" is an inference that rests partly on a live AWS read that is not in raw (`findings-b.md`; `review-report.md` corrections 3 and 4).
Experiment E (retrieval modes) is computed offline from G's capture, so it has no input (`experiments/e-retrieval-modes/manifest.json`).
`experiments/g-benchmark-capture/` has a manifest and no `raw/` run.
`experiments/derived/missing.csv` has the row `g-benchmark-capture,-,run,no raw run exists`; it has no row of its own for E.
`g-questions.csv`, `g-retrieved-items.csv`, `e-retrieval-modes.csv` and `e-evidence-types.csv` hold a header line only. That means no data, not zero.

| Required metric | graph-only | vector-only | fused | Cause |
|---|---|---|---|---|
| Recall@K | MISSING | MISSING | MISSING | no retrieval output (G not run) |
| Precision@K | MISSING | MISSING | MISSING | no retrieval output; with these labels it could only have been a lower bound |
| Mean reciprocal rank | MISSING | MISSING | MISSING | no retrieval output |
| nDCG | MISSING | MISSING | MISSING | no retrieval output; also no graded labels, so v1 could not support it even with output |
| Mode comparison (E) | MISSING | MISSING | MISSING | E derives from G |

**Optional OpenSearch comparison: MISSING (no comparison exists).**
OpenSearch was not implemented or deployed (`modules/storage/MODULE.md` line 12; `infra/stacks/data/main.tf` lines 14 and 15; neither file is claimed here as a frozen input).
The spec asks for it as a fourth mode only if it is implemented.

No value of K is reported, because nothing was ranked.

**Relevance labels v1** are kept as an artifact: **"not human-reviewed; unused, because no retrieval output exists"**.
Files: `tests/benchmark/relevance-labels-v1.json` and `relevance-labels-v1-review.md` (marking done in P2-T2, `step-02t-test-engineer-report.md`).
The JSON summary has 33 questions, 32 labelled and 1 excluded (bq-v1-12).
These are counts of the artifact, not retrieval results.
The labels are binary.
They were not used in any computation of this task.

**No substitution.** I did not present any of these as a retrieval metric: the Phase 09 offline benchmark, unit or contract tests of retrieval code, local pipeline runs, or Phase 14 evidence.
I ran no retrieval.

---

# Group 5: performance and elasticity (experiment B only)

## Computation and identity

- Script: `experiments/phase-16/g5_perf.py` (new). Results: `experiments/phase-16/results/g5-perf.json` and `g5-tables.md` (new files).
- Regenerate: `timeout 300 python3 -I -B experiments/phase-16/g5_perf.py`. It checks each of its 26 inputs against the freeze list. The inputs and hashes are in the JSON. It imports the frozen `experiments/lib/common.py` for `parse_ts` and `window` only.
- Manifest `experiments/b-emr-burst/manifest.json`, SHA-256 `bfb4f97929827b8fd88fcbc7de6284a8922451676becf408c26fdc2a4d0e6090` (equals the gate's APPROVED-EXPERIMENT-SHA256). Commit `383004d7aad4b7986af1f94cdd9b61e23453ade0`, env dev, us-east-2, snapshot 2026-11-24 (100,000 DBLP records).
- Pipeline run `run-20261129t161529z-383004d`. Job runs: Hadoop `run-8f46260ecd2efb18`, entity resolution `run-5c802b508ee56a63`, Spark `run-72330a1a8e651ef2`.

## One run, two collections

There was **one pipeline execution**. It has two collection runs, both kept and both `failed`:

| Collection | What it was | Failure |
|---|---|---|
| A1 `exp-20261129t161731z` | live watcher, about one sample a minute | AWS login expired |
| B1 `exp-20261130t041558z` | collection after the end | pipeline ended TIMED_OUT |

The two collections are not repetitions.
**No variability, no confidence interval and no burst-versus-baseline comparison exists.** Experiment A (baseline) did not run.
All durations below are single observations.

## Result

Execution **TIMED_OUT**: 10:15:30.161 to 14:15:30.161 CST, 14,400.0 s, equal to the cap (`B1/describe-execution.json`; last history event `ExecutionTimedOut`).

| Stage | State seconds (execution history) | EMR step seconds (`<cl>/steps.json`) | State exit minus step end, s | Result |
|---|---|---|---|---|
| CreateCluster | 295.030 | - | - | done |
| HadoopIngest | 824.001 | 626.182 | 196.844 | step COMPLETED |
| EntityResolution | 859.026 | 828.122 | 30.077 | step COMPLETED |
| SparkAnalytics | 4155.804 | **4068.417** | 86.911 | step COMPLETED |
| ChooseNeptuneLoad | 0.000 | - | - | done |
| NeptuneBulkLoad | no state exit; 8266.12 from entry to execution stop | 8274.731 | - | step CANCELLED |
| load-dynamo, embedding enqueue | - | - | - | never ran |

The neptune-load step started at **11:57:44.766 CST** and ended at 14:15:39.497, 9.336 s after the execution stopped.
The cause of the gaps between step end and state exit is not recorded.

## Scale-out, 3 to 4

| Record | What the timestamp is | Value |
|---|---|---|
| `A1/capacity-samples.jsonl` line 9 | last sample with 3 active instances | 16:26:45.082Z (10:26:45.082 CST) |
| `<cl>/instances.json`, `i-0ef580babd641ed0d` | **instance creation time** (`CreationDateTime`) | **10:26:59.991 CST** |
| A1 line 10 | first sample with 4 active instances; bracket 66.483 s | 16:27:51.565Z (10:27:51.565 CST) |
| same instance | **ready time** (`ReadyDateTime`) | **10:29:35.621 CST** |

- "10:26:59" is the creation time, cut to whole seconds. It is not the time of the scaling decision and not the time the node became usable.
- "Active" in the samples counts PROVISIONING, BOOTSTRAPPING, RUNNING and AWAITING_FULFILLMENT. So the "4" at 10:27:51 includes a node that was not yet ready.
- Creation to ready: **155.630 s** (measured).
- The Hadoop step ended at 10:30:52.367, so the node was ready for **76.746 s** of that step. By the timeline it stayed up through entity resolution and Spark. Whether it ran any task is not recorded.
- Not recorded: the managed-scaling decision, the capacity request, requested or running counts per instance group (no sample has group data), the group type of the new instance, and pending work.
- Policy (`<cl>/managed-scaling-policy.json`): units Instances, minimum 2, maximum 3, core maximum 2, On-Demand maximum 3. The primary is outside these units. That the new instance is a task node is an inference from the core cap.

## Scale-in, 4 to 3

| Record | What the timestamp is | Value |
|---|---|---|
| A1 line 88 | last sample with 4 active | 17:58:02.882Z (11:58:02.882 CST) |
| `<cl>/instances.json`, same instance | **instance end time** (`EndDateTime`), reason "Instance group was resized." | **11:58:58.647 CST** |
| A1 line 89 | first sample with 3 active; bracket 67.755 s | 17:59:10.637Z (11:59:10.637 CST) |

- "11:58:58" is the end time, cut to whole seconds. The time of the removal decision or request is not recorded.
- Instance creation to end: 5518.656 s.
- It ended 161.517 s after the Spark EMR step ended (11:56:17.130) and 74.606 s after the SparkAnalytics state exited (11:57:44.041), during neptune-load. These are intervals between two recorded events. Neither is a scale-in delay.
- A1 line 126 (18:40:45Z, 0 instances) is a **failed read** (login expired), not a scale-in. A1 has 125 good samples, 65.422 to 92.799 s apart, from 16:17:46.730Z to 18:39:39.265Z. They do not cover the end of the run.
- The other three instances ended at 14:22:48.643 CST, 438.482 s after the execution stopped, with "Instance was terminated." (reason code `INSTANCE_FAILURE`; I do not interpret the code).

## Failure and its causes: observed and inferred kept apart

**Observed in raw** (`B1/emr-step-logs/j-00958253RGZVH6EVRQG6/s-03675111VMFYRITRC4QA/` unless noted):

- `java.lang.OutOfMemoryError` in the loader client: 9 lines in `stdout.txt` (first at line 9, "Java heap space"), 4 lines in `stderr.txt`.
- `stderr.txt` has 2 JVM warnings that an OutOfMemoryError occurred while dispatching SIGTERM.
- The stdout and stderr lines hold no load ID or total-record field (script search: 0 lines).
- The CLI line in stdout says "--wait-seconds 7200 (bounded by 8100s)". The step ran 8274.731 s. So **the stated 8100 s bound did not end the step** before the cancel.
- `controller.txt`: process exit code 143, total run time 8274 s.
- `<cl>/steps.json`: neptune-load CANCELLED, message "Cancelled by user", end 14:15:39.497.
- Execution history: `ExecutionTimedOut` at 14:15:30.161.

**Inferred, not observed:**

- The heap error is why the load did not progress. The raw shows the error and no load result. It does not show the server-side loader status.
- The cancel at 14:15:39 came from Step Functions ending the synchronous step after the timeout. "Cancelled by user" is EMR's text and names no actor.
- The SIGTERM warnings may explain why the 8100 s bound had no effect. The raw does not say which signal sender or time they belong to.
- The Neptune graph was very probably not loaded. This rests partly on live storage and write metrics in `findings-b.md` that are **not in raw**.
- That a longer cap would not have helped (`findings-b.md` calls this an inference).

**Not in raw:** the cluster being WAITING, and who terminated it. These are **human-reported**: the human saw the cluster WAITING and terminated it from a phone at about 14:25 (`human-gate.md` line 37). The raw instance end time is 14:22:48.643 CST. I treat that as compatible with "about", not as proof of the actor.

## The eight required items

| Item | Status | Content |
|---|---|---|
| Throughput | **MISSING** | D (query load) did not run: app not deployed (budget), graph very probably missing. C (embedding backlog) did not run either. I did not turn B's record counts and stage times into a rate and call it this metric. |
| p50, p95, p99 | **MISSING** | D did not run, so there is no request latency. One execution gives no percentile of stage time. CloudWatch is empty. |
| Errors | **Measured for the batch run only** (below). Request error rate: **MISSING** (no request load). | |
| Scaling delay | **MISSING** | The trigger (demand, decision or request time) is not recorded. The nearest measured value is creation to ready, 155.630 s. It is provisioning time of one instance, **not** the scaling delay. No ECS service was deployed, so no service scaling exists. |
| Recovery time | **MISSING** | F (failure and recovery) did not run. B's failure was not injected, and no recovery of the pipeline was shown. The manual termination is not a recovery. |
| Estimated cost | **Derived estimate, not a bill** (below) | |
| Scaling events | **Measured**: one EMR scale-out and one scale-in (above) | |
| Capacity requested over time | **MISSING** | no requested-capacity record (collector defects 1 and 3) |

The last two rows are experiment B evidence and are not names in the group 5 list.
So of the spec's items, errors is measured in part, cost is estimated, and throughput, percentiles, scaling delay and recovery time are missing.

### Errors in the batch run

| What | Value | Source |
|---|---|---|
| Pipeline executions TIMED_OUT | 1 of 1 | describe-execution |
| EMR steps | 3 COMPLETED, 1 CANCELLED | steps.json |
| MapReduce job completion lines | 10 successful, 0 "failed with state" | Hadoop and ER `syslog.txt` |
| Killed task attempts, Hadoop step | 3 map, 5 reduce (81 maps and 28 reduces launched) | syslog counters |
| Killed task attempts, ER step | 2 map (26 maps and 8 reduces launched) | syslog counters |
| "Failed map/reduce tasks" counters | no such counter line is printed in either syslog | script output |
| Failed Shuffles | 10 counter lines, sum 0 | syslog |
| OpenAlex records rejected | 19 | Hadoop summary manifest |
| Spark | SUCCEEDED; 116 invariants checked, 0 failures | Spark summary manifest |
| Spark task failures and shuffle | not collected | - |
| Loader heap error | 9 stdout and 4 stderr lines (line counts, not distinct events) | loader logs |
| Collector error lines, A1 | 129: list-instance-groups 126; list-instances, get-execution-history, get-metric-data 1 each (login expired) | `A1/errors.jsonl` |
| Collector error lines, B1 | 3: list-instance-groups 2, describe-cluster 1 | `B1/errors.jsonl` |
| DynamoDB throttles, CloudWatch error metrics | MISSING | CloudWatch empty |

### Cost estimate for sc2 (not a bill)

| Item | USD | Basis and limits |
|---|---|---|
| EMR, B | **2.674** | derived: 13.8911 instance-hours (creation to end, four instances, `<cl>/instances.json`) x 0.1925 per node-hour. Equals B1's `emrCostUsd`. The extra instance is 0.2951 of it. Creation to end is not the billing definition. |
| Neptune capacity sample | **2.1764** | B1 sample: 13.535 NCU-hours x 0.1608. Read at 04:16:12.906Z. It is **not** the cost of the execution (see collector defect 4). The per-minute values are not in raw, so it cannot be recomputed from datapoints. |
| Two interface endpoints | about 0.242 | 2 x 0.01 per hour x about 12.1 h. The price and hours are **not from raw**: they come from the Phase 15 report, with its review's correction 8. |
| Sum | **about 5.09** | 5.092 with 12.1 h (the report's 12.5 h gives 5.10) |

- Excluded: Neptune after the sample (04:16Z) and any Neptune time the sample missed, Neptune storage and I/O, endpoints outside the stated hours, EBS, S3, KMS, logs, Step Functions, data transfer, taxes. No Bedrock line is included: B's entity resolution ran with the adjudicator off (0 `LLM_ADJUDICATED` decisions) and the embedding enqueue never ran.
- Prices: Phase 12 prices read 2026-11-26, from the frozen config in `B1/meta.json`. Not rechecked.
- The B manifest bound was 4.75 USD. The 5.09 figure covers more than B's execution, so I do not compare the two.
- By this estimate sc2 is below 10 USD. **This is not proven**: the excluded items are not quantified.
- **Human-reported, not verified by any agent:** management-account bill 16.11 USD plus unbilled usage at 21:09 (both accounts); working estimate of real spend about 18 to 19 USD (`human-gate.md` line 44); about 6 USD left of 25 (so about 19 used, the Phase 15 report's subtraction); the sc2 budget alerts did not work; sc2 cleanup finished about 23:10. The final bill is not in the repository.
- The B start log shows the gate as it was then: cost=10, remaining=18.00 (`pipeline-start-b.txt`). The gate now reads 6.00 and 6.00.

## Collector defects and cells that must not be quoted

The frozen collector was not changed.

1. `aws emr list-instance-groups` is rejected by the CLI (126 errors in A1, 2 in B1). Requested and running group counts were never recorded.
2. `aws emr describe-cluster` was denied for lack of `ListBootstrapActions` (B1, 1 error).
3. CloudWatch: 30 series requested, 29 returned, **all 29 empty**; `ddb.ThrottledRequests.Sum` returned no series; 16 returned names are marked as never verified offline; `failedToPull` is empty.
4. **New finding: time-zone defect in the CloudWatch time window.** `describe-execution` returns `startDate` as `2026-11-29T10:15:30.161000-06:00`. `common.window` keeps that offset, and the calls in `experiments/lib/common.py` and `pipeline_watch.py` format it with a literal `Z`. For B1 the committed code builds `2026-11-29T10:15:00Z` to `2026-11-29T14:16:00Z`. The execution ran 16:15:30Z to 20:15:30Z, so **the built window ends before the execution starts**.
   - Observed: the code, and the strings the script reproduces from the raw timestamps.
   - Corroborated by raw: the first live sample, about 2.3 minutes after the start, already implies 93.0 NCU-minutes. A window that began at the execution start holds at most 4 minute points x 8 NCU maximum = 32. So **at least 61 NCU-minutes (about 0.16 USD) come from outside the execution window**. In the Neptune sums the end of the window is the current UTC time, so only the start is early.
   - Not observed: the request sent to AWS is not in raw. `cloudwatch.json` records the window through a different formatter that converts to UTC (16:15:00Z to 20:16:00Z), so it does not show what was sent.
   - Inference: this is the likely reason all pipeline CloudWatch series are empty. It does not exclude other causes, such as wrong names or metrics that were never published. No AWS call was made to test it.
   - Effect on the Neptune figure: 2.1764 is not "start of B to collection". Its code window starts at 10:15:00Z, before sc2 was deployed (foundation applied 15:39:05Z, `deploy-foundation.txt`). So it covers whatever Neptune datapoints existed up to collection, including time before B.
   - Any rerun of these collectors would repeat the defect until the times are converted to UTC. Owner: experiment-engineer (`experiments/lib`), as a later change with a new manifest.
5. `neptuneCostUsd` sums up to collection time, not to execution end.
6. `derived/pipeline-cost.csv` takes the last sample of each collection. **Do not quote:** the A1 row's `emrCostEstimateUsd` 0.0 and `neptuneCostEstimateUsd` 0.0 (failed read); the B1 row's `peakActiveInstances` 0 (sample taken after termination); B1 `neptuneCostEstimateUsd` 2.1764 as the execution's cost. `peakNcu` 1.0 is a sampled latest-minute value, not a true peak. The last good A1 sample (18:39:39Z) reads EMR 1.6802 and Neptune 0.6298, both partial and the latter with the same window defect.
7. **Do not quote** from `derived/pipeline-capacity.csv`: the A1 row at 18:40:45.453Z (0 instances, failed read) and the B1 row (0 instances after the end; its state `NeptuneBulkLoad` only means the history has no exit for it). Its `requested` and `running` columns are empty.
8. All 125 good A1 samples read `ncuMax` 1.0. The 2.5 NCU peak, Neptune storage, CPU and DynamoDB counts in `findings-b.md` come from a live read and are not in raw.

## Mismatches with the Phase 15 records and the human's stated values

| # | Where | Stated | Recomputed or traced | Status |
|---|---|---|---|---|
| 1 | `agent-report.md` line 54 | SparkAnalytics EMR step 4108 s | **4068.417 s** (10:48:28.713 to 11:56:17.130) | **wrong; new.** `review-report.md` lines 26 and 27 list step durations as verified |
| 2 | `agent-report.md` gate table and defect 4 | all 30 series empty | 29 returned and empty, 1 not returned | known (review correction 2), confirmed |
| 3 | `agent-report.md` defect 4 | 17 names never verified | 16 | known (correction 1), confirmed |
| 4 | `agent-report.md` cost table | Neptune 2.18 is "start of B to collection (about 12 h)" | code window starts at 10:15:00Z; includes at least 61 NCU-minutes from outside a window starting at B | **new** |
| 5 | `agent-report.md` defect 4 | cause of empty series not established | likely cause found (defect 4 above), not confirmed against AWS | **new** |
| 6 | `agent-report.md` cost table | endpoints 12.5 h, about 0.25; sum about 5.10 | 12.1 h, 0.242; sum about 5.09 | known (correction 8) |
| 7 | `agent-report.md` line 36 | scale-in "after Spark ended (11:57:44.041)" | that is the state exit; the step ended 11:56:17.130 | known (correction 5), confirmed |
| 8 | `human-gate.md` line 36 | neptune-load started at **12:57** | **11:57:44.766 CST** (17:57:44Z; `findings-b.md` gives the UTC time) | **wrong; new.** The file is the human's; not edited |

Not mismatches: the human's 10:26:59 (creation) and 11:58:58 (end) agree with raw when cut to whole seconds; so do ready 10:29:35, "about 77 s", Spark "68 minutes" (67.8) and the cap at 14:15.
The recomputed state seconds equal `derived/pipeline-stages.csv`.
EMR cost 2.674 matches.

## Threats to validity

- One execution, no baseline, no repetition. Nothing says whether the fourth node changed any duration.
- Capacity evidence comes from instance timelines and about-one-per-minute samples only.
- All CloudWatch evidence is missing.
- The run was cut off, so no duration of a complete pipeline exists.
- The cost is an estimate at unrechecked prices with large exclusions.

---

STATUS: COMPLETE
OWNER: experiment-engineer
WORK ORDER: Phase 16 Part 2, task P2-T3, report A: groups 3 and 5.

FILES CREATED:
- `/home/ajcreator/scholarchain-p16/experiments/phase-16/g5_perf.py` (SHA-256 `bb2ba6794e218741f776d77aa68a0bf183b8fa16301bccfd742b09e7b90dbb47`)
- `/home/ajcreator/scholarchain-p16/experiments/phase-16/results/g5-perf.json` (`ac85d8465b9cef32f5fc6228cab341b23f93cc4ab5c94291800b3f9c065e6398`)
- `/home/ajcreator/scholarchain-p16/experiments/phase-16/results/g5-tables.md` (`0a70bfa7231937760a39b453678a050b570b89779510656d42a493c63efc3eb3`)
- `/tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/step-01-experiment-engineer-report.md`

FILES MODIFIED: none besides the new script while writing it. No frozen file, no `derived/` file, no raw file.

COMMANDS RUN:
- `timeout 600 sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256`: rc=0 before the computation and rc=0 after; the list's SHA-256 was `af33f5813cb787a4f334f5d730def0e4176652fbcbec85c16bb22bb77a00fd9d` both times (1463 lines).
- `timeout 300 python3 -I -B experiments/phase-16/g5_perf.py`: first run exit 1, second exit 0, third (determinism) exit 0.
- Read-only inspection with `cat`, `grep`, `sed -n`, `head`, `wc`, `sha256sum` and inline `python3 -I -c` over tracked files and, once, the main checkout's `run-start.txt` of the B run.
- `git status --short`.

TEST RESULTS: no test suite was run (no sbt, by the work order). No unit test covers `g5_perf.py`.

VALIDATION RESULTS:
- Two successful runs of the script gave byte-identical JSON and table files.
- Comparisons built into the script: 14, of which 3 do not match (Spark step seconds, the series count, the unverified-name count). The other mismatches in the table above come from reading code and records.
- Experiment B: manifest `experiments/b-emr-burst/manifest.json`; raw `experiments/b-emr-burst/raw/`; one scale-out and one scale-in as above; latency percentiles and throughput missing; errors as above; estimate about 5.09 USD for sc2 with the stated exclusions.
- A, C, D, E, F, G: no raw run.

ASSUMPTIONS:
- "Errors" covers the batch errors that B recorded. A request error rate is a separate, missing value.
- Group 5 is scoped to experiment B, so Phase 14 runs and temp-account cost are not included.
- The endpoint line is carried from Phase 15 with the review's 12.1 h, because no frozen raw file holds it.

RISKS:
- My deviations: (a) the first script run failed because I had the Phase 15 report's table line numbers off by one; I fixed them with `sed -i` on my own new script instead of the Edit tool; (b) one inspection command held an empty heredoc with no content; it ran nothing and wrote nothing, but I should not have used it; (c) my exploratory reads did not check each file against the freeze list one by one; the full list check passed, and the script checks its own inputs.
- `modules/storage/MODULE.md`, `infra/stacks/data/main.tf`, the labels files and `step-02t` are cited directly and not claimed as frozen.
- The time-zone defect is shown from code and raw, not confirmed against AWS.
- Not done: no AWS call, no sbt, no change to the collector or derived files, no rerun of `analyze.py` (task P2-T4), no commit.
- Resources left running: none started by this task. I made no live check of either account.

MANUAL ACTION REQUIRED: none for this task. For the record: `human-gate.md` line 36 has the 12:57 time (mismatch 8); only the human edits that file.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: P2-T4 (E3), then `docs/evaluation.md` and the code-reviewer trace check.
