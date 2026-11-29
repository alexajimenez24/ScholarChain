# Phase 15 experiments: how the human runs them

Nothing here has run against AWS. The runners are tested offline against fakes only.

## What is where

- `<id>/manifest.json`: what `scripts/run-experiment.sh` signs and enforces.
- `<id>/config.json`: snapshot, configuration, limits, concurrency, durations, stop
  conditions, cost bound and the commit placeholder. The manifest argument
  `config-sha256` pins it. The real commit is recorded in each run's `meta.json`.
- `<id>/run.sh` and `lib/`: the runners. The approved commit pins `lib/`.
- `<id>/raw/<run-id>/`: immutable raw data, written once by `lib/import_raw.py`.
- `analysis/analyze.py`: every table and plot, from raw only (Python standard library).
- `aws-api-calls.md`: every AWS call.

Offline check (no AWS):
`python3 -I -B experiments/analysis/test_experiments.py` and
`python3 -I -B experiments/lib/pin.py --check`.

## Cost bounds (USD)

| A | B | C | D | E | F | G | experiments | deployment allowance | total |
|---|---|---|---|---|---|---|---|---|---|
| 0.70 | 4.75 | 0.20 | 0.45 | 0 | 0.05 | 1.15 | 7.30 | 2.70 | 10.00 (the sc2 Phase 15 cap; deny at 14) |

- These are estimates, not enforced spend limits. B has no automatic cost stop.
- B and A cover EMR plus (B) Neptune during the execution. NAT, endpoints, Fargate and
  idle Neptune fall under the deployment allowance.
- 2.70 buys about 5.6 to 11.3 deployed hours at 0.240 to 0.481 USD per hour: the Phase 14
  estimate of 0.231 to 0.472 (another account, model off, basis not rechecked) plus about
  0.009 for query-service going from 1024 to 3072 MiB (Fargate GB-hour price assumed
  0.004445, not verified). Each extra D query task costs about 0.034 per hour.
- G rose from 0.80 to 1.15 for three modes (99 queries). C fell to 0.20 and D to 0.45,
  so the total is unchanged. D now sends at most 20 queries (5 per level).
  There is no margin: check the billing console after A and after B, and park or tear
  down the window as soon as the last run is imported.
- LLM token prices in `config.json` are NOT verified. Check the Bedrock pricing page.

## Human gate (before any run)

`docs/agent-runs/phase-15/human-gate.md` needs `APPROVED-COMMIT`,
`APPROVED-ENVIRONMENT: dev`, `COST-ESTIMATE-USD` (at least 4.75, the largest manifest),
`BUDGET-REMAINING-USD` and one line per approved manifest. Get each line with
`sha256sum experiments/*/manifest.json`, then write
`APPROVED-EXPERIMENT-SHA256: <hex>`.
HEAD must not move and the tree must stay clean until the last run has ended.
Do not import raw data before then.

In every shell: `cd ~/scholarchain && source toolchain/env.sh`, then
`export AWS_PROFILE=sc2-deploy AWS_REGION=us-east-2`.
`RX` below means `scripts/run-experiment.sh --env dev --phase 15 --manifest`.
Add `--dry-run` first: exit 0 means the local checks pass.
Never run two pipeline executions at once.
Every `run-experiment.sh` run ends by scaling all three services to 0, success or not.
The next runner restores the ones it needs.

## API token (D, F, G)

The client reads `SCHOLARCHAIN_SMOKE_TOKEN` (as `scripts/smoke-test.sh` does). It keeps
it in memory and never logs or stores it. It refuses a token that would expire during the
run (tokens last 60 minutes, so get a new one before D and before G).
Run this in your own shell. The secret stays in a shell variable, `printf` is a shell
builtin, and curl reads the credential on stdin, so it is in no file, argument list or
history value. Do not run it with `set -x`.

