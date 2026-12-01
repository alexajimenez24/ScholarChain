# Data lineage

This file traces a source record to an answer.
Part 1 (Phase 17) gives the end-to-end chain and where it was never exercised.
The later sections hold the Phase 08 lineage facts, kept as written then.
Every hop carries provenance: source dataset, source record ID, snapshot, run ID and
the policy or schema version.
Stage details are in the files linked in each row.

## End-to-end chain (Phase 17)

| Hop | Names and schemas | Lineage carried |
|---|---|---|
| 1 Source record | `dblp-sample.xml`, `openalex-works.jsonl`, `crossref-works.jsonl`, each with `retrieval.json`; [manifest](../datasets/dataset-manifest.yaml) | file SHA-256, snapshot label, source record ID (for example the DBLP key) |
| 2 Raw upload (cloud) | `s3://<raw>/<source>/snapshot_date=<label>/`, create-only, written by `run-bounded-pipeline.sh` | SHA-256 and size checked against `retrieval.json` |
| 3 Hadoop J01 to J07 (`hadoop-v3`) | `export/{works,mentions,teams,pairs,authorpapers,topics,institutions,venues}`; `run-manifests/run-<id>.json` and `-summary.json` | run ID derived from inputs and settings; schemas such as `work-v1`, `author-mention-v1`, `match-candidate-v1`; `norm-v1` |
| 4 Entity resolution (`er-job-v1`) | `match-decisions/policy=er-v1/snapshot=<d>/run_id=<id>/`; its run manifest | upstream Hadoop run ID, policy `er-v1`, `match-v1` rows |
| 5 Spark (`spark-v5` at this commit) | graph, metrics, communities, semantic summaries, paper abstracts; load manifests `neptune`, `dynamodb`, `s3`, `s3vectors` | upstream run IDs; invariant counts; evidence IDs and provenance on rows |
| 6 Neptune | openCypher CSV files (`neptune-files-v1`, `neptune-load-manifest-v1`), bulk load | deterministic node and edge IDs; file hashes |
| 7 DynamoDB | researcher metrics (`researcher-metrics-v1`), run ledger | run ID, logic version |
| 8 S3 and S3 Vectors | chunk objects (`semantic-context-v1`, `chunk-v1`), vector key = chunk ID | `textUri`, `textSha256`, `embeddingModel`, run ID |
| 9 Evidence | `evidence-v1` items in an `evidence-bundle-v1` | `evidenceId`, `sourceUri`, `textHash`, `provenance` |
| 10 Answer | claims with evidence IDs, checked by `claim-verifier-v3`; `audit-record-v1` | query ID, plan, run IDs, model and prompt versions |

The Spark logic version of each run is in that run's manifest.

## Run IDs and how far each chain went

| Chain | Hadoop | Entity resolution | Spark | Reached | Evidence |
|---|---|---|---|---|---|
| Phase 17 local, 40-record sample | `run-789d96db9a6835a0` | `run-f7fc2f7ddbf56e7d` | `run-5ae05a040a8c327f` | hop 5 | [records 17 to 19](agent-runs/phase-17/replay/d1/README.md) |
| Phase 08 local, 25k | `run-03a81f6f54f3fc3c` | `run-cb5a0421c406737d` | `run-ccf619c509611f06` | hop 5; local ingestion tests | [phase-08](agent-runs/phase-08/human-gate.md) |
| Phase 14 EMR, 25k (`run-20261128t195548z-bc4d671`) | `run-77ce67c69b9aa84e` | `run-808bebfabd4a9b1e` | `run-8e24fa699faa456f` | hop 6: load completed, 8,149,564 records (human-reported) | [finish log](agent-runs/phase-14/pipeline-finish-5.txt), [gate](agent-runs/phase-14/human-gate.md) |
| Phase 15 EMR, 100k (`run-20261129t161529z-383004d`) | `run-8f46260ecd2efb18` | `run-5c802b508ee56a63` | `run-72330a1a8e651ef2` | hop 5; Neptune load failed | [INC-001](incidents/INC-001.md), [B manifests](../experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/) |

