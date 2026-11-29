HARNESS: claude-code
MODEL: opus, effort high (rag-engineer tier high in .agents/models.json; Opus 5.5)

STATUS: COMPLETE
OWNER: rag-engineer
WORK ORDER: Phase 14 step 21b, read-only code analysis at HEAD bc4d671. Question: with Neptune loaded (run-20261128t195548z-bc4d671), DynamoDB metrics empty, LLM_ENABLED=false and SERVING-MANIFEST = run-8e24fa699faa456f.json, does the smoke query return an evidence-backed answer, abstain or error?

ANSWER

(a) POST /v1/query for the smoke query ABSTAINS: HTTP 200, state succeeded, answer.abstained=true, reason "no deterministic graph or metric evidence was found for the question in window <widest window>". It still abstains with Neptune loaded.

Why:
- The smoke question never asks Neptune for coauthors. This corrects step 07, which said the plan is DIRECT_COAUTHORS.
  - smoke-test.sh:182-184 always puts the name in double quotes: `Who are the most frequent collaborators of "<name>"?`.
  - The CoauthorsOf pattern (Plan.scala:372-373) needs a letter right after "of " (NameText, not the quote-tolerant QName), so the quote stops it matching.
  - The quoted name still becomes the plan's researcher name (Quoted, Plan.scala:215-217).
  - wantsCoauthors is false (Plan.scala:223-225); DIRECT_COAUTHORS is added only when true (Plan.scala:228).
  - wantsRanking is false (a name is present, no top/rank word; Plan.scala:220).
  - The plan is [SEMANTIC_EXPLANATION] plus one researcher name.
  - Regexes checked with a Python run approximating \p{L} as ASCII letters: no CoauthorsOf match on the quoted form, a match on the unquoted form. No unit test covers the quoted form (PlannerSuite.scala:62, PipelineSuite.scala:60 use "coauthors of X").
- Researcher resolution: names and candidates come from the in-memory directory loaded from the Spark export on S3 (ServingData.scala:75-95), not DynamoDB. For a unique match the resolver makes 2 Neptune reads per candidate (Agents.scala:389-398; templates always allowed, Plan.scala:83, 123). An ambiguous or unknown name abstains with an identity reason (Evidence.scala:189-208).
- Metrics: DynamoDB GetItem on researcher-metric (Agents.scala:537-541, Tables.scala:498-503). A missing item is Right(None) (DynamoDbStore.scala:114-115): no metric row, no error.
- Ranking, bridges, temporal, coauthors, paths, communities and publications do nothing for this plan (Evidence.scala:238-320).
- Semantic retrieval: the query embedding calls Bedrock even with LLM_ENABLED=false (QueryServiceMain.scala:71, 75; SemanticContext.scala:255). A refusal maps to Left (Http.scala:85-86; Embedder.scala:90-92) and does not fail the query: only the note SemanticUnavailableNote is added (Evidence.scala:321-330, 350, 481-482). An absent vector index degrades the same way.
- Evidence bundle: built and written by the query service itself (Workflow.scala:161-164), not loaded by load-dynamo.
- Abstention rule: b.deterministic.isEmpty && (structural || ids.nonEmpty) (Evidence.scala:354-360).
- With an abstention the deterministic synthesizer always runs (Workflow.scala:146-148; Synthesis.scala:326-346); abstained=true (Workflow.scala:185). A completed workflow is Succeeded, HTTP 200 (QueryService.scala:193-197; QueryRoutes.scala:72).

(b) scripts/smoke-test.sh FAILS at line 191 ("the answer abstained (...)"). Other possible failures: line 189 (502 dependency_failed) if the resolver's Neptune reads fail (Agents.scala:141-143; QueryService.scala:258-259); line 188 (503) if serving data has not finished loading (QueryServiceMain.scala:114-119, 123-146).

Checks 1-3 (revision, health, edge 401) do not depend on DynamoDB, S3 Vectors or the manifest: container health is GET /healthz (ecs-service/main.tf:159-164); query-service readiness needs only the served run from S3 (QueryServiceMain.scala:110); graph-service needs one Neptune read (GraphServiceMain.scala:43); the worker needs its SQS consumer (EmbeddingWorkerMain.scala:63). No service reads the run ledger or load-dynamo data to start (only the worker builds a RunLedger, for vector loads, EmbeddingWorkerMain.scala:48).

Checks 4b-4e are never reached. If they were: 4b uses an in-memory index plus the bundle the query wrote (QueryService.scala:194; QueryServiceMain.scala:112); 4c an in-memory idempotency store (QueryServiceMain.scala:104); 4d is decided at request parsing (QueryRequests.scala:118); 4e is a Neptune node read (404 for "smoke-test").

