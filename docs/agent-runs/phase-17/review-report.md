# Phase 17 final review (narrowed scope)

<!-- code-reviewer has no Write tool. The orchestrator saved its hand-back by retyping
it; the harness's neutralizing note is left out. The harness flagged the hand-back for a
"settings-json" pattern: the only such text is finding 8's list of unhashed files. -->

HARNESS: claude-code
MODEL: claude-opus-5-5 (opus, high, the ratified code-reviewer tier)

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 17 final read-only review, narrowed scope (items 1-5 and the Final
gate table)
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: date; git status/diff (stat, infra/README.md, MODULE.md);
`scripts/release-manifest.sh --check` (exit 0, "OK: 73 release artifacts match", commit
placeholder); grep/stat/python3 -I reads of the manifest, the gate APPROVED-PLAN-SHA256
lines, the replay records, the experiment B Spark summary, the phase-16 results and the
phase-08/14/15/16 evidence; a secrets, account-ID and size scan of
`git ls-files -co --exclude-standard`; stat of project/target in the D1 replay copy.
Three greps were blocked by guard-dangerous: two because they named human-gate.md in a
pipeline with awk or a 2>/dev/null redirect, one because of a forbidden literal. I reran
each in a non-writing form and did not work around any block.
TEST RESULTS: no sbt or test run (by work order); sbt status is from test-report.md.
VALIDATION RESULTS: APPROVE WITH NOTES. No CRITICAL or MAJOR findings; 7 MINOR, 1 NIT.
Ownership is clean: every changed file is in its author's territory and nothing in
list A changed.
ASSUMPTIONS: "release artifact" means the files the commit pins plus the deployables.
The orchestrator ran T10 attempt 1 and is not a reviewer.
RISKS (not reviewed): STATUS.md (only grep hits), docs/api.md, docs/data-lineage.md,
docs/service-limits.md, docs/architecture.md and docs/evaluation.md diffs beyond greps;
the full body of INC-001 after line 38; the README build/test/Terraform sections (lines
95-348, 407-498); the facts in the threat-model; the correctness of release_manifest.py
beyond check(); application code, Terraform and hooks other than item 5.
MANUAL ACTION REQUIRED: after the repair round, infra-engineer regenerates the manifest
(it hashes README, docs, the report and test-report.md) and `--check` is rerun. The
human fills in the commit SHA, report link and video link.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: repair round (documentation-engineer, infra-engineer), then a fresh re-check
(review-report-02.md).

## Findings

1. MINOR, owner factory-engineer. The guard test is not hermetic.
   `.claude/hooks/test_guard_dangerous.py:805` expects
   `find . -type d -name target -exec rm -rf {} +` to be blocked (2). The guard decides
   by walking the live `project/` tree for names (`build_names`,
   guard-dangerous.sh:1449-1456, used by `find_reaches_gold` at :1490-1497 through
   :1475). So `target` matches only if project/target already exists.
   Evidence: in the D1 copy, project/target was created at 10:09:34 (stat), after record
   03 (09:46) and 03b (10:06:09-10:06:19). The T8 copy and the main checkout had
   already run sbt, so the test passed there. Every fresh clone fails this one case
   until sbt runs.
   Safety: the guard cannot wrongly allow deletion of an existing protected path,
   because `find -name` matches only names that exist, and real inputs
   (build.properties, *.sbt, Versions.scala) are in the set. The only gap is a
   check-then-run race where sbt creates project/target at the same moment, and
   project/target is a build output sbt regenerates. Not critical.
   Repair brief: build the fixture inside the test (a temp root with project/target), or
   make the expectation conditional. test_guard_dangerous.py (95) and the routing suite
   must stay green.
2. MINOR, owner documentation-engineer. The guard test failure is described wrongly.
   README.md:834-835 says to "Run it in the clone itself" because it "passes in the main
   checkout". README.md:956-962 says "depends on where the repository lives; the cause
   was not established". The same claim is in final-report.md:657-659,
   threat-model.md:158-162, runbook.md:99-101 and STATUS.md:50,103.
   It passed in a second /tmp copy (t8/05b) and fails in any fresh clone before sbt runs
   (finding 1). So the grader exercise (README.md:858-861, step 1 compared with record
   03) will show 94 of 95. State the cause, and tell the grader to run sbt or
   scripts/check.sh first, or to expect that one failure.
