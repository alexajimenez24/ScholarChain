# Phase 16 review (P2-T6): trace check of docs/evaluation.md

Saved by the orchestrator from the code-reviewer hand-back message (the role has no
Write tool).

HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; applied effort not visible;
.agents/models.json not re-read)

VERDICT: REQUEST_CHANGES. 0 CRITICAL, 0 MAJOR, 5 MINOR, 3 NIT. No wrong headline number
found. It is not APPROVE only because the trace rule is not yet met for a few numbers
(F1-F3).
Paths are under the repository root; E = docs/evaluation.md. All repairs go to
documentation-engineer.
Pins: do not edit step-00g/01/02/02t, run-log lines 1-91 or p2t4-own-events.md, because
e3_tables.py would stop. Do not regenerate frozen results (er-metrics.json, the census).

## Findings

F1 MINOR, E:1086-1090 and 1149-1151 (also 1159): numbers that trace only to hand-written
records.
- Phase 15 sbt "1189 passed, 0 failed, 1 ignored": `grep -rn 1189 docs/agent-runs/phase-15`
  hits only agent-report.md:184 and run-log.md:70, with no saved sbt output. The "30 s
  timeout" and "exit 143" come from the same kind of record.
- The unchanged-script rerun ("three outputs differed", "0 of 5" became "0 of 6") rests
  on agent-report.md; P2-T4 sent those outputs to scratch. "0 of 6" itself is in
  e3-tables.md 7.2.
- The group 1/2 and group 5 "identical on rerun" claims rest on step-01a and step-01.
- Impact: a reader cannot recompute them. Repair: mark each "report only, no saved
  output".

F2 MINOR, E:440-444 and 770-771.
- The 100k facts (OOM, 90-minute kill, about 10 h unresponsive, 4 h limit) are quoted
  through step-01a. The heading says "recorded", but I found no computation, and
  run-74832c9d4a53a2b0 is not in the freeze list. Mark them as record-only with no
  retained output.
- "About 0.16 USD" appears only in step-01. g5-perf.json holds 61.0 NCU-minutes and the
  price 0.1608. The value is correct (61/60 x 0.1608 = 0.163). State that formula.

F3 MINOR, E:174-176, 253-254, 298, 311: the values are right, but the stated provenance
is incomplete or wrong.
- 341,488 = census supportReferenceIntegrity summed over windows:
  170744+48000+31932+90812.
- 337,656 = coauthorEdgeAllChecksRate summed: 168566+47279+31667+90144 (of 337,677).
- Run unresolved totals (7,370; 65,759) and decision totals are in er-metrics.json
  (unresolvedAll), so "printed only in step-01a" is too broad.
- Accepted/rejected/conflict totals are RESEARCHER+WORK of er-metrics
  runs.*.byKind.byOutcome. 25k: 108154+14251=122405; 770827+693=771520; 1970+21=1991.
  100k: 487091+56760=543851; 3918324+10236=3928560; 22362+565=22927.
- Repair: cite these sums as the source. These are therefore not report-only numbers.

F4 MINOR, E:950-952 and 1041-1042 (also 1039): human-reported facts are unmarked.
- "sc2 budget alerts did not work" (950) and "left the cluster WAITING" (951, 1041) are
  stated as fact. E:672-676 and human-gate.md lines 37 and 44 show both are
  human-reported and not in raw. R131 at 1042 is marked; the others are not. Add
  "(human-reported)".

F5 MINOR, E:1179 and 1185: the column "Raw or recomputed" gives "12.1 h; about 5.09",
used as "5.09".
- 12.1 h is not raw and not recomputed. It is Phase 15 review correction 8
  (review-report.md:20). g5_perf.py hard-codes 0.01, 12.1 and 12.5, so the 0.242 and
  5.092 in g5-perf.json depend on a hand-written input.
- E:708 and E:720 disclose this; the table contradicts it. Relabel the row "review
  correction, not raw".

N1 NIT, E:654-657: "OutOfMemoryError ... 9 lines in stdout and 4 in stderr", then
"stderr has 2 JVM warnings". The 2 SIGTERM warnings are 2 OF the 4 stderr lines
(stderr.txt lines 5 and 6; lines 2 and 4 are thread exceptions). Say "including".

N2 NIT, E:109-112: the confusion matrix cites only step-01a. er-metrics.json holds the
same counts (measured.*.confusion for combined; I did not compare the per-kind cells key
by key). Cite it.

N3 NIT, E:1034-1035: R065 is shown without its disposition "mitigated" (problems.csv),
and "lets the call proceed" could read as unmitigated. Add it.

Also for the close (not counted): E:11 and E:1220 ("no review had run") must be updated.
Events after the P2-T4 cutoff (step-03 deviations a-d, the guard blocks below) are not
in the E3 register. Keep them in the phase report so every disclosed problem survives.

## Verified

- Freeze: 1463 lines, SHA af33f581...; first 1314 lines hash e1419a02..., equal to
  HEAD's list; numstat 149 added, 0 removed; `sha256sum --quiet -c` rc=0 at start and
  end. 15 appended absolute paths, 9 Spark XML, 852 main-checkout lines in the base.
