# Phase 15 report: data pipeline and elasticity experiments (closed early, PARTIAL)

HARNESS: claude-code. MODEL: claude-sonnet-5-5 (orchestrator, below the high tier).
STATUS: PARTIAL. Only experiment B ran, and it FAILED (TIMED_OUT). EMR scale-out and
scale-in are shown. Closed on the human's decision (budget).
OWNER: orchestrator (assembly). WORK ORDER: `prompt.md` and the human's later decisions
(`run-log.md`). Commit `383004d7aad4b7986af1f94cdd9b61e23453ade0`, env `dev`, us-east-2,
second account (sc2). CST = UTC-6.

Raw paths (under `experiments/b-emr-burst/raw/`): **A1** = `exp-20261129t161731z`
(live watcher, failed: AWS login expired), **B1** = `exp-20261130t041558z` (collection,
failed: pipeline TIMED_OUT). "A1" is a run label here, not experiment A. Both are kept.
`<cl>` = `emr/j-00958253RGZVH6EVRQG6`.

## Gate result

| Gate item | Result |
|---|---|
| At least one scale-out and one scale-in | MET, EMR only (below) |
| Metrics use synchronized timestamps | PARTLY: raw events carry UTC or offset times; all 30 CloudWatch series came back empty |
| Raw experiment data preserved | MET: both B runs imported write-once with SHA256SUMS; not yet committed |
| Costs and limits stated | MET as estimates; no per-account bill split |
| Failures reported | MET: both runs listed as failed in `experiments/derived/runs.csv` |

## Scale-out and scale-in evidence (EMR managed scaling, run B)

| Event | Live samples (A1 `capacity-samples.jsonl`, `activeInstances`) | Instance timeline (B1 `<cl>/instances.json`, `i-0ef580babd641ed0d`) |
|---|---|---|
| Scale-out 3 to 4 | 3 at 16:26:45.082Z (line 9), 4 at 16:27:51.565Z (line 10) | created 10:26:59.991 CST, ready 10:29:35.621 |
| Scale-in 4 to 3 | 4 at 17:58:02.882Z (line 88), 3 at 17:59:10.637Z (line 89) | ended 11:58:58.647 CST, "Instance group was resized." |

- "10:27" is the instance **creation** time (rounded); it was usable at 10:29:36. "11:59"
  is the instance **end** time (rounded). The managed-scaling decision and removal
  request times are not recorded.
- The fourth node was ready for about 77 s of the hadoop step (`<cl>/steps.json`: ended
  10:30:52.367). The scale-in came after Spark ended (11:57:44.041), during neptune-load.
- Policy: min 2, max 3, core max 2, units Instances
  (`<cl>/managed-scaling-policy.json`).
- A1 line 126 (18:40:45Z, 0 instances) is a failed read, not a scale-in.
- CloudWatch `TotalNodesRequested` and `TotalNodesRunning` are empty
  (B1 `cloudwatch.json`), and the requested counts per instance group are empty in every
  sample. Capacity "requested over time" is therefore NOT shown. No capacity plot exists.

## Experiment B results (100k snapshot, one run)

Execution TIMED_OUT, 10:15:30.161 to 14:15:30.161 CST, 14400 s
(B1 `describe-execution.json`).

| Stage | State seconds (B1 `execution-history.json`; `derived/pipeline-stages.csv`) | EMR step seconds (`<cl>/steps.json`) | Result |
|---|---|---|---|
| CreateCluster | 295.030 | - | done |
| HadoopIngest | 824.001 | 626 | COMPLETED |
| EntityResolution | 859.026 | 828 | COMPLETED |
| SparkAnalytics | 4155.804 | 4108 | COMPLETED |
| NeptuneBulkLoad | no exit; about 8266 (subtraction) | about 8275 | CANCELLED at the cap |
| load-dynamo, enqueue | - | - | never ran |

Records:
- Hadoop (B1 `manifests/hadoop/run-8f46260ecd2efb18-summary.json`, input/accepted):
  DBLP 100000/100000; OpenAlex 49749/49730 (19 rejected); Crossref 4516/4516;
  J07 2075610/2075610.