3. MINOR, owner documentation-engineer. Stale statement: final-report.md:436 says "The
   only recorded clean-checkout pass is from Phase 13", which contradicts
   final-report.md:13-14 (the T8 sbt clean check, exit 0). demo-script.md:129-130 still
   calls T8 "a later task"; it should point to test-report.md and replay/t8/01.
4. MINOR, owner documentation-engineer. The 157 skipped tests are not explained
   (final-report.md:14 and the README test sections). test-report.md:56: they are the 7
   adversarial rag benchmark and workflow-gate suites, which `assume` the git-ignored
   25k run, so a clean checkout runs only the structural tests. Say this next to
   "0 failed".
5. MINOR, owner documentation-engineer. The documents disagree on which phases ran the
   orchestrator on Sonnet. final-report.md:563 says "11, 12, 13, 15 and 16" (omits 14);
   README.md:564 says "at least 11, 13, 14, 15 and 16" (omits 12). The gate notes and
   run logs show all of 11 to 16.
6. MINOR, owner documentation-engineer. README.md:536 calls about $5.09 "experiment B".
   final-report.md:591-599 and evaluation.md:760 say it is the sc2 sum, covering more
   than B, with a doubtful Neptune window. Align the README.
7. MINOR, owner documentation-engineer. Claims without saved evidence: README.md:942-944
   and replay/d1/README.md:34 give "0 of 116 invariants" plus "81 researchers, 78
   coauthor edges, 29 components". Record 19 shows only "0 invariant failures". The
   run-5ae05a040a8c327f summary JSON that holds these numbers (I confirmed them there)
   is only in the ephemeral agent scratchpad. Save it under replay/d1 or cite only what
   record 19 shows.