The 100k Spark run produced 392,350 graph nodes and 2,201,040 edges
([phase-15 report](agent-runs/phase-15/agent-report.md),
[Spark summary][b-spark]).

[b-spark]: ../experiments/b-emr-burst/raw/exp-20261130t041558z/manifests/spark/run-72330a1a8e651ef2-summary.json

## Never exercised in the cloud

- Hop 7: DynamoDB metrics were never loaded (`load-dynamo` never ran, at 25k or 100k).
- Hop 8: S3 Vectors was never populated.
- Hops 9 and 10: the deployed system never answered a query, so it produced no
  evidence bundle, claim or audit record.
  It made no LLM or embedding call.
- Causes: Bedrock was `NOT_AUTHORIZED` in the first account
  ([phase-14 gate](agent-runs/phase-14/human-gate.md)); the Phase 14 services failed
  to start; the second account was used only for experiment B, which timed out before
  `load-dynamo` and the embedding enqueue
  ([phase-15 gate](agent-runs/phase-15/human-gate.md)).
- Hops 8 to 10 are exercised only by tests on synthetic fixtures and in-memory or stub
  stores ([step 0b](agent-runs/phase-17/replay/step-0b/README.md)).
- No single recorded run traces one real source record all the way to an answer.

## Dataset coverage

- Pipeline snapshots (25k and 100k) processed DBLP plus **two** enrichment sources:
  OpenAlex and Crossref.
  This is **fewer than three** enrichment datasets; none was added.
- The manifest validator reports 5 dataset entries; its required list is `dblp`,
  `openalex`, `crossref`, `orcid`, and it also holds `fixtures`
  ([replay](agent-runs/phase-17/replay/d2/01-demo-readonly.txt)).
- ORCID was not fetched for the scale-up snapshots; the 100k Hadoop manifest has an
  empty `orcid` input.
  DBLP's own `orcid` author attributes are not the ORCID dataset.
- OpenAlex is partial: at 100k, 50,000 of 90,285 DOIs were requested and 49,749 works
  returned; Crossref: 5,000 requested, 4,516 found.
- 100k Hadoop input and accepted records: DBLP 100000 and 100000, OpenAlex 49749 and
  49730, Crossref 4516 and 4516
  ([phase-15 report](agent-runs/phase-15/agent-report.md)).
- The scale is below the recommended one, without instructor approval.

## Pipeline stages

| Stage | Reads | Writes | Documented in |
|---|---|---|---|
| Datasets | DBLP, OpenAlex, Crossref | local snapshot files | `datasets/dataset-manifest.yaml` |
| Hadoop J01 to J07 | snapshot files | work, mention, team, pair and export tables | [hadoop-jobs.md](hadoop-jobs.md) |
| Entity resolution er-v1 | Hadoop export | match decisions | [entity-resolution.md](entity-resolution.md) |
| Spark | Hadoop run and decision run | graph, metrics, summaries, JSON-lines | [spark-jobs.md](spark-jobs.md) |
| rag rendering | Spark JSON-lines rows | rendered documents and chunks | [embeddings.md](embeddings.md) |
| storage ingestion | rendered chunks | S3 text, source rows, vectors | [embeddings.md](embeddings.md) |

Stages exchange data only through versioned `core` contracts and run manifests.

## Lineage line for semantic context

```text
Spark row (JSON-lines: semantic-summaries, paper-abstracts; run manifest, run ID)
  -> rag rendering (template version, chunk-v1; one text per entity)
  -> storage chunk object in S3
       (semantic-context/<dataset>/run_id=<run>/<docType>/<chunkId>.json)
       with the source row in <docType>-source/ and, for two or more chunks, the whole
       document in <docType>-document/
  -> vector (key = chunkId; metadata = textUri pointer, textSha256, embeddingModel, runId)
  -> semantic-context-v1 item (fetched through textUri, hash checked)
```

- The Spark row names its source: summaries carry an evidence ID and provenance; abstract
  rows carry the source record ID from the Hadoop abstracts stage.
- Rendering uses only the Spark row; the four summary templates adopt Spark's text
  byte for byte, so one identity has one text.
- The vector stores no text.
  The chunk object holds the text, the template, the chunk policy, the ordinal and the
  chunk count.
