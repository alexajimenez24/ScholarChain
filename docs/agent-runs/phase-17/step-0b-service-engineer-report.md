HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; `.agents/models.json` maps it to `sonnet`, effort medium; the effort in force was not observed)

STATUS: COMPLETE
OWNER: service-engineer
WORK ORDER: Phase 17 task T2 (step 0b), replay of the best available local end-to-end query without AWS. Time box 30 minutes: started 09:26 CST on 2026-11-30; test runs finished 09:32.

FILES CREATED (none in the repository), under `/tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/`:
- `step-0b/README.md`
- `step-0b/01-query-service-suite.txt`
- `step-0b/02-rag-workflow-suites.txt`
- `step-0b/03-query-service-suite-names.txt`
- `reports/step-0b-service-engineer-report.md`

FILES MODIFIED: none (no source, test, script, build or config file). The sbt runs wrote build output under `target/` directories.

COMMANDS RUN (observed, each exit 0; each piped through `tee` into the matching output file, with stdin from `/dev/null`):
1. `timeout 30m sbt "queryService/testOnly scholarchain.services.query.QueryServiceSuite"`
2. `timeout 30m sbt "rag/testOnly scholarchain.rag.WorkflowSuite scholarchain.rag.LocalRuntimeSuite scholarchain.rag.VerificationSuite -- -v"`
3. `timeout 30m sbt "queryService/testOnly scholarchain.services.query.QueryServiceSuite -- -v"`
Also: read-only `git`, `grep`, `sed` and `find` inspection, and `sha256sum -c` on the nine frozen XML entries.
The harness moved command 1 to the background after 180 s; nothing else was started until its completion notice arrived.
One earlier attempt at command 2 passed the sbt argument as a shell variable; guard-dangerous blocked it before it ran. It was rewritten with a literal argument.

TEST RESULTS:
- QueryServiceSuite: 29 total, 29 passed, 0 failed, 0 ignored (run twice).
- WorkflowSuite 15, LocalRuntimeSuite 6, VerificationSuite 14: 35 passed, 0 failed, 0 ignored.
- 64 distinct tests. `sbt check` was not run (forbidden by the work order; no source changed). No sparkAnalytics test ran.

VALIDATION RESULTS:
- Local mode: no documented, runnable local query mode found. `QueryWiring.assemble` builds only AWS adapters (`QueryServiceMain.scala:58-147`). `LocalRuntime` is a library with a test-scope usage snippet in `modules/rag/MODULE.md` and no query runner. `LocalIngestionRun` is ingestion only.
- Response bodies are not visible in any output: all of items (1) to (4) are shown only by test assertions. Line references below were checked against the source.
  1. Answer: `QueryServiceSuite.scala:655-664` (end to end) and `:118-132`.
  2. Evidence lookup: `QueryServiceSuite.scala:665-673`; all cited IDs at `:646-651`.
  3. Explain: `QueryServiceSuite.scala:522-552`.
  4. Rejection: `WorkflowSuite.scala:484-510` (answer `UNSUPPORTED`, removed claims `CONFLICTING`) and `:297-311`; checker-level `UNSUPPORTED` at `VerificationSuite.scala:381-389`. This is not an HTTP-level demonstration.
- Frozen input: the nine Spark JUnit XML entries (under `/home/ajcreator/scholarchain-p16/`) pass `sha256sum -c` after the runs. The other entries of that frozen list were not checked.
- A pattern scan of the three output files (AWS key IDs, JWT-like strings, 12-digit numbers, `Bearer `, private-key marker, the test canary) found 0 hits. Outputs do contain local paths with the machine user name.
- `.claude/.last-test-run` keeps its Nov 29 timestamp. `git status` shows the same two entries as at the start.
- Route table, status-code mapping, timeout policy, dependency graph: unchanged, nothing in this task altered them; the reference is `docs/api.md` (read from line 100 on) and was not re-verified route by route. Authentication in the replay: JWT signed by a locally generated test RSA key, verified against that static key; no Cognito.

ASSUMPTIONS:
- A console or REPL driver that prints bodies would count as building a new mode, so none was made.
- Adding three existing suites around the end-to-end test is within "replay the best one available".
- The statement that Phase 14 services failed to start and the Phase 15 app was not deployed comes from the work order and the human's Phase 17 additions; I did not re-verify it against Phase 14 or 15 evidence.

RISKS:
- Not done: no visible request or response for any item; no replay over frozen local run outputs (25k or 100k); no HTTP-level claim rejection; no running server.
- Fixture data, in-memory stores, hashing embedder, deterministic synthesizer or `ScriptedLlm`, empty vector indexes in the query fixture. No AWS, no LLM. This says nothing about the deployed system, answer quality or performance.
- The README query examples and demo script must not invent response bodies from this replay. The work order's alternative sources (Phase 14 smoke test, Phase 15 experiment G raw data) should be described only as what they actually hold; I did not inspect them.
- Test names that overstate their assertions (observed while mapping lines): "each cited evidence item" (`QueryServiceSuite.scala:655`) fetches one; "returns a verified ... answer" (`:118`) does not assert the answer's `verification`; "the summary replaced" (`WorkflowSuite.scala:252`) asserts `summaryReplaced` is `None` and a labeled summary that still states 999 (`:305-309`). Not changed here (read-only task; the rag test belongs to rag-engineer).
- Notes for `modules/services/MODULE.md` (documentation-engineer): no public API change. Known gap: the query service has no local run mode, and removed claims have no HTTP-level test in the query suites.

MANUAL ACTION REQUIRED: none. The orchestrator copies `step-0b/` to `docs/agent-runs/phase-17/replay/step-0b/`; the links inside its README are relative to that folder.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none

NEXT GATE: orchestrator copies the folder; documentation-engineer uses it for the README query examples and demo script, with the stated limits.