- Group 1: tables agree with er-tables.md (read by eye); er-metrics.json spot values
  (labels, 13 known errors, 134 comparisons, sensitivity, UNSURE) agree.
- Group 2: window sums, components, cores, orphans, 6248/176992/170744/1203/2501, 26
  comparisons with one mismatch, audit 199/200 and 50/50 with intervals and the
  2002/2003 failure, 48 tests and per-property counts, recorded-run invariants and paths.
  Hadoop 6, 589, 84845, 5 are in the frozen main-checkout summary.
- Groups 3 and 4: every metric is MISSING DATA; I saw no substitute; relevance labels
  are marked unused.
- Group 5: B only. Durations, instance times, brackets, counters, error lines and cost
  agree with g5-perf.json/g5-tables.md; arithmetic 2.674+2.1764+0.242=5.092. I rechecked
  raw ncuMax (125 good A1 samples at 1.0) and the stderr lines.
- g5_perf.py (read, not run) computes what it claims, apart from the hard-coded endpoint
  inputs (F5). The time-zone claim matches common.py:181-185 and 217-228, and
  pipeline_watch.py:136-138 and 188-189. It is correctly marked unconfirmed against AWS.
  The "at least 61" bound assumes the configured maximum of 8 NCU. Report, script and
  result hashes match step-01.
- e3_tables.py: diff read, not run. Independent ledger counts match: BLOCKED 13; blocks
  62 (53 rows, categories, 9 in Phase 16); interventions 90; prevented 22; ownership 12;
  problems 192 (112/53/27); findings 292 rows, 276 unique (12/53/171/40), Phase 15 = 14;
  owner table top three; rounds 35/15; BLOCKED causes. First-pass, 7.1-7.3 and
  report-status values agree with e3-tables.md and e3-metrics.json. All 135 Phase 15/16
  anchors (ledgers with file and anchor columns) exist; 14 sampled rows were shown beside
  their source lines and I saw no contradiction.
- Class tables: R001-R192 each appear exactly once. I compared class labels with
  problems.csv rows and found no dropped or hidden problem. A few groupings are loose
  (R096, R108 follow a broad or inherited theme).
- Commit safety: ledgers have rows added only. Label changes are status strings, one
  sheet heading and new status tests; I saw no label, question or exclusion change in the
  diff. run-log is append-only. I found no ownership breach in the changed paths. Scan of
  added diff lines and all 12 untracked files: no 12-digit ID, email, key or token
  pattern, account ARN, Phase 15 owner-tag value or git user name. __pycache__ is
  ignored. Output hashes match agent-report.md and step-03.

## Report fields

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 16 Part 2, P2-T6: read-only trace check of docs/evaluation.md and
commit safety of the uncommitted diff.
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: git status, diff, show and ls-files; the four freeze commands; cat, sed,
grep, ls, wc, sha256sum, head, tail and cut; foreground
`timeout ... python3 -I -B -c` readers, one at a time, writing nothing.
TEST RESULTS: none run. No sbt, no label unit test, and no e3_tables.py, g5_perf.py or
analyze.py run.
VALIDATION RESULTS: REQUEST_CHANGES; findings F1-F5 and N1-N3 above.
ASSUMPTIONS: Sums of values in a committed result file count as traceable once the sum
is stated. Human-reported figures that are marked as such are acceptable.

RISKS (including what was NOT CHECKED):
- Trace coverage is not exhaustive. Many group 2 and 6 values were matched to result
  files or by eye, not one by one. er-tables.md per-path rows and intervals were not
  recomputed from decisions.
- Raw not re-derived: gold CSV, graph export, the 250-edge trace, most B raw files (I
  trusted g5-perf.json plus code reading), Phase 13 and 14 outputs, and the analyze.py
  rerun.
- Not read: e3-risks-verbatim.md content, e3-citations.json, e3-ledger-resolved.csv,
  p2t4-own-events.md, step-00f, 00g, 02, 02t and 03a, most of STATUS.md and its diff,
  and the extend-freeze.sh run (script read only). Phase 01-14 hand coding was not
  audited. Markdown links were not retested. The 5 carried Part 1 MINORs, the 17/61
  figure's inputs and 22 of 308 were checked at most against E3 outputs.
- STATUS.md changed during this review (146 added lines at my start, 151 later; 0
  removed), presumably the parallel status update. Recheck it before commit.
- My deviations: guard-dangerous blocked 2 of my chained commands (6 s scan deadline),
  and nothing in either ran. (1) sed/grep over experiments/lib and infra: I then read the
  two code files with Read and ran a narrower grep on metrics.py and pipeline_watch.py;
  the infra max-NCU grep was dropped. (2) python, ls and greps over phase-15 including
  the gate file: I then ran the Python reader, `grep -rn 1189` over the phase-15 folder
  (it reads the gate file too) and ls as separate commands, and read the gate file with
  Read. These were simpler separate commands, not obfuscated, but disclosed. I also used
  shell cat and sed for some reads where Read would have served.
- Note: the aws-api MCP server (not used) announces end of development; migration guide
  https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md

MANUAL ACTION REQUIRED: the orchestrator saves this as
docs/agent-runs/phase-16/review-report.md.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: P2-T7, one repair round by documentation-engineer (F1-F5, N1-N3), then the
fresh re-check (P2-T8).