- Entity resolution (B1 `manifests/er/run-5c802b508ee56a63-summary.json`): input
  4605269; decisions 4561097: accepted 543851, conflict 22927, rejected 3928560,
  unresolved 65759; LLM adjudications 0.
- Spark (B1 `manifests/spark/run-72330a1a8e651ef2-summary.json`): SUCCEEDED, 116
  invariants, 0 failures; graph nodes 392350, edges 2201040, coauthor edges 1379776,
  researcher metrics 580359, communities 399222, semantic summaries 726841, paper
  abstracts 25078.
- Hadoop step logs (`derived/pipeline-hadoop-counters.csv`). Hadoop step, 8 jobs:
  launched maps 81, reduces 28, killed 3 and 5, shuffle 404125794 bytes. Entity
  resolution step, 2 jobs: maps 26, reduces 8, killed maps 2, shuffle 3450696982 bytes.
  Failed Shuffles 0 in both. Spark task and shuffle counts were not collected.

## Why B failed, and the WAITING cluster

See `findings-b.md`. In short: the Neptune loader client threw `OutOfMemoryError: Java
heap space` (B1 `emr-step-logs/.../stdout.txt`, from line 9); the search found no load ID
or record count; the 4 h execution cap then ended the run and the step was cancelled
(14:15:39.497, "Cancelled by user"). The execution timeout is not catchable, so no
terminate state ran. The human found the cluster WAITING and terminated it (about 14:25,
human-reported); the other three instances ended 14:22:48.643 (`instances.json`).

## Scaling-rule table (assignment), by carrying service

| Required component | Carried by here | As built | Exercised |
|---|---|---|---|
| EMR | transient cluster | managed scaling, units 2 to 3 plus primary | YES: one scale-out, one scale-in |
| Embedding workers | embeddingWorker | CPU target tracking, 1 to 3; NOT the required SQS backlog-per-task policy | no |
| Graph retriever | graphService (and in-process in queryService) | CPU target tracking, 1 to 3; latency alarm | no |
| Vector retriever | queryService | CPU target tracking, 1 to 3 | no |
| Rank and synthesis | queryService (same tasks) | CPU target tracking, 1 to 3; no queue | no |
| DynamoDB | project tables | capacity mode as in the data plan | no load; load-dynamo never ran |
| Step Functions and SQS | state machine, embedding queue and DLQ | state timeouts, Catch, redrive after 5 | execution timeout seen; queue unused (depth 0, `findings-b.md`) |

## Limitations

### Experiments not run

| Experiment | Cause |
|---|---|
| A (25k baseline) | Moved after B to the evening by the 08:55 reorder; then not run because about 6 USD was left across both accounts. No baseline, so B has no burst-versus-baseline comparison. |
| C (embedding backlog) | B ended before enqueue, so nothing was queued. No committed script can enqueue; the loader CLI by hand is not an approved path and needs administrator credentials. App not deployed (budget). |
| D (query load) | App not deployed (budget); graph very probably missing (B). Its 300 s level length is pinned in the committed config. |
| E (retrieval modes) | Computed from G's capture, and G did not run. |
| F (failure and recovery) | App and worker not deployed (budget). B's failure is not a substitute: it was not injected and no recovery was shown. |
| G (benchmark capture) | App not deployed (budget); graph very probably missing (B). Phase 16 has no frozen capture from this deployment. |

### Phase 14 gate items on sc2: all NOT MET
Services healthy, image digests, memory use, evidence-backed smoke answer and the alarm
check were not attempted: the app and observability stacks were never applied. An app
plan reached READY-FOR-APPROVAL and was not approved (`plan-app.txt`). The addendum's
condition for tearing down temp (a first evidence-backed sc2 answer) was never met; the
human tears temp down by their own decision. The retrieval modes, the smoke-answer fix,
the 3072 MiB memory and the image fix were checked offline or locally only.

### Missing from B because of its failure
Neptune graph very probably not loaded (inferred; final loader status not readable from
outside the VPC); DynamoDB metrics not loaded; no embedding units enqueued, so B filled
no vector index.

### Defects found in Part 2 (not fixed; code frozen)
1. Neptune loader client: Java heap OutOfMemoryError at 100k. Owner storage-engineer or
   infra-engineer (client heap).