```bash
p() { AWS_PROFILE=sc2-admin aws ssm get-parameter --region us-east-2 --name "/scholarchain/dev/app/auth/$1" --query Parameter.Value --output text; }
POOL="$(p user-pool-id)"; CID="$(p client-id)"; URL="$(p token-url)"; SCOPES="$(p scopes)"
SECRET="$(AWS_PROFILE=sc2-admin aws cognito-idp describe-user-pool-client --region us-east-2 --user-pool-id "$POOL" --client-id "$CID" --query UserPoolClient.ClientSecret --output text)"
export SCHOLARCHAIN_SMOKE_TOKEN="$(printf 'user = "%s:%s"\n' "$CID" "$SECRET" | curl --silent --fail --config - --data-urlencode grant_type=client_credentials --data-urlencode "scope=$SCOPES" "$URL" | python3 -I -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')"
unset SECRET
```

## Run order

Order (human decision, 2026-11-29): deploy foundation, data, compute, then run B
immediately, BEFORE the app stack. A, C, D, F and G run after app and observability.

Preconditions for B: foundation, data and compute deployed at the approved commit, the
gate lines written, data planned with `--window on` (Neptune), compute with `--window on`
(EMR and SQS endpoints) and re-planned against the Neptune endpoint. A also needs the
compute window on. Deploy commands are in the Part 2 runbook.

### 1. B: burst (about 3 h expected, unmeasured; bound 4.75, not enforced automatically)

```bash
scripts/run-bounded-pipeline.sh --env dev --phase 15 --snapshot-dir datasets/samples/local/2026-11-24 --neptune-load true --embed-units 8000 --keep-services
RX experiments/b-emr-burst/manifest.json
# about 20:00, after the execution has ended; keep the flag if app is not yet deployed
scripts/run-bounded-pipeline.sh --env dev --finish <run label> --keep-services
```

Without the app stack there is no app SSM cluster name. So without `--keep-services` the
exit guard of the start (and of the finish) prints `GUARD-FAILED` and the script exits 1.
With it, a successful start or finish prints `SERVICES-KEPT`. A failed one still tries
the scale to zero and prints `GUARD-FAILED` (expected without the app). Drop the flag on
the finish only if the app is deployed by then.

The watcher (`RX` B) may be started right after the B start and left running: keep the
laptop awake and the login valid. `run-experiment.sh` has no keep-services option, so
without the app its exit guard prints `GUARD-FAILED` for ECS and exits 1, even when the
watch succeeded. `experiment-record.txt` (line `exit=`) holds the entrypoint's own exit
code. If the watcher is run only after the pipeline ended, it still collects, but takes
a single live capacity sample; capacity over time then relies on the CloudWatch and EMR
instance timelines it collects.

Watch this terminal. The watcher only advises: it stops nothing.
Expected: EMR requested and running go from 3 to 4 nodes (scale-out). A scale-in is
managed scaling removing the fourth node BEFORE the cluster terminates. Release at
termination is not a policy scale-in. If either is missing, that is a result: report it
and ask before another run. `finish` prints `==> SERVING-MANIFEST <uri>`; keep it.

Checkpoints, and what to do:

| When | Action |
|---|---|
| each status line | note `cost-emr` plus `cost-neptune` |
| WARN at 3.80 USD | decide within a few minutes; continue only if the load is clearly ending |
| Neptune load 100 min in and NCU still 8 (last 10 min at 7.5 or more) | ABORT |
| load not started 170 min after the start | ABORT |
| cost 4.50 USD, 240 min, or more than 4 instances | ABORT |

If the watcher stops at its 220 min limit while the execution runs, it ends as a failed
run and its guard reports `CLUSTER-STILL-ACTIVE` (expected then). Run the same `RX`
command again at once. If your terminal dies, do the same.
Expected cost is 3.03 to 3.34 USD with linear speed-up, plus 0.16 USD per 1000 s of
load-dynamo (infra-engineer figures, Phase 12 prices, not rechecked). At 8 NCU the
expected load is pinned for 60 to 71 min. To fit the 4 h execution cap (loader wait
7200 s, execution 14400 s) the load needs a speed-up of at least 1.86x to 2.21x
(unmeasured). The automatic bounds allow about 5.33 USD. The true tail worst case is
about 9.64 USD: the cluster can outlive the 14400 s cap, and a started Neptune bulk load
keeps running. So the 4.75 USD bound is NOT enforced automatically. The human is away
11:30 to 20:00: nobody acts on an ABORT advisory in that time, and a watcher that
reaches its 220 min limit is not restarted until the return. On return, check the
execution, the EMR clusters and the Neptune NCU, and use the Abort steps if needed.

