HARNESS: claude-code
MODEL: opus, effort high (test-engineer default high tier, `.agents/models.json`)

# Phase 17 task T8: final test run (test-engineer)

STATUS: COMPLETE
OWNER: test-engineer
WORK ORDER: Phase 17 task T8 (prompt.md addendum item 5). Copy the tracked and new unignored files to a fresh directory outside the repository and run `timeout 45m sbt clean check` there once. Record per-project test counts, also as `test-counts.tsv`. Run the agent validation (`validate-agent-files.sh`, `render.sh --check`) and the inert dangerous-command probe. Run `GoldAncestorTest.test_other_paths_allowed` in the clean copy. Change no repository file.

FILES CREATED (all outside the repository; the orchestrator copies them to docs/agent-runs/phase-17/):
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/test-report.md (this report)
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/test-counts.tsv
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/01-sbt-clean-check.txt
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/02-validate-agent-files.txt
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/03-render-check.txt
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/04-guard-dangerous-probe.txt
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/05-gold-ancestor-other-paths-allowed.txt (my invocation error, kept as found; see below)
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/05b-gold-ancestor-other-paths-allowed.txt
- /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/test-t8/06-per-project-mapping.txt
- Helpers outside the outputs: t8-tools/record.sh (the recorder; it writes command, directory, source commit, start and end time, output and exit status) and t8-tools/filelist.z (the copied file list).
- Clean copy: /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/clean-checkout-t8/ (new and empty before the copy; not D1's replay-copy).

FILES MODIFIED: none in the repository.

COMMANDS RUN (each record holds its exit status):
- `git ls-files -co --exclude-standard -z` in the main checkout, then `rsync -a --from0 --files-from` into the new directory: 1197 files. There is no `.env`. `datasets/samples/local/` holds only its tracked `.gitignore` (no data; a clean clone has the same file).
- In the copy: `git init` plus `git add -A` (a throwaway index with no commit), because `validate-agent-files.sh` and `render.sh` read `git ls-files`.
- 01: `source toolchain/env.sh && timeout 45m sbt clean check`. Exit 0, run once, 11:26:20 to 12:12:00 CST (sbt total 2470 s). Command runs over 10 minutes are moved to the background by the harness. I started nothing else and waited for the completion notice.
- 02: `.claude/hooks/validate-agent-files.sh`. Exit 0: "19 roles, 19 Claude agents, 19 Codex agents, 4 MCP servers, 1197 files with one writer".
- 03: `.agents/render.sh --check`. Exit 0: "44 generated files match their sources".
- 04: `PYTHONDONTWRITEBYTECODE=1 timeout 20m python3 -I .claude/hooks/test_guard_dangerous.py`. Exit 0: "Ran 95 tests in 267.527s, OK". This is the inert probe that README step 6 documents. It feeds command strings to the guard and never executes them. The harness moved it to the background after 180 s; I waited.
- 05b: `python3 -I .claude/hooks/test_guard_dangerous.py -v GoldAncestorTest.test_other_paths_allowed` (D1's form) from the copy root. Exit 0, ok.
- `d1-tools/scan-secrets.sh` on test-t8/: 0 matches for twelve-digit IDs, AWS key IDs, private keys, bearer tokens, JWTs and account ARNs.

TEST RESULTS (sbt clean check, clean copy, from the sbt summaries mapped to projects through each project's JUnit XML; record 06):

| project | total | failed | errors | passed | skipped | ignored |
|---|---|---|---|---|---|---|
| core | 133 | 0 | 0 | 133 | 0 | 0 |
| hadoop | 100 | 0 | 0 | 100 | 0 | 0 |
| entityResolution | 119 | 0 | 0 | 119 | 0 | 0 |
| sparkAnalytics | 48 | 0 | 0 | 48 | 0 | 0 |
| storage | 240 | 0 | 0 | 240 | 0 | 1 |
| rag | 179 | 0 | 0 | 179 | 0 | 0 |
| servicesCommon | 31 | 0 | 0 | 31 | 0 | 0 |
| queryService | 43 | 0 | 0 | 43 | 0 | 0 |
| graphService | 18 | 0 | 0 | 18 | 0 | 0 |
| embeddingWorker | 15 | 0 | 0 | 15 | 0 | 0 |
| services (aggregate) | 0 | 0 | 0 | 0 | 0 | 0 |
| contractTests | 0 | 0 | 0 | 0 | 0 | 0 |
| adversarialTests | 263 | 0 | 0 | 106 | 157 | 0 |
| root | 0 | 0 | 0 | 0 | 0 | 0 |

- Sum: 1189 tests, 0 failed, 0 errors, 1032 passed, 157 skipped, 1 suite ignored. markTestRun reported "14 project test runs passed" and touched the copy's own marker.
- The counts match D1's 11 summaries in replay/d1/04 exactly.
- Why 157 are skipped: they are in 7 adversarial rag suites: BenchmarkQuestionSetSuite 35 of 40, BenchmarkWorkflowSuite 68, WorkflowGateSuite 29, WorkflowRepairGateSuite 6, R3 9, R4 8 and D5 2. Each calls munit `assume(BenchmarkRuntime.present / BenchmarkStore.present, "run data absent at ...")`. They need the git-ignored Phase 08 25k Spark run `run-ccf619c509611f06` under `datasets/samples/local/2026-11-24-25k/...`, or `SCHOLARCHAIN_BENCHMARK_RUN_DIR`. A clean checkout does not have that run, so only the structural tests run.
- Why 1 is ignored: storage `AwsIntegrationSuite` sets `munitIgnore` unless the live-AWS opt-in gate is open (its own doc says "NOT RUN in `sbt check`"). JUnit XML counts it as 1 skipped (241).
- contractTests, the services aggregate and root have no test classes (`tests/contracts` holds only `.gitkeep`).
- Hook test (item 4): `GoldAncestorTest.test_other_paths_allowed` PASSED in this /tmp clean copy (record 05b), and the full guard probe passed 95 of 95 (record 04). D1 saw it fail in its /tmp copy, so the failure does not reproduce here. I did not investigate further (owner factory-engineer).
- Record 05 is my own invocation error, not a test result: `python3 -I -m unittest` run from `.claude/hooks` cannot import the module, because `-I` drops the current directory from the import path (ModuleNotFoundError, exit 1). Record 05b reruns the test in the documented form.

VALIDATION RESULTS: These final gate items are now evidenced: "`sbt clean check` succeeds from a clean checkout" (exit 0, 0 failures), the agent validation (both checks exit 0) and the dangerous-command probe (95 of 95). The release manifest's test counts can take test-counts.tsv.

ASSUMPTIONS:
- "Clean checkout" means the copy of the files from `git ls-files -co --exclude-standard`, with a fresh sbt `clean`. Ivy, Coursier and sbt caches in the home directory were reused, so this does not test fresh dependency resolution from the network.
- The TSV `total` follows sbt's summary, so storage is 240 with 1 ignored suite.

RISKS:
- `sbt clean check` took 41 min 10 s against the 45 min timeout. `scholarchain.adversarial.hadoop.MissingFieldSuite` alone took 1148.6 s (12 tests), so a slower machine could hit the timeout.
- sbt warned once that 83.5 % of 7 s went to GC (heap max 1.5 GB). There were no errors.
- 157 data-dependent adversarial tests do not run from a clean checkout, so the benchmark and workflow gate oracles are not proven by this run.
- The GoldAncestor result depends on the environment: it passes here and failed in D1's copy, and the cause is still unknown.
- Not done: dockerLocal, terraform, Python dataset and experiment tests (outside T8's scope).
- State left: clean-checkout-t8/ holds the build outputs (target/) and a throwaway git index. It can be deleted after the orchestrator copies the records.

MANUAL ACTION REQUIRED: none.
BLOCKED-ON OWNER: none.
BLOCKED-ON EVIDENCE: none.
NEXT GATE: The orchestrator copies the outputs to docs/agent-runs/phase-17/ (test-report.md, and the rest under replay/t8/). Next are the release manifest (step 6, scripts owner) and the code-reviewer final review.
