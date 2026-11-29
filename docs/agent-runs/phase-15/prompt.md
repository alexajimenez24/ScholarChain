# Phase 15: run the data pipeline and elasticity experiments

## Work order (from docs/spec/assignment.md)

```text
Use the experiment-engineer agent to execute approved ScholarChain data and elasticity experiments without modifying production algorithms.

Experiment A: Hadoop and Spark baseline
- Run the bounded corpus at minimum EMR capacity.
- Record input records, output records, task counts, duration, shuffle, failures, and estimated cost.

Experiment B: Hadoop and Spark burst
- Run a larger manifest or higher partition count.
- Observe EMR managed scaling or the approved instance-fleet response.
- Record requested, provisioned, and released capacity over time.

Experiment C: embedding backlog
- Enqueue a controlled number of text chunks.
- Observe SQS queue depth, embedding-worker task count, throughput, retry count, and drain time.

Experiment D: query load
- Run at least four concurrency levels such as 1, 10, 50, and 100 concurrent clients, adjusted for budget.
- Measure p50, p95, p99 latency, throughput, error rate, ECS task count, CPU, memory, Neptune latency, DynamoDB throttles, vector-query latency, and LLM latency.

Experiment E: retrieval modes
- Compare graph-only, S3-Vectors-only, and fused retrieval.

Experiment F: failure and recovery
- Trigger one safe failure such as a worker termination, transient downstream failure, or poison message.
- Show retry, dead-letter, idempotency, and recovery behavior.

Rules:
- Every experiment has a committed YAML or JSON manifest.
- Raw metrics are immutable after collection.
- Derived plots and tables are reproducible from scripts.
- Record commit SHA, dataset snapshot, configuration, resource limits, start and end time, Region, and run IDs.
- Never silently discard failed runs.
- Do not tune the implementation during a run and report the result as one experiment.

Produce raw data, plots, a results summary, and a limitations section.
```

Gate: at least one scale-out and one scale-in event are shown; metrics use synchronized timestamps; raw experiment data is preserved; costs and limits are stated; failures are reported, not edited out of existence.

## Addendum from the human architect for this repository

**Scope.** The Phase 15 gate, plus three things it depends on: (1) moving the deployment to the second AWS account, (2) the Phase 14 carry-over items listed below, and (3) the Phase 14 gate items that were not met (services healthy, image digests verified, an evidence-backed smoke answer, observability deployed with no critical alarm active), done on the new deployment. Nothing beyond that. Any other item from docs/agent-runs/phase-14/agent-report.md (C1 to C13) that is not listed here is recorded as a limitation, not worked on.

**Why the account changes.** In the Phase 14 account ("temp"), every Bedrock call returns `ValidationException: Operation not allowed` (authorizationStatus NOT_AUTHORIZED). AWS Support says authorization takes 2 to 3 business days, which is after the deadline. A second account in the same organization ("sc2") is authorized. The human verified there, read-only: Haiku 4.5 through `us.anthropic.claude-haiku-4-5-20251001-v1:0` answers, Titan Text Embeddings V2 answers, and the EC2 On-Demand Standard vCPU quota is 16 (an increase to 32 was requested). Everything is deployed fresh in sc2 under the same environment name `dev` in us-east-2. temp stays up, untouched, as the fallback until the sc2 app returns its first evidence-backed answer. Then the human tears temp down.

**Profiles.** `sc2-admin` is the human's administrator login for sc2 (exists). After the sc2 foundation apply the human creates `sc2-deploy` (assumes `scholarchain-dev-deployment` in sc2, source profile `sc2-admin`) and `sc2-tf` (a `credential_process` wrapper around `sc2-deploy`, because Terraform cannot use `aws login` sessions). The profiles `default`, `scholarchain-deploy` and `scholarchain-tf` stay pointed at temp. No agent makes any AWS call in Part 1.

**Budget.** The $25 limit is for the whole project across both accounts. temp has spent about $7 by the switch. So sc2's budget limit is $18, and its deny action must fire early enough that the combined spend cannot pass $25 (deny the deployment role at $14 in sc2). Scale the alert thresholds to match. Total Phase 15 spend in sc2, including deployment, is capped at $10; each experiment manifest states its own bound.

