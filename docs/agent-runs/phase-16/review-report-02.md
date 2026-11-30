# Phase 16 re-check (P2-T8)

Saved by the orchestrator from the code-reviewer hand-back message (the role has no
Write tool). A freshly spawned agent; not the first reviewer.

HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; applied effort not visible;
.agents/models.json not re-read)

VERDICT: APPROVE. F1-F5 and N1-N3 are all MET. 0 CRITICAL, 0 MAJOR, 0 MINOR, 4 new NITs.
I found no wrong or untraced headline number. E = docs/evaluation.md.

## Per finding

- F1 MET. E:1134-1141 and E:1198-1215 are marked "report only, no saved output", and the
  links resolve. `grep 1189` over phase-15 hits only agent-report.md:184 and
  run-log.md:70; the timeout and 143 are in run-log lines 40, 59, 69. "0 of 6" is at
  e3-tables.md:537.
- F2 MET. E:470-477 matches the Phase 08 and 08b reports and step-00f:32. The freeze has
  the c4b35 manifest and no 74832 line; I read that manifest and it states no outcome.
  61/60 x 0.1608 = 0.16348, with both inputs in g5-perf.json.
- F3 MET. Recomputed in Python from the committed files:
  - Census sums: 341,488/341,488 for all three support-reference values; all checks
    337,656/337,677.
  - Accepted/rejected/conflict: gold 338/0/4, v1b 48/0/0, 25k 122405/771520/1991, 100k
    543851/3928560/22927.
  - unresolvedAll 5, 12, 7370, 65759; decisions 347, 60, 903286, 4561097. Rates agree.
- F4 MET. E:995-997 and E:1085 are marked, as is E:975; E:1087 already was. Phase 15
  human-gate.md:37 and :44 support these.
- F5 MET. E:1335 and E:1339-1342 are right: correction 8 is at Phase 15
  review-report.md:20, and the hand-written inputs are at g5_perf.py:237 and :245.
- N1 MET. The raw NeptuneBulkLoad log has 9 stdout lines and stderr lines 2, 4, 5, 6;
  lines 5 and 6 are the SIGTERM warnings.
- N2 MET. All eight combined cells per kind agree with er-metrics.json.
- N3 MET. R065 is "mitigated" at problems.csv:66.

## Repair, new text and links

- "Events after the E3 cutoff" agrees with step-03 (deviations a-d and limits),
  review-report.md (findings, deviations, coverage) and repair-01 (deviations, limits),
  apart from NIT 4.
- The review-state statements in E (lines 11-16, 842-845, 873-875, 1374-1377) are true.
  In STATUS.md, the P2-T6, T7 and T8 states are true apart from NIT 1.
- All 52 relative link targets in E exist (anchors and STATUS/report links not tested).
  No E line is over 90 characters; no em-dash.

## New findings (carried to the human; no further repair round)

1. NIT, STATUS.md:141, documentation-engineer. "review-report.md gives a verdict for
   each traced number" is false. Failure: a reader assumes every number was verdicted.
   Correct: one overall verdict, findings F1-F5 and N1-N3, and a summary of what was
   verified; coverage was targeted (line 144 says so).
2. NIT, STATUS.md:11, documentation-engineer. In the Part 2 header, "This edit ran on
   claude-haiku-5-5" is stale: the P2-T5 and P2-T7 reports say claude-sonnet-5-5 and
   both edited this section. A reader would attribute those edits to haiku. Say which
   edits each model made.
3. NIT, E:1185-1193, documentation-engineer. The analyze.py rerun (exit 0; `diff -r`
   exit 0) rests on agent-report.md with scratch output, but is not marked "report only,
   no saved output" like its F1 siblings. A reader cannot check that run. The 169 count
   does match: derived/missing.csv has 169 data rows.
4. NIT, E:1315, documentation-engineer. repair-01 deviation e says the agent read the
   100k manifest "and listed its folder" in the main checkout; E mentions only the read.
   Add the listing.

## Commit safety

