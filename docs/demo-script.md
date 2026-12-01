# Final demonstration script

This script maps each of the 22 items of "Demonstration requirements" in
[the assignment](spec/assignment.md) to exactly one of three classes:

- LIVE: run or open it during the demonstration.
- ARCHIVED: show a file saved when the thing happened.
- NOT AVAILABLE: it cannot be shown; the reason is given.

Read this first.

- **No deployed query was ever answered in the cloud.**
  The Phase 14 services failed to start
  ([phase-14 gate](agent-runs/phase-14/human-gate.md)), and the app was not deployed in
  Phase 15 ([phase-15 report](agent-runs/phase-15/agent-report.md)).
- Both AWS accounts are torn down, so nothing in the cloud can be shown live.
- The assignment asks for a demonstration that does not rely only on prerecorded
  screenshots.
  ARCHIVED items are saved text and data files, not screenshots, but they are recordings
  and cannot meet "show it happening".
  That applies to items 6, 9, 10, 17, 18, 20, 21 and 22.
  Items 11 to 15 and 19 cannot be shown at all.

| Class | Items | Count |
|---|---|---|
| LIVE | 1, 2, 3, 4, 5, 7, 8, 16 | 8 |
| ARCHIVED | 6, 9, 10, 17, 18, 20, 21, 22 | 8 |
| NOT AVAILABLE | 11, 12, 13, 14, 15, 19 | 6 |

## Setup for live commands

Never run `sbt` in the main checkout (or in a `scholarchain-p16` folder): it can
overwrite the frozen Phase 16 inputs under `target/`
([frozen list](agent-runs/phase-16/frozen-raw.sha256)).
Use a fresh clone of the submitted tag, outside `/tmp` (`sbt dockerLocal` failed in a
copy under `/tmp`; [replay record](agent-runs/phase-17/replay/d1/README.md)).
Before any live run of the guard probe in that clone, run sbt or `scripts/check.sh`
there; otherwise expect one failure (94 of 95), because that hook test needs
`project/target`, which sbt creates
([final review](agent-runs/phase-17/review-report.md), finding 1).

```bash
git clone <repository URL> ~/demo/ScholarChain
cd ~/demo/ScholarChain && git checkout <tag>
source toolchain/env.sh
```

The clone step and a run in such a clone were not replayed by documentation-engineer.
Run one `sbt` at a time, in the foreground, under `timeout`.

## 1. Private repository structure: LIVE

```bash
git ls-tree --name-only HEAD
ls modules .claude/agents
```

Replayed read-only in the main checkout
([record](agent-runs/phase-17/replay/d2/01-demo-readonly.txt)).
Show the "private" setting on the hosting site's page; no repository file proves it.

## 2. Agent ownership map: LIVE

Open [docs/agents.md](agents.md) sections 1 (ownership map) and 2 (machine-read
territory block).

## 3. An agent role file: LIVE

Open [.agents/roles/code-reviewer.md](../.agents/roles/code-reviewer.md) and its
rendered copy [.claude/agents/code-reviewer.md](../.claude/agents/code-reviewer.md);
point at the `tools` fence (no Write, no Edit).
`.agents/render.sh --check` shows that the copies match
([record](agent-runs/phase-17/replay/d1/02-render-check.txt)).

## 4. Dangerous-command hook blocks a probe: LIVE

Use only the inert probe.
In Claude Code, started in the clone, ask it to run exactly this:

```bash
echo 'terraform destroy'
```