(c) Confidence HIGH, from code, that the result is abstain or fail.
- Verified from code: everything with file:line above, and that with embedUnits "0" the stage not run is only LoadDynamo (ChooseEnqueue goes to TerminateCluster, pipeline.tf:263-274).
- Verified only by the ASCII Python approximation, not the Scala planner: the plan derivation.
- Depends on live data: the --researcher name resolving to exactly one researcher; the query task reaching Neptune (IAM in Terraform text: workload-roles/main.tf:111, 145-149, 153-156); the run's S3 export loading within task memory (unmeasured).
- Neptune data matches the templates: node :ID is the Spark nodeId (NeptuneExport.scala:9-13), templates select by id(n); properties exist with numeric types (NeptuneExport.scala:43-88, 557; GraphTemplates.scala:184-202; Agents.scala:673-680).
- No template filters by run_id; from the run log (not checked live) this is the first completed load, so Neptune should hold only run-8e24fa699faa456f, the same run as the directory.

(d) Evidence-backed answer now, with no code change and no pipeline run?
- smoke-test.sh: no (its question is fixed and quoted).
- A manual authenticated POST: likely yes with the unquoted form {"question": "Who are the coauthors of <Name>?", "mode": "sync"}. Inferred from code, not tested. It plans DIRECT_COAUTHORS; coauthors come from direct-coauthors-v1 (Evidence.scala:277-287; Agents.scala:706-721) as COAUTHOR_EDGE evidence, so it does not abstain; the deterministic synthesizer drafts a "Direct coauthors of ..." claim citing the edges (Synthesis.scala:446-466), with "no metrics row" and "semantic unavailable" notes. Conditions: the name resolves to exactly one researcher with at least one coauthor edge in the widest window. Not traced: whether ClaimVerifier marks the claim VERIFIED with no metric row; no test covers coauthor edges without metrics.

Smallest Phase 15 fixes (either is enough for the script):
1. Data step: run load-dynamo for this run (after the 21a fix). The smoke plan then gets this run's METRIC_RECORD (Agents.scala:543) and does not abstain. The answer gives the researcher's metrics, not collaborators.
2. Code (rag-engineer): let CoauthorsOf (and CollaboratedWith) accept quoted names (QName) in Plan.scala:372-375, with a planner test of the exact smoke-test form. The smoke question then uses Neptune coauthor edges ordered by joint publications, without DynamoDB.
Both are recommended.

FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN (read-only): wc, ls, grep, sed -n over repo sources and phase-14 reports; one python3 -I -c regex check (no files written); Read of cited files. No sbt, terraform, AWS or MCP call.
TEST RESULTS: none run (read-only order).
VALIDATION RESULTS: versions in this path: planner-v1, resolver-v1, metrics-agent-v1, evidence-pipeline-v1, deterministic-synthesis-v1, collaboration-workflow-v1. No prompt (LLM_ENABLED=false, QueryServiceMain.scala:49). Smoke plan operations: SEMANTIC_EXPLANATION only. Graph templates run: neighbors-out-v1 and direct-coauthors-v1 (resolver context). Abstention per Evidence.scala:356-360. Benchmarks not run.
ASSUMPTIONS: deployed windows, metric version and policies match the run manifest (ServingData checks at load); the --researcher name exists in the served run; the human-reported state is accurate.
RISKS:
- Step 07's "plan is DIRECT_COAUTHORS" is wrong for the quoted smoke form; its abstain conclusion stands for a different reason.
- Even with DynamoDB loaded, the smoke answer would be about metrics, not collaborators.
- Latent defect, inferred, not tested on Neptune: Work year is exported as Int (NeptuneExport.scala:55) but rag reads it with strOpt (Evidence.scala:435, Agents.scala:625): the topic filter would never keep a work in the window, and publication evidence would have an empty year.
- In-memory evidence index and idempotency store: if autoscaling adds query-service tasks (max 3, ecs-service/main.tf:215-228), checks 4b and 4c can fail on another task.
- Each query writes one evidence bundle to DynamoDB.
- MODULE.md (documentation-engineer): no public API change; known issue "quoted names disable coauthor planning" (Plan.scala:372-375).
MANUAL ACTION REQUIRED: none. The human chooses fix 1, fix 2 or both for Phase 15. An optional manual unquoted query costs only the running services' time.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: 21c app plan with this SERVING-MANIFEST and LLM_ENABLED=false. Expect the smoke test to fail at smoke-test.sh:191 unless fix 1 or 2 is applied first.