**Who does what.** The human runs every apply, every pipeline start, every command that creates billable load (experiment runners, load generators, enqueue scripts), cleanup.sh and every commit. Agents write code, plan, read AWS through the sc2 deployment role (Part 2 only), collect and analyse metrics, and report. No agent commits. Never two pipeline executions at once. After any interrupted or failed run, check for active EMR clusters and running ECS tasks. HEAD does not move during an experiment; a fix means a new commit, then re-plans, then a rerun recorded as a separate run.

**Keep usage low.** Read only the files your step needs. Keep each report under 80 lines with the required fields. The orchestrator reads only each report's STATUS, TEST RESULTS, VALIDATION RESULTS and BLOCKED-ON lines unless a decision needs more, and does not restate earlier reports. code-reviewer stays on the standard tier and reviews only the diff it is given. At most one repair round per review, and only for CRITICAL or MAJOR findings.

## Part 1: tonight, unattended, offline (no AWS calls, no applies)

The human is asleep. Don't stop to ask. Take the most reasonable reading, record each choice and why in the step report, and carry on. Stop only at the end of Part 1, or for BLOCKED-ON, routed as the rules say. Route each item to the agent that owns the files.

1. **Migration prep.**
   - Set `infra/backend/dev.s3.tfbackend` to the sc2 state bucket named in `~/.scholarchain/sc2-state-bucket.txt`. The human created it with versioning, AES256, public-access block and tags.
   - Record the temp bucket name `scholarchain-tfstate-30a68cd5` in infra/README.md under an "Account history" note.
   - Search the repository for anything account-specific (IDs, ARNs, bucket names, profile names) that would break in a new account. Fix it or report it.
   - Set the sc2 budget values above in the environment files. Change module code only if the values are hardcoded.
   - Document the temp teardown: the human runs `scripts/cleanup.sh` from a `git worktree` checked out at the Phase 14 close commit (its backend still points at the temp bucket), with `AWS_PROFILE=default`. State what cleanup.sh will list and delete, from the code. Say whether it can be dry-run, and how.
2. **Phase 14 carry-overs.**
   - **(C-jar)** In every service image, `/opt/scholarchain` must have mode 0755. At present COPY leaves the directory at 0644, and the non-root uid 10001 cannot enter it, so every container exited 1 with "Unable to access jarfile". Add a package-time check that runs each built image as uid 10001 and reads the jar, and fails the package step if it can't.
   - **(C-post-load)** The execution failed after neptune-load COMPLETED and before load-dynamo was added. Use the archived history in `target/pipeline-evidence/run-20261128t195548z-bc4d671/` to find the failing state, and fix it.
   - **(C-neptune)** The 25k load took about 57 minutes pinned at the 2.5 NCU maximum. Raise the Neptune Serverless maximum to 16 NCU, keeping the minimum at 1. Raise the loader wait so a 100k load fits, keeping the loader wait, the EMR step bound and the state machine's timeouts consistent and bounded.
   - **(C-iam)** The deployment role needs `ecs:ListTasks` and `ecs:DescribeTasks` scoped to the project cluster, and `iam:GetRole` on the EMR cleanup service-linked role, so it can plan foundation. Then do a mandatory sweep: for every create, update and delete API that the observability stack and the Phase 15 experiment and collection scripts will call through the deployment role, check the Service Authorization Reference "Dependent actions" column. Add every missing action in one change, scoped as tightly as AWS allows, and list each one with its source. This is meant to be the last permissions change.
   - **(C-dup)** `scripts/run-bounded-pipeline.sh` refuses to start while an execution of the pipeline state machine is RUNNING.
   - **(LLM)** The sc2 app is planned with `LLM_ENABLED=true`, and the pipeline's embedding path uses Titan Text Embeddings V2.