It only prints text if it ran; `guard-dangerous.sh` must block it before it runs.
Not replayed in this task.
The human ran it with two other probes in Phase 11, and all three were blocked
([phase-11 gate](agent-runs/phase-11/human-gate.md)).
Never type a real destructive command as a probe.
State the open guard residuals ([threat model](threat-model.md#destructive-commands)):
the hook is one layer, not a sandbox.

## 5. Test-stop hook: LIVE

Show the `Stop` entry of [.claude/settings.json](../.claude/settings.json) and
[verify-tests-ran.sh](../.claude/hooks/verify-tests-ran.sh), then run its tests:

```bash
PYTHONDONTWRITEBYTECODE=1 timeout 10m python3 -I \
  .claude/hooks/test_verify_tests_ran.py
```

Replayed in Phase 17 D1: 17 tests OK, about 5 s
([record](agent-runs/phase-17/replay/d1/09-test-verify-tests-ran.txt)).

## 6. A phase report and repair record: ARCHIVED

Phase 16, in order:
[agent-report.md](agent-runs/phase-16/agent-report.md),
[review-report.md](agent-runs/phase-16/review-report.md) (findings),
[repair-01-documentation-engineer.md][r16] (the repair) and
[review-report-02.md](agent-runs/phase-16/review-report-02.md) (APPROVE, 4 nits).

[r16]: agent-runs/phase-16/repair-01-documentation-engineer.md

## 7. A clean `sbt check` result: LIVE

```bash
timeout 45m sbt check
```

In the clone only.
Allow tens of minutes; do not start it during a short slot without a fallback.
Fallback (say it is a recording):
[04-scripts-check.txt](agent-runs/phase-17/replay/d1/04-scripts-check.txt).
There the `sbt` gate passed inside `scripts/check.sh`, in a copy of the working tree.
Its suite totals add to 1189 tests with 0 failed, 157 skipped and 1 ignored (sum made
by documentation-engineer from the `Passed: Total` lines).
That script run ended with exit 1 because its Terraform gate failed for a replay
environment reason; records
[05](agent-runs/phase-17/replay/d1/05-terraform-fmt.txt) and
[06](agent-runs/phase-17/replay/d1/06-terraform-validate-test.txt) pass.
Also show the Phase 17 clean-copy run by test-engineer (task T8), where
`sbt clean check` exited 0
([test report](agent-runs/phase-17/test-report.md),
[record](agent-runs/phase-17/replay/t8/01-sbt-clean-check.txt)).
Say that the 157 skips are benchmark and workflow-gate tests that need the git-ignored
25k run, so "0 failed" does not cover them.

## 8. Dataset manifest and source samples: LIVE

```bash
timeout 60 python3 -I -B datasets/scripts/validate-manifest.py
head -12 datasets/samples/real/dblp-sample.xml
head -c 600 datasets/samples/real/openalex-works.jsonl
head -c 600 datasets/samples/real/crossref-works.jsonl
```

The validator and the DBLP lines were replayed
([record](agent-runs/phase-17/replay/d2/01-demo-readonly.txt)); the two `head -c`
lines were not.
Open [dataset-manifest.yaml](../datasets/dataset-manifest.yaml).
Say that only two enrichment sources (OpenAlex, partial, and Crossref) went through
the 25k and 100k snapshots; ORCID was never fetched for them
([data lineage](data-lineage.md#dataset-coverage)).
The ORCID file under `datasets/samples/fixtures/` is a fixture, not real data.

## 9. Hadoop execution evidence and counters: ARCHIVED

100k EMR run `run-20261129t161529z-383004d`, Hadoop job run `run-8f46260ecd2efb18`:

- record counts: [Hadoop summary][b-had];
- counters: [pipeline-hadoop-counters.csv][counters], derived from the step logs;
- EMR step times: [steps.json][steps].

Optional local run on the 40-record sample:
[record 17](agent-runs/phase-17/replay/d1/17-local-run-hadoop.txt), about 84 s there;
commands in [README, bounded local data run](../README.md#bounded-local-data-run-no-aws).

[b-had]: ../experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/hadoop/run-8f46260ecd2efb18-summary.json
[counters]: ../experiments/derived/pipeline-hadoop-counters.csv
[steps]: ../experiments/b-emr-burst/raw/exp-20261130t041558z/emr/j-00958253RGZVH6EVRQG6/steps.json

## 10. Spark execution evidence and graph outputs: ARCHIVED

Spark run `run-72330a1a8e651ef2`: [Spark summary][b-spark] (SUCCEEDED, graph node,
edge, metric and community counts); the
[phase-15 report](agent-runs/phase-15/agent-report.md) gives 2,201,040 edges.
Only manifests and summaries are in the repository.
The graph files themselves were in S3 and are not shown.
Local alternative with the same job code:
[record 19](agent-runs/phase-17/replay/d1/19-local-run-spark.txt)
(`run-5ae05a040a8c327f`, SUCCEEDED, 0 of 116 invariants failed;
[run summary](agent-runs/phase-17/replay/d1/20b-local-run-spark-summary.json)).

[b-spark]: ../experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/spark/run-72330a1a8e651ef2-summary.json

## 11. Neptune graph query: NOT AVAILABLE

No openCypher query result from a deployed Neptune is in the repository.
The one completed bulk load (Phase 14, 25k, 8,149,564 records, human-reported) is a
load, not a query.
The 100k load failed ([INC-001](incidents/INC-001.md)), and both clusters are gone.
`NeptuneSuite` in `tests/module-unit/storage/` tests query templates against a local
stub only; do not present it as a Neptune query.

## 12. DynamoDB run or query record: NOT AVAILABLE

The tables were created
([phase-14 deploy-data.txt](agent-runs/phase-14/deploy-data.txt)), but no item, query
result or run-ledger record read from DynamoDB was saved.
`load-dynamo` never ran, and the tables are deleted.

## 13. S3 Vectors query returning source pointers: NOT AVAILABLE

The indexes were created, but S3 Vectors was never populated and never queried in the
cloud.
Pointer and hash checks are covered by unit tests on in-memory or stub stores only.

## 14. A complete user query through the API: NOT AVAILABLE

No deployed API answered a query, and no documented local mode runs a server query
without AWS ([step 0b](agent-runs/phase-17/replay/step-0b/README.md)).
Closest substitute, which does not meet this item: `QueryServiceSuite` calls the real
routes in memory with synthetic fixtures, fake stores, a locally signed test token and
the deterministic synthesizer.
Its [saved output][0b3] shows test names and pass or fail only, **no response bodies**;
the behavior is proven only by the test assertions (lines 659-664 of the suite).

```bash
timeout 30m sbt "queryService/testOnly \
  scholarchain.services.query.QueryServiceSuite -- -v"
```

[0b3]: agent-runs/phase-17/replay/step-0b/03-query-service-suite-names.txt

## 15. Evidence and explain endpoints: NOT AVAILABLE

Same reason as item 14.
Substitute only: the same suite asserts one evidence lookup (lines 665-673; the
`lifecycle with fakes` test covers every cited ID) and the explain fields
(lines 528-551).
No evidence or explain body was ever printed or saved.

## 16. Claim verification, with an unsupported claim: LIVE

Live as tests, not as an HTTP request.
In the clone:

```bash
timeout 30m sbt "rag/testOnly scholarchain.rag.WorkflowSuite \
  scholarchain.rag.LocalRuntimeSuite scholarchain.rag.VerificationSuite -- -v"
```

Replayed in step 0b: 35 of 35 passed
([output](agent-runs/phase-17/replay/step-0b/02-rag-workflow-suites.txt)).
Then open the assertions, because the output shows no claim text.

- `repair M4: an answer that abstains because no claim survived carries no researcher
  rows` (`tests/module-unit/rag/WorkflowSuite.scala` lines 498-510): a **scripted
  model** says 77 where the record says 41; both removed claims have status
  `CONFLICTING`, and the answer abstains with verification `UNSUPPORTED`.
- Checker status `UNSUPPORTED` for a claim citing a nonexistent evidence ID
  (`tests/module-unit/rag/VerificationSuite.scala` lines 381-389).

No claim rejection was shown through `/v1/query` or `/v1/explain`, and no real model
was used.

## 17. Reproduction scripts, replay steps, clean-checkout bounded run: ARCHIVED

- Scripts: [scripts/](../scripts/); agent replay steps:
  [README, reproducing the agentic workflow](../README.md#reproducing-the-agentic-workflow).
- Bounded local run, recorded in Phase 17 D1: records
  [17](agent-runs/phase-17/replay/d1/17-local-run-hadoop.txt),
  [18](agent-runs/phase-17/replay/d1/18-local-run-er.txt) and
  [19](agent-runs/phase-17/replay/d1/19-local-run-spark.txt).
  Record 18 exits 2 only because an added `ls` shows that the scratch folder is gone;
  its sbt run succeeded.
- Limit: these ran in a copy of the working tree with a throwaway git repository, not a
  clone of a tag.
  The agent replay steps were not rehearsed end to end by a second person.

## 18. Terraform plan or deployed-resource evidence: ARCHIVED

[phase-14/plan-app-5.txt](agent-runs/phase-14/plan-app-5.txt) (near its end:
`PLAN-SHA256 00d35d0d...`, signed in the
[phase-14 gate](agent-runs/phase-14/human-gate.md)) and
[phase-14/deploy-app-5.txt](agent-runs/phase-14/deploy-app-5.txt) (apply output; the
deploy failed at its verify step).
No plan is run live.

## 19. CloudWatch elasticity dashboard: NOT AVAILABLE

A dashboard is defined in
[infra/stacks/observability/main.tf](../infra/stacks/observability/main.tf), but that
stack was never applied in any account
([phase-14 report](agent-runs/phase-14/agent-report.md),
[phase-15 report](agent-runs/phase-15/agent-report.md)).
No dashboard existed.

## 20. Scale-out and scale-in evidence: ARCHIVED

EMR only, experiment B:

- [instances.json][inst]: fourth instance ready 10:29:35 CST, ended 11:58:58 with
  "Instance group was resized.";
- [capacity-samples.jsonl][samples] lines 9-10 (3 to 4) and 88-89 (4 to 3);
- summary table in the [phase-15 report](agent-runs/phase-15/agent-report.md).

Say the limits: one failed run; the extra node was ready for about 77 s of the Hadoop
step; requested capacity and CloudWatch series are empty, so there is no capacity plot;
no ECS scale event was observed.

[inst]: ../experiments/b-emr-burst/raw/exp-20261130t041558z/emr/j-00958253RGZVH6EVRQG6/instances.json
[samples]: ../experiments/b-emr-burst/raw/exp-20261129t161731z/capacity-samples.jsonl

## 21. One failure and recovery example: ARCHIVED

Failure with a confirmed fix (Phase 14): the loader step failed on Java 8
(`UnsupportedClassVersionError`); the repair was commit 6493ab9, and the next run got
past that error (it then failed for a different reason).
Evidence: the run table in the
[phase-14 gate](agent-runs/phase-14/human-gate.md).
Second example: [INC-001](incidents/INC-001.md); its recovery was only ending the
cluster by hand, with no successful rerun, and its preventive controls are not
implemented.
No injected failure test (experiment F) ran.

## 22. Cleanup or resource inventory evidence: ARCHIVED

- Before: [sc2-cleanup-list.txt](agent-runs/phase-15/sc2-cleanup-list.txt) and
  [temp-cleanup-list.txt](agent-runs/phase-15/temp-cleanup-list.txt).
- After, sc2 only:
  [sc2-cleanup-checks.txt](agent-runs/phase-15/sc2-cleanup-checks.txt): empty sections
  for Neptune, endpoints, NAT, VPC, EMR, DynamoDB and ECS.
  It does not list S3.
- The data-lake buckets and state buckets were retained by design.
  No after-cleanup inventory of the temp account is in the repository.

## Explaining agent-written files

The assignment requires the student to explain any agent-generated file the instructor
selects.
Prepare from the module notes (`modules/*/MODULE.md`) and the phase review reports.