2. The collector calls `aws emr list-instance-groups`, which the CLI rejects (126 errors
   in A1, 2 in B1). Requested and running group counts were never recorded.
3. `emr describe-cluster` was denied for lack of `ListBootstrapActions` (B1
   `errors.jsonl`). The Part 1 "last permissions" sweep missed it (seen in Phase 14).
4. All 30 CloudWatch series are empty (B1 `cloudwatch.json`); cause not established, and
   17 of the names were never verified offline.
5. The collector's `neptuneCostUsd` sums from execution start to collection time, not to
   execution end. `derived/pipeline-cost.csv` takes the last sample: A1's row shows 0
   from the failed read, B1's shows 0 peak instances. Do not quote those cells.
6. sc2 budget alerts did not work (human-reported), so the budget deny is not shown to
   protect anything either.
7. The embedding worker scales on CPU only.
Review MINORs carried from Part 1: `review-report-part1.md`.

## Cost statement, both accounts

Human-reported (2026-11-29, evening): management-account bill **16.11 USD plus unbilled
usage**; about **6 USD left across both accounts** of the 25 USD cap (gate lines updated
to 6.00). That implies about 19 USD used including unbilled usage (subtraction). No
per-account split and no billing export were read by any agent.

sc2 estimate, not a bill (about 09:40 to 22:16 CST):

| Item | USD | Basis |
|---|---|---|
| EMR, run B | 2.67 | B1 `capacity-samples.jsonl` `emrCostUsd` 2.674: four instances, creation to end, x 0.1925 per node-hour |
| Neptune, start of B to collection (about 12 h, includes idle) | 2.18 | same line, `neptuneCostUsd` 2.1764 at 0.1608 per NCU-hour. NOT the execution's cost |
| Two interface endpoints | about 0.25 | 2 x 0.01 per hour x about 12.5 h |
| Sum of the three | about 5.10 | excludes Neptune before B and after 22:16, Neptune storage and I/O, EBS, S3, KMS, logs, data transfer |

At the last read billing continued at about 0.18 USD per hour (Neptune 1 NCU and two
endpoints) until cleanup. By this estimate sc2 is under the 10 USD Phase 15 cap and the
18 USD sc2 limit. Temp: the Phase 14 figure was about 7 USD at the switch (`prompt.md`);
temp stayed up afterwards, and its Phase 14 report estimated 0.231 to 0.472 USD per
hour. That temp explains most of the rest of the 19 USD is an INFERENCE, not measured.

Prices: https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/<Offer>/current/us-east-2/index.csv,
read 2026-11-26 (Phase 12), NOT rechecked. Bedrock
(https://aws.amazon.com/bedrock/pricing/) was not verified; no experiment called it.

Limits as approved: pipeline cap 14400 s, Neptune 1 to 8 NCU, loader wait 7200 s, EMR at
most 4 instances; B manifest bound 4.75 USD (the human accepted that it was not enforced
automatically).

Elapsed time: Part 1 began about 00:48 CST on 2026-11-29; this report about 22:40 the
same day, about 22 h, including two usage-limit stops and the human's absence from
11:30 to 20:48. B's execution took 4 h.

## Reproduction

`experiments/analysis/analyze.py` was run twice (the second time to a scratch folder):
"analyzed 2 run(s); 169 missing-data entries", `diff -r` empty. Offline tests 23 of 23.
Output: `experiments/derived/`.

## Process deviations
See `run-log.md`: orchestrator below the high tier; step reports not saved as separate
files; `versions.md` not written; Part 1 repair not re-reviewed; this session killed an
`sbt check` it had not verified was its own (row R4); `STATUS.md` still shows pre-run
limits (it must not change the tree mid-phase); agents made read-only AWS calls in Part 2.

TEST RESULTS: Part 1 final `sbt check` exit 0, 1189 passed, 0 failed, 1 ignored.
VALIDATION RESULTS: the gate table. ASSUMPTIONS: human-reported items are marked.
RISKS: sc2 keeps billing until cleanup; raw and derived files are uncommitted.
BLOCKED-ON OWNER: none. BLOCKED-ON EVIDENCE: none.
NEXT GATE: the reviewer trace check (`review-report.md`), then READY-FOR-CLEANUP.