- Scanned 6,078 lines (all added lines against HEAD plus the 14 untracked files): no
  match for a standalone 12-digit ID (digits next to letters, "." or "-" excluded),
  email, AWS key ID, common token, private key, account ARN, ORCID, or the git user name
  or email.
- Not scanned: secret assignments by variable name (see guard block 2 below), and the
  Phase 15 owner-tag value.
- Changed paths are in owner territory: STATUS.md and E (documentation-engineer);
  docs/agent-runs/phase-16 (orchestrator; step-00g and run-log say it ran the freeze
  append); experiments/phase-16 (experiment-engineer); tests/benchmark (test-engineer).
  The only pycache folder is ignored.

## Extra spot checks

- All 52 links.
- ER per-path precision, recall, F1 and coverage against er-metrics.json (by eye;
  unresolved-rate column not compared; not recomputed from decisions).
- All 16 per-agent first-pass rows against e3-metrics.json: no mismatch.
- 17/61: work_items has 57 rateable and 4 non-rateable rows, and e3-metrics gives 17/57.
  3 rated items have no code review.
- E3 totals, guard categories, finding severities and report statuses against
  e3-metrics.json. 289 RISKS blocks agrees; "22 of 308" was checked only against
  e3-tables.md.
- Derived folder: 22 files, 20 CSV, 2 SVG, 10 header-only. The bad pipeline-cost cells
  exist; missing.csv lists G.
- Labels: 32 labelled plus excluded bq-v1-12, status text right.
- graph-recorded-runs.json values for the two superseded runs; invariant status of the
  two 25k runs.

## Report fields

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 16 Part 2, P2-T8: fresh read-only re-check of the P2-T7 repair and
commit safety.
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: git status, diff, config (read) and ls-files; cat, sed, grep, find, ls,
wc, sha256sum, head, cut; foreground `timeout 60 python3 -I -B -c` readers that wrote
nothing.
TEST RESULTS: none run (no sbt, tests or project scripts).
VALIDATION RESULTS: APPROVE; 4 NITs above. Freeze, at start and end:
`sha256sum --quiet -c` rc=0; first 1314 lines hash
e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6. 1463 lines, list hash
af33f581..., 149 lines added and 0 removed. E hash 0ef10cd5... matches repair-01.
ASSUMPTIONS: Sums of committed values, once stated, count as traced. Human-reported
facts that are marked as such are acceptable.
RISKS:
- Not reviewed: trace coverage is still not exhaustive. Not re-derived: gold CSV, graph
  export, 250-edge trace, most B raw files, Phase 13/14 outputs, analyze/E3/g5 reruns.
  Not read in full: verbatim appendix, E3 citations, resolved ledger, p2t4-own-events.md,
  steps 00f/00g/02/02t/03a, agent-report.md. Not audited: Phase 01-14 hand coding,
  R-class table coverage (relied on the first review), carried Part 1 MINORs, ledger and
  label diffs line by line.
- STATUS.md will change again in P2-T9, and the report files added after this scan are
  unscanned. Rescan before commit. STATUS.md hash at my end: e863b9fc...
- Deviation, guard block 1: a chained `ls`/`find` over the B raw folder hit the 6-second
  scan deadline. Nothing in it ran; I then ran one plain `find`.
- Deviation, guard block 2: my first privacy scan was blocked because its regex spelled
  an AWS secret-key variable name. Nothing in it ran. I reran it with that whole pattern
  removed, not re-spelled.
- Deviation, Python rule: twice I issued two Python calls in one tool batch (the first
  time one was guard-blocked). I cannot tell whether the second pair ran concurrently.
  Neither wrote anything.
- One of my Python readers crashed on phase "08b"; I fixed my inline code and reran it.
  I used shell cat/sed for some reads. I read the 100k manifest in the main checkout and
  grepped the Phase 15 gate file (both read only).
- The aws-api MCP server (unused) says it is reaching end of development. It recommends
  the AWS MCP Server. Migration guide:
  https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md
MANUAL ACTION REQUIRED: the orchestrator saves this as
docs/agent-runs/phase-16/review-report-02.md (E names that file) and carries the 4 NITs
to the human.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: P2-T9 (run log, final STATUS, commit commands), then the human gate.