- A reader follows `textUri` and compares the text hash with `textSha256`.
  A mismatch drops the hit.
- Evidence ID of an item: equal to Spark's for a one-chunk summary; a TEXT_CHUNK evidence
  ID per abstract chunk.
  Semantic context never supports a count, path, component or bridge value.
- Embedding version `<modelId>@<dimension>` is on every vector; locally
  `hash-embed-v1@256`.

Evidence: `docs/agent-runs/phase-08/step-01-rag-engineer-report.md`,
`step-02a-storage-engineer-report.md` and `step-02-rag-engineer-report.md`.

## Dataset scale-up and step-down (Phase 08)

The human decided on 2026-11-23 to move the integrated run from the 40-record sample to
100,000 DBLP works.
Raw data stays in git-ignored `datasets/samples/local/<snapshot>/`, and nothing was
uploaded to S3.

### Step S1, the 100,000-work snapshot (2026-11-24)

- DBLP: 100,000 works with at least 2 authors, 4,000 per year for 2000 to 2024.
  Rule: per year, the smallest sha256 of the DBLP key.
  The dump was 1,123,907,757 bytes; 8,793,669 records of the retained types were scanned.
- OpenAlex: PARTIAL.
  50,000 of 90,285 DOIs were requested, because the keyless daily budget ended in HTTP
  429.
  It returned 49,749 works, 25,078 of them with an abstract.
  DOIs were requested in sorted order, so coverage has a DOI-prefix bias.
- Crossref: 5,000 DOIs requested, 4,516 found.
- ORCID: unchanged, not fetched.
- Checksums and the year distribution are in the manifest and in
  `docs/agent-runs/phase-08/step-S1-dataset-engineer-report.md`.

### Steps S2 and S3 at 100,000 works

- Hadoop run `run-834f71c82961a194`: 570 s on the second attempt (the first used
  relative paths and failed); 154,246 works, 545,366 mentions, 980,859 pairs.
- Entity resolution `run-85fd79957d197ffc`: 4,561,097 decisions in 1:21:47.

### Step 00, Spark at 100,000 works failed

- Attempt 1 ran out of memory after 23:04 with a 2 GB heap.
- Attempt 2, with 32 shuffle partitions, was killed at the 90-minute limit.
- The run `run-c4b35c788d05a93c` is not usable and no later step reads it.
- Under the step-down rule the chain reran at 25,000 works.
- spark-engineer retried at full scale once before stepping down; that is recorded as a
  possible deviation from the rule, for the human to decide.

### The 25,000-work step-down

| Step | Run or output | Observed |
|---|---|---|
| S1b | `datasets/samples/local/2026-11-24-25k/` | 25,000 works, 1,000 per year; OpenAlex 12,433 (6,292 abstracts); Crossref 1,137 |
| S2b | Hadoop `run-03a81f6f54f3fc3c` | 187 s; 38,564 works, 136,266 mentions, 241,686 pairs |
| S3b | decision `run-cb5a0421c406737d` | 903,286 decisions in 1:19:48 |
| 00b | Spark `run-c73766e8001fce5a` | 24:56; INVARIANT_FAILURES, not used |
| 00d | Spark `run-ccf619c509611f06` | 25:14; SUCCEEDED, 114 invariants, 0 nonzero |

- S1b derives the subset from the 2026-11-24 snapshot with the `subset` command, with no
  new fetch; a rerun of the S1 rule at 25,000 is byte-identical for DBLP.
- The manifest records it in `derived_subset_25k`.
- 00b had one nonzero invariant (`componentsNotConverged`):
  components did not converge in 40 iterations for 1950-2026.
  The empty path index was not an invariant then; `pathRequestedNotFound` was added in 00d.
- Repair 00c: core `graph.componentMaxIterations` 40 to 100.
- Repair 00d: path pair rule `spark-v4`, targets chosen from each source's reach within
  6 hops, at most 112 pairs per window; 278 path documents.
- Later steps read `run-ccf619c509611f06` through its run manifest.

OpenAlex coverage in the 25,000-work subset is thin: 12,433 works for 22,602 DOIs.