### Abort

The watcher prints this at its start.

1. Stop the execution (this does NOT stop the cluster). Take the `execution=` line of
   `target/pipeline-evidence/<label>/run-start.txt`, replace `<account-id>` in your shell
   only, and run
   `aws stepfunctions stop-execution --region us-east-2 --execution-arn <arn>`.
2. Terminate the cluster, keep the evidence, park the services:
   `AWS_PROFILE=sc2-admin scripts/run-bounded-pipeline.sh --env dev --finish <label>`.
   Expected: `PIPELINE-FINISHED ... status=ABORTED` and no `CLUSTER-STILL-ACTIVE`.
   Without the app stack, add `--keep-services`, or the exit guard prints
   `GUARD-FAILED` for ECS and the finish exits 1.
3. B only. The Neptune bulk load runs inside Neptune and outlives the cluster:
   `AWS_PROFILE=sc2-admin aws neptune stop-db-cluster --region us-east-2 --db-cluster-identifier scholarchain-dev-graph`.
   This is an emergency CLI write by you; it has not been tried mid-load. Confirm the
   NCU metric falls to 0 and the cluster shows `stopped`. A stopped cluster restarts by
   itself after 7 days, so follow with the Terraform window-off plan and apply, or with
   a restart if you continue. If the stop is refused, turn Neptune off through the
   Terraform path.
4. Run the `RX` B command once more: it collects the aborted run (recorded as failed).

### 2. After app and observability: serve B's run, then C at once (bound 0.20)

Plan and apply the app with `--serving-manifest <uri from B>`. That starts all three
services, so the worker begins draining. Start C immediately:

```bash
RX experiments/c-embedding-backlog/manifest.json
```

C scales the worker to 0, records the held backlog (at most 31341), takes 3 min of
baseline, releases the worker (1 to 3 tasks) and samples every 30 s until empty.
When it prints `==> worker released`, run `scripts/smoke-test.sh` from a second terminal
(it needs all three services). The smoke queries share the services, not the worker.
Expected: backlog near 31341 minus the few messages processed before the hold, falling
to 0; DLQ 0; exit 0. Drain time is unmeasured (limit 170 min). The queue-age alarm
(30 min) will probably fire, because B's messages are old.
The only embedding-worker policy is CPU target tracking, and the work is mostly waiting
on I/O, so there may be no scale-out. Report that as a result.
If C fails part way, the messages stay queued and a rerun is a new run.

### 3. G: benchmark capture, which also feeds E (bound 1.15, about 30 min, unmeasured)

Get a token, then `RX experiments/g-benchmark-capture/manifest.json`.
Expected: `ready after ...s`, then 99 `bq-v1-NN/<mode> status=200` lines (each question
in fused, graph-only and vector-only), exit 0. It pins query-service to one task and
refuses while the queue is not empty.
Vector-only abstains on every structural question with a fixed reason: that is a
captured result, not a failure. Error statuses are kept. A 422 `unsupported_constraint`
on `retrievalMode` stops the run (the deployed build lacks the field).
It stops at an LLM estimate of 1.05 USD. The loop is per question, so a partial run
still compares the same questions across modes.
The API returns no rank: `rank` is the position in explain `evidence.scoreComponents`
(bundle order: deterministic, identity, then semantic by score).
The API does not echo the mode, so the analysis checks skipped stages and evidence types
(`modeCheckViolations`, expected 0). E needs no run.

### 4. D: query load (bound 0.45, about 55 min)

Get a new token, then `RX experiments/d-query-load/manifest.json`. Close other heavy
programs. Expected: readiness, four levels (1, 5, 10, 25 clients, at most 5 min each;
a level ends early at its request caps), a 20 min idle tail, exit 0.
429 answers are likely at 10 and 25 clients (API throttle 10 per second, burst 20).
503 answers are possible while a new query task still loads the served run: the
container health check is liveness only.
A level can end quickly because of the caps, which may be too short for scale-out
(target tracking needs about 3 minutes of high CPU; scale-in about 15 quiet minutes).
No scale-out or scale-in is a result: report it and ask before anything more.

