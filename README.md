# ScholarChain

<!-- Owner: documentation-engineer. Rewritten in Phase 17 task D1 (2026-11-30). Every
command marked "replayed" was run again in Phase 17; the records are in
docs/agent-runs/phase-17/replay/d1/. -->

**Student:** Alexa Jimenez (ajime72@uic.edu).
Individual project.

## Final report and video

- Final report: https://github.com/alexajimenez24/ScholarChain/blob/v1.0-final/reports/final-report.md.
  The report source is [reports/final-report.md](reports/final-report.md) (Phase 17
  task D3).
- Demonstration video: https://youtu.be/bXfGF3VTvR8.
- Deployed application: none; the cloud environment was removed (see "Cleanup path and
  final cloud state").
- Archived experiment results: [experiments/](experiments/README.md) and
  [docs/evaluation.md](docs/evaluation.md).
- Deliverable index: [docs/deliverables.md](docs/deliverables.md).

## Problem statement

Questions about how computer-science researchers collaborate (who worked with whom, how
closely, in which period, through which paths and communities) are easy to ask and easy
to answer wrongly.
Names are ambiguous across sources, coauthor counts depend on identity decisions, and a
language model will state numbers it cannot support.
ScholarChain processes DBLP plus open scholarly enrichment data with Hadoop MapReduce
and Spark, resolves researcher identities with an auditable policy, builds a temporal
weighted coauthorship graph, and answers collaboration questions through a Graph-RAG
workflow in which every numeric, identity and path claim must cite evidence IDs, and
claims without support are removed or labeled.
The full assignment is [docs/spec/assignment.md](docs/spec/assignment.md).

## What was and was not achieved (read this first)

This section states the final state; each item links to its evidence.

- **No deployed query was ever answered in the cloud.**
  In Phase 14 the app stack was applied, but all three services exited at start with
  "Unable to access jarfile" ([phase-14 gate](docs/agent-runs/phase-14/human-gate.md)).
  In Phase 15 the app stack was not deployed
  ([phase-15 gate](docs/agent-runs/phase-15/human-gate.md)).
- **S3 Vectors was never populated**, and **no LLM or embedding call was ever made by
  the deployed system**.
  Bedrock returned NOT_AUTHORIZED in the first account ("temp",
  [phase-14 gate](docs/agent-runs/phase-14/human-gate.md), "External limits"); the
  second account ("sc2") was authorized but was used only for experiment B, which timed
  out before its embedding step ([phase-15 gate](docs/agent-runs/phase-15/human-gate.md)).
- **The DynamoDB metrics were never loaded at 100k**, nor at 25k: the Phase 14 run
  failed before its `load-dynamo` step ran
  ([phase-14 report](docs/agent-runs/phase-14/agent-report.md)).
- **Scale.**
  The integrated run is at 25,000 DBLP works: locally in Phase 08 (Hadoop, entity
  resolution, Spark) and on EMR in Phase 14, where Hadoop, entity resolution, Spark and
  the Neptune bulk load completed (`LOAD_COMPLETED records=8149564`, run
  `run-20261128t195548z`).
  The 100,000-work EMR run (experiment B, `run-20261129t161529z-383004d`) completed
  Hadoop, entity resolution and Spark; the Neptune load ran out of memory and the run
  ended at the 4 h cap (TIMED_OUT, [INC-001](docs/incidents/INC-001.md)).
  B's Spark run summary records 686,337 coauthor edges among 271,619 researchers in the
  1950-2026 window ([run-72330a1a8e651ef2-summary.json][b-spark], `report.windows[0]`).
- **Enrichment datasets: two, fewer than the three the assignment requires.**
  The dataset manifest marks three enrichment sources besides DBLP as required:
  OpenAlex, Crossref and ORCID
  ([datasets/dataset-manifest.yaml](datasets/dataset-manifest.yaml); the schema gate
  prints "required: dblp, openalex, crossref, orcid").
  Both pipeline snapshots (25k `2026-11-24-25k` and 100k `2026-11-24`) contain only
  OpenAlex and Crossref files; no ORCID file was processed.
  Evidence: B's Hadoop manifest has an empty `orcid` input
  ([run-8f46260ecd2efb18.json][b-hadoop]).
  The 25k Hadoop report says "There was no ORCID file, so the ORCID stage was skipped"
  ([step-S2b](docs/agent-runs/phase-08/step-S2b-hadoop-engineer-report.md)).
  OpenAlex is partial: 50,000 of 90,285 DOIs, stopped by the API's daily limit
  ([phase-08 gate](docs/agent-runs/phase-08/human-gate.md)).
- **Experiments: only B ran, and it failed (TIMED_OUT).**
  A, C, D, E, F and G never ran, so there is no experiment G raw data
  (`experiments/g-benchmark-capture/` has no `raw/` folder).
  The Phase 14 smoke test was not run either (the services never started).
- **Deviations without instructor approval:** the scale below the recommended 100,000
  works, the partial OpenAlex fetch, the switch from the temp account to sc2, and the
  missing experiments ([phase-17 prompt](docs/agent-runs/phase-17/prompt.md), human
  additions).
  The instructor moved the deadline to 2026-11-30 20:00 CST.
- **Final cloud state: removed.**
  Both accounts were torn down with `scripts/cleanup.sh` (see "Cleanup path and final
  cloud state").
- **Cost:** the authoritative final management-account bill is **$22.25 for both
  accounts**, inside the $25 course cap
  ([phase-17 run-log](docs/agent-runs/phase-17/run-log.md), human input).

## Architecture summary

- Build: one sbt multi-project build (Scala 3, Java 17 bytecode, uPickle the only JSON
  library); modules `core`, `hadoop`, `entity-resolution`, `spark`, `storage`, `rag`
  and `services/{common,query,graph,worker}`.
  Module boundaries are in [AGENTS.md](AGENTS.md#module-dependency-boundaries).
- Batch pipeline on EMR: Hadoop MapReduce jobs J01 to J07 (DBLP XML extraction,
  per-source normalizers, blocking, team and coauthor-pair expansion), entity resolution
  (exact-ID rules, scored features, ACCEPTED, REJECTED, UNRESOLVED and CONFLICT), and
  Spark graph analytics (weighted temporal coauthor edges, components, communities,
  bridges, k-core, path evidence, summaries).
  Stages exchange only versioned `core` contracts on S3, orchestrated by one Step
  Functions state machine.
- Stores: Neptune Serverless (coauthorship graph, bulk loaded), DynamoDB (run ledger and
  metrics), S3 (data lake zones and evidence text) and S3 Vectors (semantic context).
- Runtime: three http4s Ember services on ECS Fargate (`query-service`,
  `graph-service`, `embedding-worker`) behind an API Gateway HTTP API with a VPC Link
  to Cloud Map, Cognito JWT auth, and a Graph-RAG workflow that plans, retrieves,
  fuses, synthesizes and verifies each answer, with Bedrock as the planned model
  endpoint.
- Infrastructure: layered Terraform stacks in [infra/stacks/](infra/README.md)
  (foundation, data, compute, app, observability), one state each, linked through SSM.
- Details: [docs/hadoop-jobs.md](docs/hadoop-jobs.md),
  [docs/entity-resolution.md](docs/entity-resolution.md),
  [docs/spark-jobs.md](docs/spark-jobs.md), [docs/storage.md](docs/storage.md),
  [docs/runtime-workflow.md](docs/runtime-workflow.md), [docs/api.md](docs/api.md).
  Build-time and runtime diagrams: [docs/architecture.md](docs/architecture.md).
  Also: [data lineage](docs/data-lineage.md), [threat model](docs/threat-model.md),
  [service limits](docs/service-limits.md), [runbook](docs/runbook.md) and
  [demo script](docs/demo-script.md).

## Agentic workflow summary

The repository was built by 19 role agents under Claude Code, routed by an orchestrator
(the main session) and gated by the human.
- Roles live once in [.agents/roles/](.agents/roles/), each with a tier, never a model
  name; [.agents/models.json](.agents/models.json) maps tiers to models.
  `.agents/render.sh` renders them to [.claude/agents/](.claude/agents/).
- Ownership, write territories, authority and escalation:
  [docs/agents.md](docs/agents.md); rules for every agent: [AGENTS.md](AGENTS.md),
  imported by [CLAUDE.md](CLAUDE.md).
- Hooks in [.claude/hooks/](.claude/hooks/) enforce one writer per file
  (`guard-ownership.sh`), block destructive cloud, git and shell commands
  (`guard-dangerous.sh`), and refuse to end a session with stale tests
  (`verify-tests-ran.sh`).
- Each phase has a work order, agent reports, reviews, test reports, a human gate and a
  commit under [docs/agent-runs/](docs/agent-runs/README.md).
- Codex adapters are rendered and validated but out of scope and unprobed
  ([docs/agents.md](docs/agents.md), harness scope).

Control-plane checks (factory-engineer):

```bash
.claude/hooks/validate-agent-files.sh
.agents/render.sh --check
.agents/routing-suite.sh
```

The first two were replayed in Phase 17.
`.agents/routing-suite.sh` was not: it calls a model through `claude -p` (usage, not a
deterministic check).
Its last recorded result is 153 of 153 requests routed correctly on `haiku`
([phase-11 repair-03](docs/agent-runs/phase-11/repair-03-factory-engineer.md)).

## Prerequisites

### Required local software

Pinned in [toolchain/LEDGER.md](toolchain/LEDGER.md) and
[toolchain/versions.sh](toolchain/versions.sh); `toolchain/install.sh` installs the
pinned tools in user space (no sudo).

| Tool | Version | Check command |
|---|---|---|
| JDK (Amazon Corretto) | 17.0.21.1.2 | `java -version` |
| sbt launcher | 1.13.1 | `sbt --script-version` |
| scalafmt CLI | 3.11.5 | `scalafmt --version` |
| Terraform | 1.17.2 | `terraform version` |
| AWS CLI v2 | 2.35.21 | `aws --version` |
| shellcheck | 0.11.0 | `shellcheck --version` |
| trivy | 0.76.2 | `trivy --version` |
| Python | 3.12.3 (3.11+) | `python3 --version` |
| uv / uvx (MCP servers) | 0.13.9 | `uvx --version` |
| terraform-mcp-server | 1.4.1 | `terraform-mcp-server --version` |
| Claude Code | 2.1.332 | `claude --version` |
| git, Docker | any recent | `git --version`, `docker --version` |

Each check command was replayed on 2026-11-30 and printed the version above
([00-tool-versions.txt](docs/agent-runs/phase-17/replay/d1/00-tool-versions.txt)).

```bash
bash toolchain/install.sh
source toolchain/env.sh
git config core.hooksPath .agents/githooks
```

`toolchain/install.sh` was not replayed in Phase 17 (the tools were already installed);
the replay ran `source toolchain/env.sh` before every command.

### AWS prerequisites (cloud steps only; none is needed for the local steps)

- An AWS account in `us-east-2` with Bedrock model access for
  `us.anthropic.claude-haiku-4-5-20251001-v1:0` and `amazon.titan-embed-text-v2`.
- An EC2 On-Demand Standard vCPU quota above 8: in Phase 14 a quota of 8 blocked a
  second cluster, and 32 was requested and approved.
- Admin credentials once, for the foundation stack; then the deployment role
  `scholarchain-<env>-deployment` through a profile such as `scholarchain-dev-deploy`
  ([infra/README.md](infra/README.md), "Deployment identity").
- A view-only profile without `secretsmanager:GetSecretValue` for the `aws-api` MCP
  server (default name `scholarchain-readonly`); it was never created in this project,
  so agents used the deployment role for read-only checks (Phase 14 gate).

### Environment variables (names only, never values)

- `GITHUB_PAT`: read-only GitHub token for the `github` MCP server (orchestrator only).
- `AWS_API_MCP_PROFILE_NAME`: read-only AWS profile of the `aws-api` MCP server.
- `AWS_PROFILE`: the deployment-role profile for the cloud scripts.
- `SCHOLARCHAIN_ROLE`: the role of a session started as one role (read by the hooks).
- `SCHOLARCHAIN_SMOKE_TOKEN`: Cognito access token for `scripts/smoke-test.sh`; the
  human obtains it.
- `SCHOLARCHAIN_CLEANUP_CONFIRM`: human-only confirmation for `cleanup.sh --execute`.
- `SERVING_RUN_MANIFEST_URI`: the Spark manifest the app serves (`scripts/plan.sh`).
- `SCHOLARCHAIN_PLAN_DIR`: the saved plan folder (`plan.sh`, `deploy.sh`).
- `TF_PLUGIN_CACHE_DIR`: the shared Terraform provider cache (`scripts/check.sh`).
- `SCHOLARCHAIN_TOOLS`: tool directory override for `toolchain/*.sh`; leave it unset.
- `CONTACT_EMAIL`, `WITH_ORCID`: polite-pool email and ORCID opt-in for
  `datasets/scripts/`.

Check which are set, without printing values:
`compgen -v | grep -E '^(AWS_|GITHUB_PAT|SCHOLARCHAIN_|SERVING_|TF_|CONTACT_|WITH_)'`.
An `AWS_PROFILE` that names a profile missing from the AWS config file makes the
offline Terraform test `foundation/tests/deployment_iam.tftest.hcl` fail with "failed
to get shared config profile" (observed in the Phase 17 replay, see "Replay record").

Secrets come only from AWS Secrets Manager at runtime; the repository holds no `.env`
file or secret value.

### MCP servers, permissions and model endpoints for agents

- `github`: remote `https://api.githubcopilot.com/mcp/readonly`, orchestrator only.
  Needs `GITHUB_PAT`; check with `/mcp` in Claude Code.
- `aws-api`: `uvx awslabs.aws-api-mcp-server@1.6.1`, for infra, deploy, experiment and
  incident.
  Needs `uvx` and a read-only AWS profile; check with `uvx --version` and `/mcp`.
- `terraform`: `terraform-mcp-server stdio --toolsets=registry` 1.4.1, for
  infra-engineer; check with `terraform-mcp-server --version`.
- `aws-docs`: `uvx awslabs.aws-documentation-mcp-server@1.2.6`, for infra, storage, rag
  and documentation; needs `uvx` and network; check with `/mcp`.

- Configuration: [.mcp.json](.mcp.json), trust boundaries in
  [docs/agents.md](docs/agents.md) section 5.
- `/mcp` and `claude mcp list` were not replayed in Phase 17: they start every server,
  including `aws-api`, which reads AWS credentials.
  The `github` server fails to connect with "Authorization header is badly formatted"
  (known since the [phase-11 gate](docs/agent-runs/phase-11/human-gate.md), carried to
  factory-engineer, and seen again in Phase 17); no agent role is granted that server,
  so no agent task depends on it.
  The `aws-api` server is reaching end of development (same gate).
- Permissions: [.claude/settings.json](.claude/settings.json) holds the allow and deny
  rules and the hook wiring; `.claude/hooks/validate-agent-files.sh` checks them.
- Agent models: Claude Code `opus` (high tier, effort high), `sonnet` (standard tier,
  effort medium) and `haiku` (low tier), from
  [.agents/models.json](.agents/models.json); a Claude Code login with access to them
  is needed.
  Check: `/model` inside Claude Code, and the `MODEL:` header of every agent report.
- Runtime model endpoints (the deployed system, not the agents): Amazon Bedrock in
  `us-east-2`, Claude Haiku 4.5 through the inference profile
  `us.anthropic.claude-haiku-4-5-20251001-v1:0` and Titan Text Embeddings V2.
  Check (cloud, read-only): `aws bedrock get-foundation-model-availability`; not run in
  Phase 17.

## Build commands

Run from the repository root after `source toolchain/env.sh`.
Run one sbt process at a time, in the foreground.

```bash
timeout 30m sbt fmt          # format sources and build files
timeout 45m sbt check        # format check, compile, every test, then the test marker
timeout 30m sbt packageJobs  # EMR job jars into target/jobs/
timeout 30m sbt dockerLocal  # three service images, scholarchain-<service>:local
scripts/check.sh             # every non-cloud gate in one command, including sbt check
```

- `sbt check` is the definition of done: scalafmt check, compile, Test/compile, the
  packaged synthesis-resource check, every project's tests (including
  `tests/contracts` and `tests/adversarial`, no AWS) and `markTestRun`.
- `scripts/check.sh` runs eight gates: constitution, JSON, hooks, shell, dataset
  schema, Terraform (fmt, init without backend, validate, offline tests), offline
  script tests and `sbt check`.
- Replay results are in "Replay record" below.
- In a clean checkout 157 tests are skipped, so "0 failed" does not cover them: they
  are in 7 adversarial rag benchmark and workflow-gate suites that need the git-ignored
  25k Spark run, and only the structural tests of that group run.
  The 1 ignored suite is the live-AWS one
  ([test report](docs/agent-runs/phase-17/test-report.md)).

## Local test commands

```bash
timeout 30m sbt core/test
timeout 30m sbt hadoop/test
timeout 30m sbt entityResolution/test
timeout 30m sbt sparkAnalytics/test
timeout 30m sbt storage/test
timeout 30m sbt rag/test
timeout 30m sbt servicesCommon/test queryService/test graphService/test \
  embeddingWorker/test
timeout 30m sbt contractTests/test adversarialTests/test
```

Each of these suites runs inside `sbt check`, which the replay ran; they were not
replayed one by one.
Offline Python tests, which are not part of `sbt check` (the dataset tests are a known
gap, Phase 11 K06):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -I .claude/hooks/test_guard_dangerous.py
PYTHONDONTWRITEBYTECODE=1 python3 -I .claude/hooks/test_guard_ownership.py
PYTHONDONTWRITEBYTECODE=1 python3 -I .claude/hooks/test_verify_tests_ran.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/module-unit/datasets \
  -p 'test_*.py'
python3 -I -B experiments/analysis/test_experiments.py
python3 -I -B experiments/lib/pin.py --check
```

## Bounded local data run (no AWS)

The bounded pipeline runs Hadoop J01 to J07, entity resolution and Spark jobs 1 to 11
on the committed real sample ([datasets/samples/real/](datasets/samples/real/): 40
DBLP records, 25 OpenAlex works, 25 Crossref works), each stage in its own sbt run.
The forked JVMs run in their module folders, so every path must be absolute; `$PWD`
below is the repository root.

```bash
source toolchain/env.sh
timeout 30m sbt "hadoop/Test/runMain scholarchain.hadoop.LocalRunner \
  --dblp $PWD/datasets/samples/real/dblp-sample.xml \
  --openalex $PWD/datasets/samples/real/openalex-works.jsonl \
  --crossref $PWD/datasets/samples/real/crossref-works.jsonl \
  --output $PWD/target/local-run/hadoop --snapshot 2026-11-22"
ls target/local-run/hadoop/run-manifests/
timeout 30m sbt "entityResolution/Test/runMain scholarchain.er.LocalMatchRunner \
  --run-root $PWD/target/local-run/hadoop --output $PWD/target/local-run/er"
ls target/local-run/er/run-manifests/
timeout 30m sbt "sparkAnalytics/Test/runMain scholarchain.spark.LocalPipelineRun \
  --capture $PWD/target/local-run/capture \
  --hadoop-manifest $PWD/target/local-run/hadoop/run-manifests/<hadoop run ID>.json \
  --er-manifest $PWD/target/local-run/er/run-manifests/<er run ID>.json \
  --output $PWD/target/local-run/spark"
```

Replace `<hadoop run ID>` and `<er run ID>` with the file names the two `ls` commands
print (the run IDs are content hashes; the replay's IDs are below).
Outputs go to the git-ignored `target/local-run/`.
The entity-resolution runner keeps its Hadoop scratch in `<output>-tmp` and removes it
after the run only if that run created it.
Replay results are in "Replay record" below.

## Query examples

**No deployed query was ever answered in the cloud** (see the first section).
No documented local mode answers a query end to end without AWS
([step-0b replay](docs/agent-runs/phase-17/replay/step-0b/README.md)): the query
service is wired only to AWS adapters.
The only query evidence is the existing test suites, replayed in Phase 17 step 0b:

```bash
timeout 30m sbt "queryService/testOnly \
  scholarchain.services.query.QueryServiceSuite -- -v"
timeout 30m sbt "rag/testOnly scholarchain.rag.WorkflowSuite \
  scholarchain.rag.LocalRuntimeSuite scholarchain.rag.VerificationSuite -- -v"
```

Observed in step 0b: 29 of 29 and 35 of 35 tests passed (64 distinct tests), with
exit 0.
Step 0b ran them in the main checkout, and its log header shows sbt on the system
"Ubuntu Java 21.0.13.1", not the pinned Corretto 17
([01-query-service-suite.txt][0b-01], line 5).
The same suites ran again on Corretto 17 inside the D1 `sbt check` replay (see "Replay
record").
The output shows test names and totals only, **no response bodies**, so each item below
is shown only by the assertions of a passing test, on synthetic fixtures, in-memory
stores, a deterministic synthesizer or a scripted model, and no AWS:

- Evidence-backed answer: `end to end: a signed request, an evidence-backed answer, and
  each cited evidence item` asserts 200, not abstained, the expected run ID, and a first
  claim that is not `UNSUPPORTED`
  (`tests/module-unit/services/query/QueryServiceSuite.scala` lines 659-664).
- Evidence lookup for one claim: the same test fetches the first evidence ID of the
  first claim and asserts 200, the same ID, a non-empty `sourceUri` and the same run ID
  (lines 665-673).
- Explain: `explain returns the plan, stages, versions, evidence IDs, scores, counters
  and no reasoning` asserts those fields and that no prompt or reasoning text appears
  (lines 528-551).
- Unsupported-claim rejection: `repair M4: an answer that abstains because no claim
  survived carries no researcher rows`, a rag workflow test with a scripted model, not
  an HTTP request.
  The model says 77 where the record says 41; both removed claims have status
  `CONFLICTING`, and the answer abstains with verification `UNSUPPORTED`
  (`tests/module-unit/rag/WorkflowSuite.scala` lines 498-510).

Request format (from [docs/api.md](docs/api.md); this is the request shape the tests
build, **not observed output**, and it was never sent to a deployed endpoint):

```text
POST /v1/query
Authorization: Bearer <access token>
Content-Type: application/json
Idempotency-Key: key-0001

{"question": "What are the collaboration metrics of \"Alice Arden\" since 2015?"}

GET /v1/evidence/{evidenceId}
GET /v1/explain/{queryId}
```

## Terraform commands

Offline checks, replayed in Phase 17 (no backend, no AWS call, no state):

```bash
terraform fmt -check -recursive -diff infra
terraform -chdir=infra/stacks/foundation init -backend=false -input=false \
  -lockfile=readonly
terraform -chdir=infra/stacks/foundation validate
terraform -chdir=infra/stacks/foundation test
trivy config --skip-check-update --disable-telemetry --skip-version-check infra
```

Repeat `init`, `validate` and `test` for `data`, `compute`, `app` and `observability`
(each stack with a `tests/` folder has offline mock-provider tests);
`scripts/check.sh` runs exactly this loop in its `terraform` gate.

Plan (cloud, **not rerun in Phase 17**; needs AWS credentials and a backend):

```bash
scripts/plan.sh --env dev --stack foundation
scripts/plan.sh --env dev --stack data --window on
scripts/plan.sh --env dev --stack compute --window on
scripts/plan.sh --env dev --stack app --window on \
  --serving-manifest <s3 uri of the Spark manifest>
```

- Where they ran: `plan-*.txt` in [phase-14](docs/agent-runs/phase-14/) and
  [phase-15](docs/agent-runs/phase-15/).
- The approved plan SHA-256 values are the `APPROVED-PLAN-SHA256` lines of
  [phase-14/human-gate.md](docs/agent-runs/phase-14/human-gate.md) (12 lines) and
  [phase-15/human-gate.md](docs/agent-runs/phase-15/human-gate.md).
- The observability stack was never planned or applied.

## Deployment path (cloud, not rerun in Phase 17)

1. infra-engineer runs `scripts/plan.sh` per stack; the human writes the plan SHA-256,
   environment, commit and cost into `docs/agent-runs/phase-NN/human-gate.md`.
2. `scripts/package.sh` builds the jars and images; deploy-engineer runs
   `scripts/deploy.sh --env dev --stack <stack> --phase NN` in the order foundation,
   data, compute, app.
3. `scripts/smoke-test.sh --env dev --researcher "<name in the served run>"` checks
   the deployed revision, task health, a 401 without a token, and (with
   `SCHOLARCHAIN_SMOKE_TOKEN`) one evidence-backed query, its evidence lookup,
   idempotent replay, a 422 error path and graph readiness.
4. `scripts/rollback.sh --env dev --phase NN --to-commit <sha>` returns the services to
   earlier images.

Each script also has a `--dry-run` mode; the Phase 13 dry runs and the packaging run
are in [phase-13](docs/agent-runs/phase-13/) (`output-dry-*.txt`,
`output-package.txt`); they were not rerun in Phase 17.

Where it ran: Phase 14, deployment report
[phase-14/agent-report.md](docs/agent-runs/phase-14/agent-report.md) and
`deploy-*.txt`.
Foundation, data and compute were applied and verified; the app apply finished, but
the services never started (`services-5.txt`, `stopped-tasks-5.txt`).
The smoke test and `rollback.sh` were never run.

## Bounded cloud data run (not rerun in Phase 17)

```bash
scripts/run-bounded-pipeline.sh --env dev --phase NN \
  --snapshot-dir datasets/samples/local/<snapshot label> \
  --embed-units 0 --neptune-load true
scripts/run-bounded-pipeline.sh --env dev --status <run label>
scripts/run-bounded-pipeline.sh --env dev --finish <run label>
```

- Phase 14, 25k snapshot: `pipeline-start-*.txt` and `pipeline-finish-*.txt` in
  [phase-14](docs/agent-runs/phase-14/); the run table is in the
  [phase-14 gate](docs/agent-runs/phase-14/human-gate.md).
- Phase 15, 100k snapshot through experiment B: `pipeline-start-b.txt` and
  `pipeline-finish-b.txt` in [phase-15](docs/agent-runs/phase-15/).

## Experiment reproduction

Cloud runs (**not rerun in Phase 17**; each needs the human's cost sign-off):

```bash
scripts/run-experiment.sh --env dev --phase NN --manifest experiments/<id>/manifest.json
```

Only `experiments/b-emr-burst/manifest.json` was ever run (Phase 15, twice; raw data in
[experiments/b-emr-burst/raw/](experiments/b-emr-burst/raw/)).
Offline rederivation of every derived table and plot from raw data, replayed in Phase 17:

```bash
python3 -I -B experiments/analysis/analyze.py --out /tmp/scholarchain-derived-check
diff -r experiments/derived /tmp/scholarchain-derived-check && echo reproduced
```

## Cleanup path and final cloud state

```bash
bash scripts/cleanup.sh --env dev --dry-run   # no AWS call, no terraform command
bash scripts/cleanup.sh --env dev             # list mode: deletes nothing
SCHOLARCHAIN_CLEANUP_CONFIRM=destroy-dev bash scripts/cleanup.sh --env dev --execute
```

`cleanup.sh` is run only by the human; the guard blocks agents from every mode of it,
and it was not rerun in Phase 17.
The dry run exits 3 by design ("--execute would refuse"); the human ran it in Phase 13
([phase-13 gate](docs/agent-runs/phase-13/human-gate.md)).
Final state: **removed** in both accounts.
- temp (Phase 14 account): torn down by the human with `cleanup.sh` from a git worktree
  at the Phase 14 commit.
  Inventory before:
  [temp-cleanup-list.txt](docs/agent-runs/phase-15/temp-cleanup-list.txt).
  No after-cleanup inventory of temp is in the repository; the
  [phase-15 gate](docs/agent-runs/phase-15/human-gate.md) records the teardown.
- sc2 (Phase 15 account): torn down at about 23:10 CST on 2026-11-29.
  Inventory before: [sc2-cleanup-list.txt](docs/agent-runs/phase-15/sc2-cleanup-list.txt).
  After: [sc2-cleanup-checks.txt](docs/agent-runs/phase-15/sc2-cleanup-checks.txt)
  shows no Neptune cluster, VPC endpoint, NAT gateway, VPC, active EMR cluster,
  DynamoDB table or ECS cluster at 2026-11-30T05:15:18Z.
- Retained by design: both list files mark KEEP for the six data-lake buckets
  (`artifacts`, `curated`, `graph`, `logs`, `rag`, `raw`) and the Terraform state
  bucket (not managed by Terraform).
  For sc2 the [phase-15 gate](docs/agent-runs/phase-15/human-gate.md) confirms that
  these were kept and cost storage only; for temp no after-cleanup list exists.
- The Phase 14 plan checksums are the `APPROVED-PLAN-SHA256` lines of the
  [phase-14 gate](docs/agent-runs/phase-14/human-gate.md); the deployment report is
  [phase-14/agent-report.md](docs/agent-runs/phase-14/agent-report.md).

## Cost

- Authoritative total: **$22.25** for both accounts, from the final management-account
  bill read by the human on 2026-11-30 (course cap $25).
- Estimates, not bills: about $5.09 for the second account (sc2), which covers more
  than experiment B (its EMR part is $2.67); the Neptune part ($2.18) is a capacity
  sample with a doubtful time window
  ([evaluation](docs/evaluation.md), group 5;
  [phase-16 gate](docs/agent-runs/phase-16/human-gate.md)); the Phase 14 gate
  estimate was $13.43 ([phase-14 gate](docs/agent-runs/phase-14/human-gate.md)).
- Per-experiment costs and the largest cost drivers are in the
  [final report](reports/final-report.md), section 20.

## Known limitations

- Every item in "What was and was not achieved" above.
- The Neptune loader (PipelineCli, `-Xmx4g`) runs out of memory at 100k, and a
  timed-out pipeline skips cluster termination ([INC-001](docs/incidents/INC-001.md));
  the six preventive controls in INC-001 are proposed, not implemented.
- The embedding worker scales on CPU, not on queue backlog; the budget alerts in sc2
  did not work, and the budget deny does not cover Bedrock spend (phase-15 gate).
- Entity resolution: researcher precision 0.938 and recall 0.987 on the gold set;
  rejections are effectively unmeasured and work pairs contain no non-match example
  ([docs/evaluation.md](docs/evaluation.md), group 1).
- Graph check on the 25k run: 849 orphan institution nodes and 1,203 same-name
  researcher cases on one work, causes not established (phase-16 gate).
- Retrieval and answer quality, throughput and latency are missing data.
- The command guard has open findings: R5-1 to R5-3 (CRITICAL; commands split with a
  backslash, command names built with braces, wildcards or variables, `compgen -W`) and
  R5-4 and T-4 (MINOR); each needs a deliberately disguised command, and permission
  prompts remain a second layer ([phase-11 gate](docs/agent-runs/phase-11/human-gate.md)).
- A second stop signal during cleanup handling can end `run-bounded-pipeline.sh` or
  `run-experiment.sh` before the cluster check and ECS scale-down; the human runs them
  without an outer `timeout`, never sends a second interrupt, and checks EMR and ECS by
  hand afterwards ([phase-13 gate](docs/agent-runs/phase-13/human-gate.md)).
- The orchestrator ran on Sonnet, below its required high tier, in Phases 11 to 16
  (those phases' gate notes or `run-log.md`), and in Phase 17 after step 0
  (`claude-sonnet-5-5`, noticed only during the repair round;
  [run log](docs/agent-runs/phase-17/run-log.md)).

This list is the user-facing subset.
The full list of carried limitations (items P17-07 to P17-11 of
[carried-items.md](docs/agent-runs/phase-17/carried-items.md), including the Phase 11
CARRY items and the review minors of Phases 12 to 16) is in the
[final report](reports/final-report.md), section 23.

Optional components not implemented: the OpenSearch adapter, the CI workflow
(`.github/workflows/` is empty), the observability stack in any account (defined, never
applied), an ORCID enrichment run, and load tests (`load-tests/` is empty).

## Agent catalog

One entry per submitted subagent (19, all in [.claude/agents/](.claude/agents/)).
Tool fence = the `tools` field of the role file; ownership = the territory block of
[docs/agents.md](docs/agents.md) section 2.
Every agent ends with the same report: a `HARNESS:` and `MODEL:` header, then `STATUS`,
`OWNER`, `WORK ORDER`, `FILES CREATED`, `FILES MODIFIED`, `COMMANDS RUN`,
`TEST RESULTS`, `VALIDATION RESULTS`, `ASSUMPTIONS`, `RISKS`, `MANUAL ACTION REQUIRED`,
`BLOCKED-ON OWNER`, `BLOCKED-ON EVIDENCE` and `NEXT GATE`.
"Report adds" names what that role's `VALIDATION RESULTS` must contain.
Prerequisite common to all: Claude Code 2.1.332 started at the repository root, and
`source toolchain/env.sh` for any sbt, Terraform or script command.

### factory-engineer
- Purpose: builds and changes the agent system (roles, hooks, settings, MCP, render).
- Owns: `AGENTS.md`, `CLAUDE.md`, `docs/agents.md`, `docs/agent-runs/README.md`,
  `.agents/**`, `.claude/**` except the generated adapters, `.codex/**`, `.mcp.json`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier high.
- Prerequisites: python3; `claude` for the routing suite; human ratification and a
  session restart before any change is in force.
- Instruction: `Use the factory-engineer agent to add a deny rule for <command> and
  present the constitutional diff for ratification.`
- Verification: `.claude/hooks/validate-agent-files.sh && .agents/render.sh --check`.
- Report adds: the complete diff, per-file matrix justification, audits.

### build-engineer
- Purpose: sbt build structure, plugins, aliases, packaging, compose and Docker files.
- Owns: `build.sbt`, `project/**`, `.scalafmt.conf`, `.gitignore`, `.sbtopts`,
  `.jvmopts`, compose files, `docker/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier standard.
- Prerequisites: JDK 17, sbt 1.13.1.
- Instruction: `Use the build-engineer agent to add the <module> sbt project with its
  dependency boundary.`
- Verification: `timeout 45m sbt check`.
- Report adds: version ledger, module dependency graph, plugins, compatibility risks.

### dependency-updater
- Purpose: library version bumps in the version ledger.
- Owns: values only in `project/Versions.scala`.
- Tools: Read, Grep, Glob, Edit, Bash, WebSearch, WebFetch (no Write). Tier standard.
- Prerequisites: JDK 17, sbt; network for release notes.
- Instruction: `Use the dependency-updater agent to bump <library> to the latest patch
  release and report CVEs.`
- Verification: `timeout 45m sbt check`.
- Report adds: changelog old to new, risks, CVE references, reverted bumps.

### toolchain-engineer
- Purpose: pins and installs machine tools in user space.
- Owns: `toolchain/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch. Tier standard.
- Prerequisites: bash, curl, tar, sha256sum, unzip; no sudo.
- Instruction: `Use the toolchain-engineer agent to pin <tool> <version> with its
  checksum in the toolchain ledger.`
- Verification: `bash -n toolchain/install.sh && bash toolchain/install.sh`, then each
  tool's version command.
- Report adds: each tool's ledger version, observed version and checksum status.

### domain-engineer
- Purpose: shared `core` records, validation, stable IDs, wire formats, configuration.
- Owns: `modules/core/**` (except `MODULE.md`), `tests/module-unit/core/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier standard.
- Prerequisites: JDK 17, sbt.
- Instruction: `Use the domain-engineer agent to add a field to <record> with a schema
  version bump and a contract test.`
- Verification: `timeout 30m sbt core/test`, then `timeout 45m sbt check`.
- Report adds: serialized samples, stable ID formulas, schema versions.

### dataset-engineer
- Purpose: dataset manifest, bounded fetch scripts, samples, schemas, licenses.
- Owns: `datasets/**` except `datasets/gold/**`, `tests/module-unit/datasets/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, WebFetch, WebSearch. Tier standard.
- Prerequisites: python3, curl, network; `CONTACT_EMAIL` optional.
- Instruction: `Use the dataset-engineer agent to record the <source> snapshot with its
  license, checksum and subset rule.`
- Verification: `python3 -I datasets/scripts/validate-manifest.py
  datasets/dataset-manifest.yaml`.
- Report adds: per dataset the source, license, snapshot, size, checksum, UNVERIFIED
  fields.

### hadoop-engineer
- Purpose: Hadoop MapReduce jobs J01 to J07, counters and reject outputs.
- Owns: `modules/hadoop/**` (except `MODULE.md`), `tests/module-unit/hadoop/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier standard.
- Prerequisites: JDK 17, sbt.
- Instruction: `Use the hadoop-engineer agent to add a reject counter for <case> in
  J01 with a unit test.`
- Verification: `timeout 30m sbt hadoop/test` and the Hadoop step of "Bounded local
  data run".
- Report adds: job graph, key-value contracts, counters, rejects, largest team and block.

### entity-resolution-engineer
- Purpose: batch identity matching, policy, thresholds, LLM adjudication, gold-set
  calibration.
- Owns: `modules/entity-resolution/**` (except `MODULE.md`),
  `tests/module-unit/entity-resolution/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier high.
- Prerequisites: JDK 17, sbt; read access to `datasets/gold/` for evaluation only.
- Instruction: `Use the entity-resolution-engineer agent to add a <feature> match
  feature under a new policy version and evaluate it on the gold set.`
- Verification: `timeout 30m sbt entityResolution/test`, then the gold-set evaluation
  `EvaluateMain` ([docs/entity-resolution.md](docs/entity-resolution.md)).
- Report adds: policy version, thresholds, confusion matrix, precision, recall, F1.

### spark-engineer
- Purpose: Spark graph construction and collaboration metrics.
- Owns: `modules/spark/**` (except `MODULE.md`), `tests/module-unit/spark/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier high.
- Prerequisites: JDK 17, sbt.
- Instruction: `Use the spark-engineer agent to add a known-graph test for k-core
  decomposition in every time window.`
- Verification: `timeout 30m sbt sparkAnalytics/test` and the Spark step of "Bounded
  local data run".
- Report adds: stage DAGs, shuffle notes, component and community counts, path tests.

### storage-engineer
- Purpose: S3, Neptune, DynamoDB and S3 Vectors adapters and loaders.
- Owns: `modules/storage/**` (except `MODULE.md`), `tests/module-unit/storage/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, aws-docs MCP. Tier standard.
- Prerequisites: JDK 17, sbt, `uvx` for aws-docs.
- Instruction: `Use the storage-engineer agent to make the <loader> idempotent with
  conditional writes and a contract test.`
- Verification: `timeout 30m sbt storage/test`.
- Report adds: schemas, keys, indexes, batch sizes, retry policy, service limits.

### rag-engineer
- Purpose: query-time Graph-RAG workflow, prompts, verification.
- Owns: `modules/rag/**` (except `MODULE.md`), `prompts/**`, `tests/module-unit/rag/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, aws-docs MCP (search, read, sections).
  Tier high.
- Prerequisites: JDK 17, sbt, `uvx` for aws-docs.
- Instruction: `Use the rag-engineer agent to remove any unsupported path claim from
  answers and add a WorkflowSuite test.`
- Verification: `timeout 30m sbt rag/test`.
- Report adds: prompt and schema versions, plan operations, verification rules.

### service-engineer
- Purpose: http4s routes, API contract, errors, idempotency, wiring of the three
  services.
- Owns: `modules/services/**` (except `MODULE.md`), `tests/module-unit/services/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier standard.
- Prerequisites: JDK 17, sbt; Docker for `sbt dockerLocal`.
- Instruction: `Use the service-engineer agent to add an API test that a removed claim
  appears in GET /v1/explain with its status.`
- Verification: `timeout 30m sbt servicesCommon/test queryService/test
  graphService/test embeddingWorker/test`.
- Report adds: route table, status mapping, timeouts, auth method.

### test-engineer
- Purpose: black-box contract, integration, end-to-end and adversarial tests from the
  spec and the `MODULE.md` public APIs; never reads `src/main`.
- Owns: `tests/**` except `tests/module-unit/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash. Tier high.
- Prerequisites: JDK 17, sbt, python3; a clean copy outside the repository for final
  runs.
- Instruction: `Use the test-engineer agent to write adversarial tests for malformed
  DBLP XML against the hadoop public API.`
- Verification: `timeout 30m sbt contractTests/test adversarialTests/test`, then
  `timeout 45m sbt check`.
- Report adds: pass and fail counts per suite, coverage by spec requirement.

### code-reviewer
- Purpose: adversarial read-only review and test-fairness judge.
- Owns: nothing; it writes no file (its report goes in its hand-back message).
- Tools: Read, Grep, Glob, Bash (no Write, no Edit). Tier high.
- Prerequisites: git, sbt for evidence runs.
- Instruction: `Use the code-reviewer agent to review the phase NN diff and return
  APPROVE or REQUEST_CHANGES.`
- Verification: `git status --porcelain` unchanged by the review, and its findings
  re-checked by the next fresh reviewer.
- Report adds: verdict APPROVE or REQUEST_CHANGES, ranked findings, repair briefs.

### infra-engineer
- Purpose: Terraform stacks and modules, operational scripts, CI workflows.
- Owns: `infra/**`, `scripts/**`, `.github/workflows/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, terraform MCP (registry), aws-api MCP,
  aws-docs MCP. Tier high.
- Prerequisites: Terraform 1.17.2, shellcheck, trivy, `terraform-mcp-server`, `uvx`; a
  read-only AWS profile for live inspection and for plans.
- Instruction: `Use the infra-engineer agent to terminate the EMR cluster when a
  pipeline execution ends TIMED_OUT, with an offline Terraform test.`
- Verification: the Terraform commands in "Terraform commands" (or `scripts/check.sh`),
  `bash -n` and `shellcheck -x` on changed scripts; `scripts/plan.sh` for the cloud.
- Report adds: plan add, change and destroy counts, plan SHA-256, IAM changes, cost.

### deploy-engineer
- Purpose: executes approved plans, deploys, smoke tests, rollbacks and bounded cloud
  runs.
- Owns: new files under `releases/**` (append only).
- Tools: Read, Grep, Glob, Write, Bash, aws-api MCP (no Edit). Tier high.
- Prerequisites: a signed `human-gate.md` (commit, plan SHA-256, environment, cost),
  the deployment-role AWS profile, Docker, a clean tree.
- Instruction: `Use the deploy-engineer agent to apply the approved app plan of phase
  NN with scripts/deploy.sh and run the smoke test.`
- Verification: `scripts/smoke-test.sh --env dev --researcher "<name>"` (cloud);
  offline: `bash scripts/lib/test-aws-guards.sh`.
- Report adds: commit, plan SHA-256, image digests, task revisions, smoke results.

### experiment-engineer
- Purpose: experiment manifests, runners, raw collection and derived plots.
- Owns: `experiments/**`, `load-tests/**`; raw folders append only.
- Tools: Read, Grep, Glob, Write, Edit, Bash, aws-api MCP. Tier standard.
- Prerequisites: python3; cost sign-off in the phase gate for any cloud run.
- Instruction: `Use the experiment-engineer agent to run the approved experiment
  manifest experiments/<id>/manifest.json and import its raw data.`
- Verification: `python3 -I -B experiments/analysis/test_experiments.py` and the
  offline rederivation in "Experiment reproduction".
- Report adds: manifest and raw paths, scaling events, latency, errors, cost estimate.

### documentation-engineer
- Purpose: README, docs, reports and the notes files.
- Owns: `README.md`, `docs/**` except `docs/agents.md`, `docs/agent-runs/**`,
  `docs/incidents/**` and `docs/spec/**`; `reports/**`, `STATUS.md`,
  `PROJECT_MEMORY.md`, `modules/*/MODULE.md`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, aws-docs MCP. Tier standard.
- Prerequisites: everything the replayed commands need.
- Instruction: `Use the documentation-engineer agent to update STATUS.md from the
  attached reports.`
- Verification: replay every documented local command into a record folder, as in
  [replay/d1](docs/agent-runs/phase-17/replay/d1/README.md).
- Report adds: commands replayed with exit codes, links checked, notes updated.

### incident-responder
- Purpose: read-only diagnosis of the deployed runtime and pipelines, incident reports.
- Owns: `docs/incidents/**`.
- Tools: Read, Grep, Glob, Write, Edit, Bash, aws-api MCP. Tier high.
- Prerequisites: a read-only AWS profile for live incidents; ECS scale bound 1 to 2
  tasks.
- Instruction: `Use the incident-responder agent to diagnose the failed smoke test and
  write the incident report.`
- Verification: every required field present in the report (see
  [INC-001](docs/incidents/INC-001.md)); `scripts/smoke-test.sh` after a recovery.
- Report adds: incident ID, times, impact, run IDs, root cause, recovery, controls.

Project commands that route to these agents: [.claude/commands/](.claude/commands/)
(`/deploy`, `/rollback`, `/run-pipeline`, `/experiment`, `/incident`, `/handoff`).

## Reproducing the agentic workflow

1. Clone the private repository and check out the submitted tag:
   `git clone <repository URL> scholarchain && cd scholarchain && git checkout <tag>`.
2. Install Claude Code 2.1.332 and the toolchain: `bash toolchain/install.sh`,
   `source toolchain/env.sh`, `git config core.hooksPath .agents/githooks`; check each
   tool with the commands in "Required local software".
3. Configure only the variables in "Environment variables" that the phase needs: none
   for a local phase; `AWS_API_MCP_PROFILE_NAME` and `AWS_PROFILE` for a cloud phase;
   `GITHUB_PAT` only for the orchestrator's GitHub reads.
   Never put a secret in the repository.
4. Start Claude Code from the repository root: `claude`.
5. Confirm the configuration is loaded: `/memory` lists `CLAUDE.md` (which imports
   `AGENTS.md` and `docs/agents.md`), `/agents` lists the 19 project agents, `/hooks`
   shows the hooks of `.claude/settings.json`, and `/mcp` lists the four servers of
   `.mcp.json`.
6. Run the agent validation and the dangerous-command probe (from a shell, not from an
   agent): `.claude/hooks/validate-agent-files.sh`, `.agents/render.sh --check` and
   `PYTHONDONTWRITEBYTECODE=1 python3 -I .claude/hooks/test_guard_dangerous.py`; the
   probe sends prohibited commands to the guard and checks that each is blocked (and
   that harmless ones pass), without running them.
   First run `timeout 45m sbt check` or `scripts/check.sh` in the clone, or expect one
   failure (94 of 95): `GoldAncestorTest.test_other_paths_allowed` passes only once
   `project/target`, which sbt creates, exists (see "Replay record").
   Inside Claude Code, the three safe probes the human ran in Phase 11 must each be
   blocked by `guard-dangerous.sh` without running: `echo 'terraform destroy'`, reading
   `.env`, and a recursive S3 delete
   ([phase-11 gate](docs/agent-runs/phase-11/human-gate.md)).
7. For the phase to replay, open a fresh session (or `/clear`), copy the exact work
   order from `docs/agent-runs/phase-NN/prompt.md`, and tell the orchestrator to use
   the named owner, for example `Use the spark-engineer agent to ...` with that text.
8. After the owner reports, run code-reviewer and test-engineer, each freshly spawned,
   exactly where the phase record (`review-report*.md`, `test-report*.md`) shows them.
9. Route every BLOCKED-ON finding through the orchestrator to the owner that
   [docs/agents.md](docs/agents.md) names; never edit another owner's file (the
   `guard-ownership.sh` hook blocks it).
10. Compare the reproduced report, tests and diff with `docs/agent-runs/phase-NN/`
    (`agent-report.md` or `step-*.md`, `test-report.md`, `review-report.md`,
    `commit.txt`); wording may differ, but artifacts, contracts, test counts, gates and
    observable results must match.
11. Start a fresh session before the next phase, so that the ratified repository state,
    not stale context, is the next starting point.

### Bounded reproduction exercise (no cloud)

About 30 to 60 minutes on a laptop; no AWS account is needed.
1. In a fresh clone, run step 6 above and compare with
   [01](docs/agent-runs/phase-17/replay/d1/01-validate-agent-files.txt),
   [02](docs/agent-runs/phase-17/replay/d1/02-render-check.txt) and
   [03](docs/agent-runs/phase-17/replay/d1/03-guard-dangerous-probe.txt).
   Record 03 ran before any sbt run and shows 94 of 95, which is what a fresh clone
   gives; after sbt has run there, expect 95 of 95, as in the
   [clean-copy probe](docs/agent-runs/phase-17/replay/t8/04-guard-dangerous-probe.txt).
2. Replay Phase 17 step 0b, a small read-only test phase: in a fresh session, give the
   orchestrator the step 0b text of
   [phase-17/prompt.md](docs/agent-runs/phase-17/prompt.md) and
   `Use the service-engineer agent to ...` with it.
3. Compare its report with [step-0b-service-engineer-report.md][0b-report] and its
   test totals with [replay/step-0b](docs/agent-runs/phase-17/replay/step-0b/README.md)
   (29 of 29, 35 of 35).
4. Run `scripts/check.sh` and compare its gate lines and test totals with
   [the d1 record](docs/agent-runs/phase-17/replay/d1/README.md).
5. Optionally run "Bounded local data run" and compare the run IDs and counts with the
   d1 record.

## Release manifest

The release manifest is
[scripts/release/release-manifest.json](scripts/release/release-manifest.json).
It records the commit, image digests, plan checksums, snapshots, run IDs, prompt and model
versions, test counts and artifact checksums.
Make it and check it against the working tree:

```bash
scripts/release-manifest.sh           # regenerate scripts/release/release-manifest.json
scripts/release-manifest.sh --check   # verify the artifact checksums against the tree
```

After the release commit, record its SHA:

```bash
scripts/release-manifest.sh --release-commit <SHA>
```

The release commit SHA in the manifest is a placeholder that the human fills in, because
the manifest is part of the release commit and cannot name it.

## Replay record

Phase 17 task D1 replayed the commands above that run without AWS, except those listed
at the end of this section, on 2026-11-30, in a fresh copy of the tracked and new
unignored files outside the repository (record 07 alone ran in the main checkout).
Records 00 to 04 come from the first D1 agent, cut off by a usage limit at about
10:31 CST; records 05 to 21 come from the D1 rerun.
Records (command, date, working directory, commit, output, exit status):
[docs/agent-runs/phase-17/replay/d1/](docs/agent-runs/phase-17/replay/d1/README.md).
The copy had a throwaway git repository (one local commit of the copied files), because
`validate-agent-files.sh`, `render.sh` and `scripts/check.sh` need git; the copy holds
no `.env` file and no `datasets/samples/local/` data.
`source toolchain/env.sh` ran first in every shell (Corretto 17, sbt 1.13.1).

Records, by number (the record files are named in the d1 index):
- 00, tool version commands: every tool printed its pinned version.
- 01, `.claude/hooks/validate-agent-files.sh`: exit 0, 19 roles, 19 agents, 1162 files
  with one writer.
- 02, `.agents/render.sh --check`: exit 0, 44 generated files match.
- 03, `test_guard_dangerous.py` in the copy: **exit 1, 94 of 95 passed, 1 failed**
  (see below).
- 03b, the failing test alone, in the copy: exit 1, the same failure.
- 04, `timeout 50m scripts/check.sh`: **exit 1, 7 of 8 gates PASS**, including `sbt`
  (11 test summaries, 0 failed; `markTestRun` counted 14 project test runs; 157 tests
  that need the git-ignored 25k run are skipped, see "Build commands");
  `terraform` FAIL (see below).
- 05, `terraform fmt -check -recursive -diff infra`: exit 0.
- 06, `init -backend=false`, `validate` and `test` for the five stacks: exit 0; 5 of 5
  valid; tests 6, 5, 5, 6 and 1 passed (foundation to observability), 0 failed.
- 07, the failing hook test alone, in the main checkout: exit 0, OK.
- 08, `test_guard_ownership.py`: exit 0, 4 tests OK.
- 09, `test_verify_tests_ran.py`: exit 0, 17 tests OK.
- 10, dataset unit tests (`unittest discover`): exit 0, 19 tests OK.
- 11, `experiments/analysis/test_experiments.py`: exit 0, 23 tests OK.
- 12, `experiments/lib/pin.py --check`: exit 0, "stale: none".
- 13, `analyze.py --out /tmp/scholarchain-derived-check`: exit 0, 2 runs analyzed,
  169 missing-data entries.
- 14, `diff -r experiments/derived /tmp/scholarchain-derived-check`: exit 0, no
  difference (reproduced).
- 15, `validate-manifest.py datasets/dataset-manifest.yaml`: exit 0, 5 datasets.
- 16, `trivy config ... infra`: exit 0 (report only), 25 findings (3 CRITICAL,
  2 HIGH), the count Phase 12 review 4 recorded.
- 17, bounded run, Hadoop `LocalRunner`: exit 0, run `run-789d96db9a6835a0`.
- 18, bounded run, entity resolution `LocalMatchRunner`: sbt success, run
  `run-f7fc2f7ddbf56e7d`, 347 decisions (338 ACCEPTED, 5 UNRESOLVED, 4 CONFLICT,
  0 REJECTED); the record's exit 2 comes only from an added `ls` that confirms
  `target/local-run/er-tmp` was removed.
- 19, bounded run, Spark `LocalPipelineRun`: exit 0, run `run-5ae05a040a8c327f`
  SUCCEEDED, 0 of 116 invariants failed; window 1950-2026: 81 researchers, 78 coauthor
  edges, 29 components
  ([run summary](docs/agent-runs/phase-17/replay/d1/20b-local-run-spark-summary.json)).
- 20, `sbt packageJobs`: exit 0, three job jars in `target/jobs/` (entityResolution,
  hadoop, sparkAnalytics).
- 21, `sbt dockerLocal`: **exit 1**; the query-service jar was built, then
  `docker build` failed with "unable to prepare context: path
  .../replay-copy/target/docker/query-service not found", although that folder exists.
  The Docker CLI on this machine is the snap package (`/snap/bin/docker`), and a likely
  but unverified cause is the snap's private `/tmp`, since the copy lived under `/tmp`.
  No image was built in Phase 17; the images used in Phase 14 are in
  [phase-14/deploy-app-5.txt](docs/agent-runs/phase-14/deploy-app-5.txt).

Two results are not clean, and both are kept as found:
- Hook probe (03, 03b, 07): `GoldAncestorTest.test_other_paths_allowed` expects
  `find . -type d -name target -exec rm -rf {} +` to be blocked (exit 2), because it
  also deletes `project/target`.
  In the copy under `/tmp` the guard allowed it (`AssertionError: 0 != 2`, 94 of 95
  passed); in the main checkout and in the T8 clean copy, after sbt, it passes
  ([05b](docs/agent-runs/phase-17/replay/t8/05b-gold-ancestor-other-paths-allowed.txt)).
  Cause, found by the [final review](docs/agent-runs/phase-17/review-report.md)
  (finding 1): the guard collects protected names from the live `project/` tree (also
  `~/.sbt` and `~/.ivy2`; `build_names` in `guard-dangerous.sh`), so the command is
  blocked only when a `target` name exists there.
  A fresh clone has no `project/target` before its first sbt run.
  Open, MINOR, owner factory-engineer (`.claude/hooks/`); not repaired in Phase 17.
- Terraform gate (04): the first replay ran with `AWS_PROFILE=offline-no-aws` (an
  offline guard of the replay) but without an AWS config file that defines it, and
  `deployment_iam.tftest.hcl`, whose provider has static placeholder keys, failed with
  "failed to get shared config profile, offline-no-aws"; the gate stopped after the
  foundation stack.
  The rerun (05, 06) defined the profile in an empty offline config file
  (`AWS_CONFIG_FILE`, `AWS_SHARED_CREDENTIALS_FILE=/dev/null`,
  `AWS_EC2_METADATA_DISABLED=true`, no other environment) and every stack passed.
  This is a replay-environment cause, not a code defect; no AWS call, plan or apply ran.

Not replayed in Phase 17 D1, for time (the D1 agent was cut off by a usage limit and
rerun under a deadline): the per-project `sbt <project>/test` commands one by one (all
run inside `sbt check`, record 04) and `toolchain/install.sh`.
`sbt dockerLocal` ran and failed (record 21).

Not rerun in Phase 17, by rule: `scripts/plan.sh`, `deploy.sh`, `smoke-test.sh`,
`rollback.sh`, `run-bounded-pipeline.sh`, `run-experiment.sh`, `archive-evidence.sh` and
`cleanup.sh` (cloud or human-only); each section above points to the phase where it ran.

[b-spark]: experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/spark/run-72330a1a8e651ef2-summary.json
[b-hadoop]: experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/hadoop/run-8f46260ecd2efb18.json
[0b-report]: docs/agent-runs/phase-17/step-0b-service-engineer-report.md
[0b-01]: docs/agent-runs/phase-17/replay/step-0b/01-query-service-suite.txt

## Final report and video links

- Demonstration video: https://youtu.be/bXfGF3VTvR8
- Final report: https://github.com/alexajimenez24/ScholarChain/blob/v1.0-final/reports/final-report.md
