# Architecture

This document shows this repository's design at build time and at run time, and marks
what ran.
The final cloud state is **removed** in both accounts
([phase-15 gate](agent-runs/phase-15/human-gate.md)).

## Status marks

| Mark | Meaning |
|---|---|
| [RAN] | executed in the cloud at least once, with phase evidence |
| [APPLIED] | the resource was created by Terraform, but its function was not exercised |
| [FAILED] | started in the cloud and failed |
| [NEVER] | never deployed or never run in the cloud |
| [LOCAL] | exercised only locally or in tests |

## Build time

```mermaid
flowchart TD
  core --> hadoop
  core --> er[entityResolution]
  core --> spark[sparkAnalytics]
  core --> storage
  core --> rag
  storage --> rag
  core --> common[servicesCommon]
  core --> query[queryService]
  rag --> query
  storage --> query
  common --> query
  core --> graphsvc[graphService]
  storage --> graphsvc
  common --> graphsvc
  core --> worker[embeddingWorker]
  storage --> worker
  common --> worker
```

An arrow points from a library to the project that may depend on it
([AGENTS.md](../AGENTS.md), module dependency boundaries; [build.sbt](../build.sbt)).
Pipeline stages exchange data only through versioned `core` contracts on S3.

```mermaid
flowchart LR
  src[source tree] --> check["sbt check"]
  src --> jars["packageJobs: 3 job jars, plus assemblies"]
  jars --> images["3 service images"]
  src --> tf["Terraform: foundation, data, compute, app, observability"]
  tf --> plan["plan.sh"] --> gate["human gate: plan SHA-256 and cost"]
  gate --> deploy["deploy.sh"]
  images --> deploy
```

- `scripts/package.sh` builds jars and images; `deploy.sh` pushes the images.
- `sbt dockerLocal` failed in the Phase 17 replay copy under `/tmp` (cause unverified),
  so no image was built in Phase 17
  ([record 21](agent-runs/phase-17/replay/d1/21-sbt-dockerLocal.txt)).
- No CI workflow exists (`.github/workflows/` is empty; optional, not implemented).

## Run time: data pipeline

```mermaid
flowchart LR
  snap["local snapshot: DBLP, OpenAlex, Crossref"] --> raw["S3 raw [RAN]"]
  raw --> sfn["Step Functions pipeline [RAN]"]
  sfn --> had["EMR: Hadoop J01-J07 [RAN]"]
  had --> er["EMR: entity resolution er-v1 [RAN]"]
  er --> sp["EMR: Spark graph analytics [RAN]"]
  sp --> nl["Neptune bulk load [RAN at 25k; FAILED at 100k]"]
  nl --> ld["load-dynamo to DynamoDB [NEVER]"]
  ld --> enq["embedding enqueue to SQS [NEVER]"]
  enq --> wk["embeddingWorker [NEVER ran]"]
  wk --> bed["Bedrock Titan embeddings [NEVER called]"]
  wk --> vec["S3 Vectors [APPLIED, never populated]"]
  wk --> rags["S3 semantic context [NEVER]"]
```

- Phase 14, 25k: the Neptune load completed in the last run (8,149,564 records,
  human-reported), then the execution failed before `load-dynamo`
  ([gate](agent-runs/phase-14/human-gate.md)).
- Phase 15, 100k: Hadoop, entity resolution and Spark completed; the loader ran out of
  memory and the 4 h cap ended the run ([INC-001](incidents/INC-001.md)).
- EMR managed scaling went 3 to 4 to 3 instances once, in that run.

## Run time: query path

```mermaid
flowchart LR
  client --> apigw["API Gateway HTTP API with JWT authorizer [APPLIED, Phase 14]"]
  cog["Cognito [APPLIED]"] --> apigw
  apigw --> link["VPC Link and Cloud Map [APPLIED]"]
  link --> q["queryService on ECS Fargate [FAILED to start]"]
  link --> g["graphService on ECS Fargate [FAILED to start]"]
  q --> rag["rag workflow, stages 1-10 [LOCAL]"]
  rag --> nep["Neptune [NEVER queried by a service]"]
  g --> nep
  rag --> ddb["DynamoDB [APPLIED, metrics never loaded]"]
  rag --> sv["S3 Vectors and S3 text [LOCAL]"]
  rag --> llm["Bedrock Claude synthesis [NEVER called]"]
```

- All three services, the embedding worker included, exited with "Unable to access
  jarfile" (shown by the saved query-service log; inferred for the other two)
  ([phase-14 report](agent-runs/phase-14/agent-report.md)).
  The fix to the image directory mode was made in Phase 15 and checked locally only.
- The app stack was not applied in Phase 15.
- **No deployed query was ever answered.**
- The default synthesizer is deterministic (`LLM_ENABLED` defaults to false in code;
  the committed dev `app.json` sets `llm_enabled` true, and that app was never
  applied).

## Terraform stacks

| Stack | Main content | Cloud status |
|---|---|---|
| foundation | VPC, security groups, roles, budget and deny action | applied in both accounts |
| data | S3 buckets, DynamoDB tables, Neptune Serverless, S3 Vectors | applied in both accounts |
| compute | state machine, queues, ECR, EMR settings | applied in both accounts |
| app | ECS services, NAT, Cloud Map, API Gateway, Cognito | Phase 14: applied, services failed; Phase 15: planned only |
| observability | alarms and dashboard | never applied |

Evidence: [phase-14 report](agent-runs/phase-14/agent-report.md),
[phase-15 report](agent-runs/phase-15/agent-report.md),
[infra/README.md](../infra/README.md).

## Not implemented

The optional OpenSearch adapter and CI workflow were not implemented.
The embedding worker scales on CPU, not on the required queue backlog per task.

## Related documents

[data lineage](data-lineage.md), [runtime workflow](runtime-workflow.md),
[API reference](api.md), [threat model](threat-model.md), [runbook](runbook.md),
[agent ownership](agents.md).
The Mermaid diagrams were not rendered by documentation-engineer.