### 5. F: poison message (bound 0.05, about 30 min)

With the same or a new token: `RX experiments/f-poison-message/manifest.json`.
Expected: one message sent; it arrives in the DLQ after about 15 min (5 receives,
180 s visibility); the receive count is 5 or more; the runner saves it and deletes only
that message; the queue is 0; one worker runs; the idempotency replay says `replayed`;
exit 0. The `worker-errors` and `embedding-dlq-not-empty` alarms may fire and should
clear later.

### 6. A: baseline (about 50 min, bound 0.70)

Run it after app and observability, when no other runner or pipeline run is active (its
start and finish scale the services to 0).

```bash
scripts/run-bounded-pipeline.sh --env dev --phase 15 --snapshot-dir datasets/samples/local/2026-11-24-25k --neptune-load false --embed-units 0
RX experiments/a-emr-baseline/manifest.json
scripts/run-bounded-pipeline.sh --env dev --finish <run label>
```

Expected: `==> PIPELINE-STARTED`; the watcher prints one status line a minute; the
execution ends SUCCEEDED; the watcher waits 5 min, collects and exits 0; finish prints
`PIPELINE-FINISHED`.
"Minimum capacity" means the deployed policy's start (primary plus 2 core). Managed
scaling may still add one node: Terraform is not changed for A, and the data shows what
was used.
Abort if it prints `ABORT-ADVISORY` (cost 0.65, 90 minutes, more than 4 instances).

### After any failed or interrupted run

Check active EMR clusters and running ECS tasks. Do not delete anything under `target/`.
A rerun gets a new run ID; both runs stay in the results.

## After the last run

```bash
python3 -I -B experiments/lib/import_raw.py
python3 -I -B experiments/analysis/analyze.py
python3 -I -B experiments/analysis/analyze.py --out /tmp/scholarchain-derived-check
diff -r experiments/derived /tmp/scholarchain-derived-check && echo reproduced
grep -rnE '(^|[^0-9a-f.-])[0-9]{12}($|[^0-9a-f.-])' experiments/*/raw | head
```

Expected: `IMPORTED n files` per run, `reproduced`, and no account ID among any matches
of the last command (look at each match before committing). `missing.csv` lists every
absent file, failed pull and empty metric. Failed runs are imported and listed in
`runs.csv`.
Collect soon: stopped ECS tasks are listed only for a short time.

## Known limitations

- Retrieval modes need the build with `options.retrievalMode` (retrieval-mode-v1).
  Rank is derived from bundle order; across partitions it is not a relevance rank.
- D sends at most 20 queries, so its query p95 and p99 per level (about 5 samples) are
  little more than maxima. Graph-read percentiles have many more samples.
- G cannot send the benchmark's `rankingMetric`; the question text alone carries it.
- Embedding workers scale on CPU, not on SQS backlog per task as the assignment asks
  (`infra/modules/ecs-service/main.tf`).
- Spark shuffle and task counts are not recorded by the job or collected. Hadoop task and
  shuffle counters come from EMR step logs; whether those logs print them is unverified.
- CloudWatch names marked `nameVerified: no` (most EMR node metrics, several SQS counts,
  DynamoDB throttle events, API IntegrationLatency, Bedrock latency, openCypher rate) were
  not verified offline. EMR may publish at 5 minute steps. The `list-instances` timeline
  is the exact record of provisioned and released capacity.
- S3 Vectors latency is the explain `semantic` stage (includes the embedding call). Neptune
  latency is the explain `graphCalls` time. LLM latency is the `synthesis` stage.
- D reads explain for every successful query. With more than one query task an explain
  can reach another task and answer 404, because audit records are in memory.
- D's latencies include this machine's network path, and the laptop can limit the load.
- F shows worker redelivery and DLQ, plus API idempotency. It does not deliver a valid
  message twice to the worker.
- Risk, unmeasured: query-service (3072 MiB after the T6 apply, JVM heap at 75 percent)
  loads the 100k directory and metrics into memory. If C, G or D never become ready,
  look for an out-of-memory exit first.
- Running cost lines use list prices and instance lifetimes, not the bill.