3. **Experiment manifests (experiment-engineer).** No production-algorithm changes. experiment-engineer writes one manifest per experiment, plus manifest G, in its own territory. Each manifest records: a commit SHA placeholder, dataset snapshot, configuration, resource limits, concurrency levels, durations, the metrics to collect, the stop conditions and a cost bound. `scripts/run-experiment.sh` (Phase 13) runs only manifests approved through the Phase 13 approval mechanism. Make sure each runner and collector exists, or write it in the experiment territory:
   - collectors write raw data once, to `experiments/<experiment>/raw/<run-id>/`, with UTC timestamps, run IDs, commit, snapshot, configuration and Region; CloudWatch is pulled at one-minute resolution for the exact run window;
   - one committed analysis script (Python from the repository's virtual environment, or Scala) builds every table and plot from the raw data only.
   Bounds, unless a manifest the human approves says otherwise:
   - **A:** the 25k snapshot `datasets/samples/local/2026-11-24-25k` at minimum EMR capacity, with `--neptune-load false --embed-units 0`.
   - **B:** the 100k snapshot (find its directory under `datasets/samples/local/`). EMR maximum as set in Terraform, never raised, within the vCPU quota (16 unless the human reports 32). `--neptune-load true`. B's graph and manifest serve the app for C, D, F and G. B must show an EMR scale-out and scale-in.
   - **C:** the embedding backlog is at most the number of units the sample produced in Phase 08. Don't pad it. It fills the vector indexes that G uses. Record queue depth, desired and running tasks, retries and drain time.
   - **D:** 1, 5, 10 and 25 concurrent clients, at most 5 minutes each. The load client lives in the experiment territory and runs from this machine. Record that client-side latency includes the network path from this machine to us-east-2. Record ECS task counts, so a service scale-out and scale-in can be shown.
   - **E and G (merged, to save cost):** G runs the versioned Phase 09 benchmark question set against the deployed `POST /v1/query` in graph-only, vector-only and fused modes. It saves the raw answers, retrieved items with ranks, evidence IDs and latencies. E's comparison table is computed from G's raw capture. There's no scoring in this phase; Phase 16 scores the frozen raw data offline.
   - **F:** one safe failure only: a poison message into the embedding queue, or one embedding-worker task stopped through the documented path. Show the retry, dead-letter, idempotency and recovery behaviour.
   - If no scale-out or scale-in happens inside these bounds, report that as a result and ask the human before going further.
   The scaling-rule table in the assignment also applies. In this repository, queryService carries the vector-retriever, ranking and synthesis roles, and graphService is the graph retriever (the Phase 12 consolidation). Report each row of the table against the service that carries it.
4. **docs:** update STATUS.md with the Phase 14 outcome and the Phase 15 plan (documentation-engineer, low tier).
5. **Review and finish.** One narrowed code-reviewer pass on the Part 1 diff, at most one repair round, and a final `sbt check`. Then report:
   - the files changed, and the exact `git add` and `git commit` commands;
   - the Part 2 runbook: the human's commands in order, with the expected result of each.
   **Then STOP.**

## Part 2: with the human (after the Part 1 commit)

No production algorithm, Terraform, script or service code changes after the Part 1 commit, and nothing is tuned during a run. A defect found in Part 2 is reported and carried to its owner. If it blocks the gate, the human decides whether to fix it, which means a new commit, re-plans and a rerun recorded as a separate run.

1. **Deploy in sc2,** with the same pattern as Phase 14: plan one stack, stop at READY-FOR-APPROVAL, the human adds the approval line to `docs/agent-runs/phase-15/human-gate.md` and runs deploy.sh, then verify. Order: foundation (planned and applied by the human with `sc2-admin`), profile setup, data, compute, app, observability.
2. **Phase 14 gate items on sc2:** services healthy, image digests match the commit, memory use, an evidence-backed smoke answer, no critical alarm active.
3. **Manifests:** report READY-FOR-APPROVAL with the list; the human approves them.
4. **Runs,** ordered to keep elapsed time short. The human runs each experiment through `scripts/run-experiment.sh`. Then collection and the analysis script, rerun once from scratch to show it reproduces.
5. **Tear down temp:** once sc2 has returned its first evidence-backed answer, the human tears temp down (worktree procedure from step 1).
6. **Report:**
   - `agent-report.md` in `docs/agent-runs/phase-15/`, with the results summary, the per-experiment tables, the scale-out and scale-in evidence, the limitations, and a cost statement covering the whole phase in both accounts, with elapsed time and pricing URLs and dates;
   - one fresh read-only code-reviewer check that every number in the summary traces to raw data (`review-report.md`), with no repair round;
   - READY-FOR-CLEANUP, with the list of running resources in sc2. Only the human runs cleanup.sh.

**Machine limits** (8 GB laptop, 5 GB for WSL; these apply to Part 1 too): one sbt, terraform or load-client process at a time. No background shells, and no polling or wait loops. Every command runs in the foreground with a bounded timeout. If the harness moves a command to the background, start nothing else and don't poll; wait for it.

The account ID, access keys, session tokens, passwords and secret values never appear in any file, report or log.

**Go/no-go:** if the sc2 app has not returned an evidence-backed answer by 15:00 on 2026-11-29, stop the migration and report. The human will decide whether to finish in temp without Bedrock.
