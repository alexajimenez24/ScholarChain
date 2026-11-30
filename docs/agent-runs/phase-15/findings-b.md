# Experiment B findings and limitations (orchestrator, 2026-11-29 about 21:25 CST)

Sources: deploy-engineer read-only hand-back (AWS), experiment-engineer and
infra-engineer hand-backs (code only), and the orchestrator's read of
`target/experiments/b-emr-burst/exp-20261129t161731z/`. Times are UTC.

## Observed

- Run `run-20261129t161529z-383004d` ended TIMED_OUT at 20:15:30 (14400 s cap).
- Steps: cluster 16:15:30 to 16:20:25; Hadoop 16:20:26 to 16:30:52; entity resolution
  16:34:10 to 16:47:58; Spark 16:48:28 to 17:56:17; neptune-load from 17:57:44,
  CANCELLED (exit 143) after 8274 s.
- neptune-load stdout and stderr: repeated `java.lang.OutOfMemoryError: Java heap
  space` in the loader client. No load ID, status, record count or error count logged.
- The heartbeat line "idle heartbeat: touching ... isbusy" appears in the step log.
- Neptune since 16:00: storage about 139.4 to 140.6 MB, write I/O flat about 10k per
  30 min, capacity 1 NCU (one short 2.5 peak), CPU maximum raised to about 21 to 25%.
- DynamoDB researcher-metric and run-ledger: approximate item count 0 (lags up to about
  6 h; Scan denied). load-dynamo and enqueue never ran. Embedding queue and DLQ: 0.
- Spark run manifest and semantic summaries exist (726,841 rows, dimension 256).
- B watcher (live samples, about one a minute): active EMR instances 3 at 16:17:46,
  **4 at 16:27:51 (scale-out, during Hadoop)**, **3 at 17:59:10 (scale-in, during
  neptune-load)**. The instance-group requested/running field is empty in these samples.
- The watcher run `exp-20261129t161731z` FAILED at 18:41:46: the AWS login expired. Its
  last sample (0 instances) is a failed read, not a capacity observation. CloudWatch,
  history and EMR timelines were not collected. The failed run is kept.

## Not established

- The final server-side loader status (VPC only). That B's graph is not loaded is an
  inference from the storage and write metrics ("very probably"). Why CPU stays raised
  is unknown.
- That the heap error, not the cap, is the cause: no load was ever reported as started,
  so a longer cap probably would not have helped (inference).

## Limitations of Phase 15 (from B's failure: loader heap error, ended by the 4 h cap)

- Neptune graph very probably missing: graph-backed answers, the evidence-backed smoke
  answer, G and E graph results and D graph reads cannot be expected.
- DynamoDB researcher metrics missing.
- The 8000 embedding units per type were never enqueued; vector indexes not filled by B.
- Experiment C: no committed script can enqueue. A hand-run of the loader CLI is not an
  approved path and needs administrator credentials (the deployment role lacks
  run-ledger GetItem and PutItem).
- Experiment A not run.
- D's 300 s level duration is pinned by the committed config; 2 minutes per level is not
  possible without a code change.
- sc2 budget alerts do not work (human). The budget deny uses the same budget data and
  is not to be relied on. Combined spend may be at or above 25 USD (human).

## App plan (READY-FOR-APPROVAL, not approved, not applied)

Plan SHA-256 `f885a215a5fc2d49905d1a789c1cefbc1a6c98aca7bbee66cc702bf1f133b11f`:
63 add, 0 change, 0 destroy, 0 stateful; 2 inline IAM policies (execution; synthesis,
Haiku 4.5 profile only); query-service 512 CPU and 3072 MiB; NAT and Elastic IP;
serving manifest is B's. `llm_enabled` is true in `app.json` (container values show only
after apply). Billing now about 0.18 USD/h; with the app about 0.31 USD/h plus NAT data
and Bedrock (list prices, not rechecked).

The deploy-engineer filled `TF_VAR_owner` from the deployed queue's owner tag without
printing it. `head-bucket` on the state bucket returned 403 for both sc2 profiles; the
account was identified by the sc2 state keys instead.