8. MINOR, owner infra-engineer. Gaps in the manifest:
   - no SHA-256 for the job JARs from `sbt packageJobs` (d1/20), the deployable
     artifacts;
   - no checksum for the safety floor (.claude/settings.json, .claude/hooks/*,
     .agents/roles/*) or the Terraform sources (only lock files and environment JSONs
     are hashed);
   - `check()` (release_manifest.py:506-535) verifies only the artifact list, not
     tests.source_sha256 or the other sections.
   The release commit SHA, once filled in, pins the sources, hence MINOR.
9. NIT, owner infra-engineer and orchestrator. The manifest hashes files that the repair
   round will edit, so regenerate it and rerun `--check` before review-report-02.

Verified fine: D3 has all 25 section titles in spec order, technology rationale, the
cost table with $22.25, four-way provenance matching every gate's "Manual changes"
section, and no contribution table. The README has identity, placeholders, a 19-entry
agent catalog with "Use the ... agent to" lines (tool fences spot-checked: 4 of 4
match), the 11-step subsection, the no-cloud exercise, and environment variables listed
by name only. The demo script maps all 22 items. INC-001 has the required fields.
Nothing claims a deployed query, S3 Vectors data, an LLM or embedding call, or DynamoDB
metrics. The query examples say "not observed output". Item 4: no secret, .env, tfstate
or tfvars is tracked, nothing is over 5 MB (largest 385 KB,
experiments/phase-16/results/e3-risks-verbatim.md). The only 12-digit numbers are
placeholders (111122223333, 123456789012, 000000000000) or hash and byte fragments.
Credential-like hits are pre-existing test fixtures or pattern lists (pre-commit,
TransportFailureSuite, LoaderTransportSuite, Credentials.scala); I did not read them.
The 15 manifest plan SHA-256s exactly match the unique gate APPROVED-PLAN-SHA256 lines.
Test counts equal test-counts.tsv (sums 1189/1032/157, 1 ignored).

## Trace

| # | Claim | Document:line | Evidence | Result |
|---|---|---|---|---|
| 1 | $22.25 both accounts | final-report:29,577; README:91 | phase-17/run-log.md:57 | MATCH |
| 2 | 1189/1032/0 failed/157/1 ignored | final-report:14 | replay/t8/test-counts.tsv, 01-sbt-clean-check.txt | MATCH |
| 3 | 100k edges 2,201,040, nodes 392,350 | final-report:265 | B run-72330a1a8e651ef2-summary.json rows | MATCH |
| 4 | 686,337 coauthor edges, 271,619 researchers, 1950-2026 | README:64 | same file, report.windows[0] | MATCH |
| 5 | B run ID run-20261129t161529z-383004d | final-report:466; README:61 | manifest and summary paths | MATCH |
| 6 | Spark 100k 4,068 s | final-report:264 | phase-16/results/g5-tables.md:12 (4068.417) | MATCH |
| 7 | ER on EMR 828 s; Hadoop 626 s | final-report:205,232 | g5-tables.md:10-11 | MATCH |
| 8 | EMR 3 to 4 at 10:29:35, back at 11:58:58, about 77 s | final-report:467-469 | g5-tables.md:23,46 | MATCH |
| 9 | ER P 0.938 [0.889, 0.966], R 0.987, F1 0.962; work 1.000/0.947/0.973 | final-report:225-226 | er-tables.md:9,14 | MATCH |
| 10 | 25k run-ccf619c509611f06, 114 invariants, 0 nonzero | final-report:263 | graph-recorded-runs.json:347+ | MATCH |
| 11 | Hadoop 100k 570 s, 154,246 works, 545,366 mentions, 980,859 pairs | final-report:201-202 | phase-08/step-S2 report:12,39,52 | MATCH |
| 12 | 25k Hadoop 187 s; OpenAlex 12,433 | final-report:91,202 | phase-08 gate:34-35 | MATCH |
| 13 | OpenAlex 50,000 of 90,285; Crossref 4,516 | final-report:87-90; README:77 | phase-08 gate:27 | MATCH |
| 14 | Two enrichment sources, ORCID empty | README:66-76 | b-hadoop manifest, step-S2b (cited) | MATCH (link not opened) |
| 15 | Neptune 25k 8,149,564 records, 0 duplicates, about 57 min | final-report:301; README:59 | phase-14 gate:52 | MATCH |
| 16 | $2.31 and $13.43; $16.11 | final-report:582-593 | phase-14 gate:5,66; phase-15 gate:44 | MATCH |
| 17 | sc2 about $5.09, EMR $2.67, Neptune $2.18 | final-report:588-591 | evaluation.md:760; phase-16 gate:12,20 | MATCH |
| 18 | ER decisions 4,561,097 (100k) | final-report:231 | phase-08/step-S3 report:26 | MATCH |
| 19 | step 0b 29/29 and 35/35 | README:364 | replay/step-0b/01:26, 02:93 | MATCH |
| 20 | Local runs run-789d..., run-f7fc... (347 decisions), run-5ae0... SUCCEEDED | README:937-942 | replay/d1/17, 18, 19 | MATCH |
| 21 | "0 of 116 invariants", 81/78/29 | README:943-944 | not in saved repository evidence (scratchpad only) | NOT FOUND (finding 7) |

## Final gate (prompt.md:29-38)

| Item | Status | Basis |
|---|---|---|
| sbt clean check from a clean checkout | MET | T8 exit 0, 0 failed; 157 data-absent skips (finding 4) |
| Terraform validates; archived plan matches the documented final state | PARTLY | d1/05-06 fmt, validate and 23 tests pass; the final state "removed" cites the plan SHA-256s; temp has no after-cleanup inventory |
| README commands replayed | PARTLY | dockerLocal exit 1; per-project tests and toolchain/install.sh not replayed; check.sh exit 1 for a replay-environment reason; cloud commands not rerun, by rule |
| Bounded pipeline can be rerun | MET | local sample (d1/17-19), as the human addendum defines it; cloud not rerun |
| Query and evidence examples work | NOT MET | no deployed or local query; test assertions only, stated honestly |
| Final reviewer returns APPROVE | PARTLY | this review: APPROVE WITH NOTES; re-check pending |
| Cleanup rehearsed safely | MET | Phase 13 dry run; Phase 14/15 teardowns; sc2 after-checks saved |
| Release manifest complete | PARTLY | commit SHA placeholder by design; no release-tree image digests because dockerLocal failed; finding 8; regenerate after repairs |

VERDICT: APPROVE WITH NOTES. Findings 2 to 7 go to documentation-engineer, 8 and 9 to
infra-engineer, and 1 to factory-engineer (not critical; can be carried).
