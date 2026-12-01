# ScholarChain deliverable index

<!-- Owner: documentation-engineer. Phase 17 task D1 created it; later Phase 17 tasks
update the status of the entries marked PLANNED. -->

This index maps every deliverable of the assignment to a path.
The list comes from `docs/spec/assignment.md`, "Required deliverables" (D01 to D20),
and from the Phase 17 documentation list.
Status values:
- PRESENT: the path exists in the repository now.
- PARTIAL: the path exists, but part of the minimum contents is missing; the entry says
  what and why.
- PLANNED: a later Phase 17 task creates it; the entry names the task.
- MISSING: it does not exist; the entry says why.

Written in Phase 17 task D1 on 2026-11-30, against commit `c049830` plus the
uncommitted Phase 17 files.
Every PRESENT path was checked to exist when this index was written.

## Required deliverables D01 to D20

D01, private Git repository: PARTIAL.
- Path: this repository, branch `main`.
- Missing: the final tag; the human creates it after the Phase 17 commit.

D02, agentic constitution: PRESENT.
- [CLAUDE.md](../CLAUDE.md), [AGENTS.md](../AGENTS.md), [docs/agents.md](agents.md).
- Subagents: [.claude/agents/](../.claude/agents/), rendered from
  [.agents/roles/](../.agents/roles/) by `.agents/render.sh`.
- Settings, hooks and commands: [.claude/settings.json](../.claude/settings.json),
  [.claude/hooks/](../.claude/hooks/), [.claude/commands/](../.claude/commands/).
- MCP configuration without secret values: [.mcp.json](../.mcp.json).
- Tool versions: [toolchain/LEDGER.md](../toolchain/LEDGER.md) and the per-phase
  `versions.md` files under [docs/agent-runs/](agent-runs/README.md).
