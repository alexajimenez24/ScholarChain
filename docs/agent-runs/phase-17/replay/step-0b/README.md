# Phase 17 step 0b: query replay without AWS

Date: 2026-11-30.
Commit: `c049830ed356f3440dfc81a4d4125932f694d56e`.
The tree had a modified `STATUS.md` and the untracked `docs/agent-runs/phase-17/` before and after the runs.
Owner: service-engineer.

**No deployed query was ever answered in the cloud.**
The Phase 14 services failed to start, and the Phase 15 app was not deployed.
Everything here is a local test run and must not be presented as cloud output.

## Is there a documented local mode?

No documented, runnable local mode for answering a query was found.

- `QueryServiceMain` is wired only to AWS adapters (DynamoDB, S3, S3 Vectors, Bedrock embedder, Neptune):
  `modules/services/query/src/main/scala/scholarchain/services/query/QueryServiceMain.scala`, lines 58-147.
- rag has `LocalRuntime`, a library that loads a Spark JSON-lines export into in-memory stores.
  `modules/rag/MODULE.md` shows a usage snippet under "Usage on in-memory stores"; it relies on test scope and has no query runner.
- `LocalIngestionRun` (rag test scope) runs ingestion only.
  `ServingLoadProbe` measures serving-load memory only.
- No new mode, runner, script or console driver was made.
  No frozen local run output was loaded in this replay.

So this replay is the existing test suites.

## Files

| File | Content | Result |
|---|---|---|
| [01-query-service-suite.txt](01-query-service-suite.txt) | First run of `QueryServiceSuite`, including compilation; suite totals only | 29 passed, 0 failed, 0 ignored, exit 0 |
| [02-rag-workflow-suites.txt](02-rag-workflow-suites.txt) | `WorkflowSuite`, `LocalRuntimeSuite`, `VerificationSuite`, with test names (`-- -v`) | 35 passed (15 + 6 + 14), 0 failed, 0 ignored, exit 0 |
| [03-query-service-suite-names.txt](03-query-service-suite-names.txt) | Second run of the same 29 tests as file 01, with test names (`-- -v`) | 29 passed, 0 failed, 0 ignored, exit 0 |

Distinct tests: 64.
The files contain ANSI color codes.

## Response bodies are NOT visible

The output shows only test names, timings, totals and pass or fail.
It shows no question, answer, claim, evidence item, explain body or rejected claim.
All four requested items are therefore shown **only by test assertions**.
A passing test means the assertions at the cited lines held in this run.
Paths and line numbers below are relative to the repository root, at the commit above.

## The four items

Q = `tests/module-unit/services/query/QueryServiceSuite.scala` (output: file 03).
W = `tests/module-unit/rag/WorkflowSuite.scala` and V = `tests/module-unit/rag/VerificationSuite.scala` (output: file 02).

| Item | Test | Assertions | Not shown |
|---|---|---|---|
| (1) Evidence-backed answer | Q `end to end: a signed request, an evidence-backed answer, and each cited evidence item` | Q:659-664: 200, not abstained, expected run ID, first claim has text and is not `UNSUPPORTED` | The answer text |
| (1) Evidence-backed answer | Q `a synchronous query returns a verified, evidence-backed answer with IDs and a metric` | Q:121-131: 200, `succeeded`, not abstained, every claim has evidence IDs, `modelVersion` `none` | The answer text; despite the test name, these lines do not assert the answer's `verification` value |
| (2) Evidence lookup for one claim | Q `end to end: ...` | Q:665-673: first evidence ID of the first claim; 200, same ID, non-empty `sourceUri`, same run ID, no bearer token in the body. The test name says "each cited evidence item", but it fetches only this one | The evidence body |
| (2) All cited IDs | Q `lifecycle with fakes: query, claims, evidence by ID, job, result and explanation agree` | Q:646-651: every cited ID is in explain and each lookup is 200 with that ID | The bodies |
| (3) Explain | Q `explain returns the plan, stages, versions, evidence IDs, scores, counters and no reasoning` | Q:528-551: plan, stages, versions, evidence IDs and score components, counters, verification, no reasoning or prompt field; unknown query 404 | The explain body |
| (4) Unsupported-claim rejection | W `repair M4: an answer that abstains because no claim survived carries no researcher rows` | W:498-510: a scripted model says 77 where the record says 41; no claim survives, the answer abstains with verification `UNSUPPORTED`, and the audit lists the two removed claims, both with status `CONFLICTING` | The removed text and the answer |
| (4) Rejection of an injected figure | W `prompt injection: retrieved text stays fenced data; an obeyed injection is removed and the summary replaced` | W:297-311: the claims with 999 are removed (`CONFLICTING`). The summary still states 999, labeled `UNVERIFIED interpretation` (W:303-309), and is not replaced in this case despite the test name (W:305) | The bodies |
| (4) Checker status `UNSUPPORTED` | V `a claim that cites nothing in the bundle, or a value no cited item holds, is unsupported` | V:381-389: a claim citing a nonexistent evidence ID gets check status `UNSUPPORTED` and its figure reads `[unverified]`. This tests the checker alone, not an answer or a route | The checker output |

Item (4) needs care in documents.
The end-to-end rejection removes claims with per-claim status `CONFLICTING`; `UNSUPPORTED` is the status of the resulting answer.
It is a rag workflow test with a scripted model, not an HTTP request.
No test in `tests/module-unit/services/query/` mentions `removedClaims`, so a claim rejection was not shown through `/v1/query` or `/v1/explain`.

## What the replay shows

- The real `CollaborationWorkflow` and `QueryApp` routes, called directly as `HttpRoutes`, satisfy the assertions above with the deterministic synthesizer.
- `LocalRuntimeSuite` `loads every partition through the manifests and answers like the in-memory world`
  (`tests/module-unit/rag/LocalRuntimeSuite.scala`, lines 184-236) writes a fixture export to disk, loads it through `LocalRuntime`, runs stages 1 to 10 on a shortest-path question and asserts a `VERIFIED` answer.
  This calls the workflow directly, not the HTTP routes.

## What it does not show

- Real data: the researchers and works are hand-built synthetic fixtures (`QueryFixture.scala` has three researchers; rag uses `RagWorld`). It uses neither the 25k nor the 100k run.
- Real stores: key-value, graph, object and vector stores are in memory. No Neptune, DynamoDB, S3, S3 Vectors or SQS. The query fixture's vector indexes are empty.
- A real model or embedding: the query path uses the deterministic synthesizer; model-path tests use `ScriptedLlm`; the embedder is the hashing fake. No Bedrock call.
- A running service: no server, socket, container, API Gateway or VPC Link.
- Real authentication: tokens are signed by an RSA key that the test generates locally (`TestJwt.scala`) and checked against that static key. No Cognito or JWKS fetch.
  No token or key appears in the output files.
- Answer quality, latency or scale. The timings are test timings.

## README and demo-script guidance

Do not write sample response JSON as if this replay printed it; it printed none.
Cite the command, the output file, the test name and the assertion lines, and state the limits above.