- How to invoke every agent: [README.md, agent catalog](../README.md#agent-catalog).

D03, agent run evidence: PARTIAL.
- Path: [docs/agent-runs/](agent-runs/README.md), one folder per phase, 01 to 17.
- Missing pieces are listed under "Gaps in the phase records" below.

D04, deterministic build: PRESENT.
- [build.sbt](../build.sbt), [project/](../project/), the version ledger
  [project/Versions.scala](../project/Versions.scala), and
  [.scalafmt.conf](../.scalafmt.conf).
- Gate: `sbt check` (replayed in [replay/d1](agent-runs/phase-17/replay/d1/README.md)).

D05, dataset package: PARTIAL.
- [datasets/dataset-manifest.yaml](../datasets/dataset-manifest.yaml),
  [datasets/schemas/](../datasets/schemas/), [datasets/scripts/](../datasets/scripts/).
- Samples: [datasets/samples/real/](../datasets/samples/real/) and
  [datasets/samples/fixtures/](../datasets/samples/fixtures/).
- Missing: no real ORCID record is committed (privacy, manifest entry `orcid`).
- Missing: the 25k and 100k snapshots exist only on the build machine (git-ignored).

D06, Hadoop package: PRESENT.
- [modules/hadoop/](../modules/hadoop/MODULE.md),
  [tests/module-unit/hadoop/](../tests/module-unit/hadoop/),
  [docs/hadoop-jobs.md](hadoop-jobs.md),
  [scripts/emr/scholarchain-step.sh](../scripts/emr/scholarchain-step.sh).

D07, entity-resolution package: PRESENT.
- [modules/entity-resolution/](../modules/entity-resolution/MODULE.md),
  [docs/entity-resolution.md](entity-resolution.md).
- Gold set (human-labelled): [datasets/gold/](../datasets/gold/).
- Evaluation: group 1 of [docs/evaluation.md](evaluation.md).

D08, Spark package: PRESENT.
- [modules/spark/](../modules/spark/MODULE.md),
  [tests/module-unit/spark/](../tests/module-unit/spark/),
  [docs/spark-jobs.md](spark-jobs.md).
- Bounded run results: [phase-08 gate](agent-runs/phase-08/human-gate.md) (25k, local)
  and the 100k EMR summary under
  [experiments/b-emr-burst/raw/](../experiments/b-emr-burst/raw/).

D09, storage package: PARTIAL.
- [modules/storage/](../modules/storage/MODULE.md), [docs/storage.md](storage.md),
  [docs/embeddings.md](embeddings.md).
- Not implemented: the optional OpenSearch adapter (human addendum).
- Never done in the cloud: S3 Vectors population, DynamoDB metrics at 100k.

D10, runtime collaboration-analysis package: PRESENT as code and tests.
- [modules/rag/](../modules/rag/MODULE.md), [prompts/](../prompts/),
  [docs/runtime-workflow.md](runtime-workflow.md).
- Never answered a query in the cloud.

D11, microservices package: PRESENT as code and tests.
- [modules/services/](../modules/services/MODULE.md), [docs/api.md](api.md).
- The deployed services never started (Phase 14).

D12, Terraform package: PRESENT.
- [infra/](../infra/README.md) and [infra/environments/dev/](../infra/environments/dev/).
- Plans: `plan-*.txt` in [phase-14](agent-runs/phase-14/) and
  [phase-15](agent-runs/phase-15/).
- Security scan (trivy): [phase-12 review 4](agent-runs/phase-12/review-report-04.md).
- Phase 17 validation replay: [replay/d1](agent-runs/phase-17/replay/d1/README.md).

D13, reproducibility automation: PARTIAL.
- [scripts/](../scripts/): `check.sh`, `package.sh`, `plan.sh`, `deploy.sh`,
  `smoke-test.sh`, `run-bounded-pipeline.sh`, `run-experiment.sh`,
  `archive-evidence.sh`, `rollback.sh` and `cleanup.sh`.
- Not implemented: the optional CI workflow (`.github/workflows/` is empty).

D14, deployment package: PARTIAL.
- Image digests: [phase-14/deploy-app-5.txt](agent-runs/phase-14/deploy-app-5.txt).
- Deployment report: [phase-14/agent-report.md](agent-runs/phase-14/agent-report.md).
- Release manifest: [scripts/release/release-manifest.json](../scripts/release/release-manifest.json),
  PRESENT (task T9), generated by `scripts/release-manifest.sh` and checked by
  `scripts/release-manifest.sh --check`.
- Missing: no smoke test was run, because the services never started.
- Missing: `rollback.sh` was never run; there was no earlier app revision.

D15, experiment package: PARTIAL.
- Manifests and runners for A to G: [experiments/](../experiments/README.md).
- Raw data of B: [experiments/b-emr-burst/raw/](../experiments/b-emr-burst/raw/).
- Derived tables and plots: [experiments/derived/](../experiments/derived/).
- Missing: only B ran, and it failed (TIMED_OUT); A, C, D, E, F and G never ran.
- Missing: `load-tests/` is empty, because D (query load) never ran.

D16, evaluation package: PARTIAL.
- [docs/evaluation.md](evaluation.md) and
  [experiments/phase-16/](../experiments/phase-16/).
- Missing data: retrieval and answer quality (G never ran), throughput and latency
  (D never ran).

D17, documentation package: PARTIAL (evaluation plots and some verified Region
availability are missing); see the next section.

D18, final report: PRESENT, pending the final re-check.
- Path: [reports/final-report.md](../reports/final-report.md) (Phase 17 task D3).
- It has the assignment's 25 sections in order and states the clean-copy test run, the
  release manifest and the first final review; not the re-check result.
- Its public link stays a marked placeholder in the README until the human fills it in.

D19, demonstration video: MISSING until the human records it.
- The README link is a marked placeholder
  ([README.md](../README.md#final-report-and-video)).

D20, cleanup evidence: PARTIAL.
- Before cleanup (list mode):
  [phase-15/temp-cleanup-list.txt](agent-runs/phase-15/temp-cleanup-list.txt) and
  [phase-15/sc2-cleanup-list.txt](agent-runs/phase-15/sc2-cleanup-list.txt).
- After cleanup, sc2:
  [phase-15/sc2-cleanup-checks.txt](agent-runs/phase-15/sc2-cleanup-checks.txt).
- Retained-state explanation: cleanup section of
  [phase-15/human-gate.md](agent-runs/phase-15/human-gate.md).
- Missing: no after-cleanup inventory of the temp account is in the repository.

## Phase 17 documentation

- README: [README.md](../README.md), PRESENT (task D1).
- Deliverable index: this file, PRESENT (task D1).
- Agent ownership and authority: [docs/agents.md](agents.md), PRESENT
  (factory-engineer; referenced, not rewritten).
- Architecture with build-time and runtime diagrams:
  [docs/architecture.md](architecture.md), PRESENT (task D2); the Mermaid diagrams
  were not rendered.
- Data lineage: [docs/data-lineage.md](data-lineage.md), PRESENT (updated in D2).
- Threat model: [docs/threat-model.md](threat-model.md), PRESENT (task D2).
- Service limits and Region availability: [docs/service-limits.md](service-limits.md),
  PARTIAL: several Region availability and quota facts are marked unverified.
- Runbook: [docs/runbook.md](runbook.md), PRESENT (task D2); cloud commands not rerun;
  smoke test and rollback never ran against a deployment.
- Demo script for the 22 items: [docs/demo-script.md](demo-script.md), PRESENT (task
  D2): 8 live, 8 from archived evidence, 6 not available.
- API specification or route reference: [docs/api.md](api.md), PRESENT (routes checked
  in D2).
- Evaluation: [docs/evaluation.md](evaluation.md), PARTIAL: plots are largely missing
  (two Neptune capacity SVG files only), besides the missing data under D16.
- Final report: [reports/final-report.md](../reports/final-report.md), PRESENT (task
  D3), pending the final re-check.
- Incident report: [docs/incidents/INC-001.md](incidents/INC-001.md), PRESENT
  (incident-responder); INC-002 was not written.
- Release manifest and the script that makes it: `scripts/release/release-manifest.json`
  made by `scripts/release-manifest.sh` (artifact list in `scripts/lib/release_manifest.py`),
  PRESENT (task T9, infra-engineer).
- Clean-checkout test report: `docs/agent-runs/phase-17/test-report.md`, PRESENT
  (task T8, test-engineer).
- Final review: [review-report.md](agent-runs/phase-17/review-report.md), PRESENT
  (task T10, code-reviewer, narrowed scope): APPROVE WITH NOTES.
- Final re-check: `docs/agent-runs/phase-17/review-report-02.md`, PRESENT.
- README command replay:
  [docs/agent-runs/phase-17/replay/d1/](agent-runs/phase-17/replay/d1/README.md),
  PRESENT (task D1).
- Local query replay through tests: [replay/step-0b][0b], PRESENT (service-engineer).

[0b]: agent-runs/phase-17/replay/step-0b/README.md

## Gaps in the phase records

Checked by listing each `docs/agent-runs/phase-NN/` folder on 2026-11-30.
- `phase-01/` has no `commit.txt`; the Phase 1 commit is `3fdfeb7` ("Phase 1 commit")
  in the git history.
- `phase-08b/` and `phase-11/` have no file named `agent-report.md`; their reports are
  the `step-*`, `repair-*` and `test-report*` files in the same folders.
- `phase-17/commit.txt` does not exist yet; the human writes it after the commit.
- Phase 14 never ran `scripts/archive-evidence.sh` (Phase 14 gate, "Not done at close").
