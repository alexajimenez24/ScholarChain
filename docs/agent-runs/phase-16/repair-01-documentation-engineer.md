HARNESS: claude-code
MODEL: claude-sonnet-5-5 (standard tier; the applied effort is not visible to the agent)

# Phase 16 P2-T7: repair round 1 (documentation-engineer)

## Findings

All edits are in `docs/evaluation.md`.

- **F1: FIXED.** Marked "report only, no saved output": the Phase 15 sbt result
  (1189, 0, 1), the 30 s timeout, exit 143, the unchanged-script rerun (three outputs,
  "0 of 5" to "0 of 6") and the group 1, 2 and 5 identical-rerun claims.
  Also marked the extended script's two identical runs (not listed by the review).
  Added links to the Phase 15 agent report and run log.
  Checked: `grep -rn 1189` over the Phase 15 folder hits only agent-report.md:184 and
  run-log.md:70; the timeout and exit 143 are at run-log.md lines 40, 59 and 69.
  The combined "0 SUCCEEDED of 6" is at e3-tables.md line 537 (section 7.2).
- **F2: FIXED.** The 100k attempt and rerun facts are marked "record only, with no
  retained output", with links to the Phase 08 and 08b reports.
  Added the formula 61 / 60 x 0.1608 = about 0.16 USD (0.1635), from g5-perf.json
  (`atLeastNcuMinutesFromOutsideThatWindow` 61.0, `neptuneNcuHourUsd` 0.1608).
  One precision beyond the review: `run-74832c9d4a53a2b0` has 0 freeze lines, but the
  attempts' ID `run-c4b35c788d05a93c` has one, a Spark run manifest.
  I read it: it records configuration and inputs and no outcome (step-00f: manifest
  only). The document says this.
- **F3: FIXED.** All values check out against the committed result files.
  - Census `supportReferenceIntegrity`: 170744+48000+31932+90812 = 341488.
  - `coauthorEdgeAllChecksRate`: 168566+47279+31667+90144 = 337656, of
    168577+47286+31668+90146 = 337677.
  - For line 298, `supportReferenceBothAuthorsRate` and
    `supportReferenceInWindowRate` hold the same four per-window values.
  - er-metrics.json `byKind.byOutcome`: gold 338/0/4 (accepted, rejected, conflict),
    v1b 48/0/0, 25k 122405/771520/1991, 100k 543851/3928560/22927.
  - `unresolvedAll`: 5, 12, 7370, 65759; `decisions`: 347, 60, 903286, 4561097.
  The "printed only in step-01a" and "not printed as totals" wording is replaced by
  the stated sums. Sums were checked by hand.
- **F4: FIXED.** "(human-reported)" added to the budget-alert and WAITING statements in
  the counter-evidence bullet and the Experiment B bullet. R131 was already marked.
  Also added to the phone termination in the Phase 15 interventions bullet (not listed
  by the review). human-gate.md lines 37 and 44 confirm both are the human's accounts.
  The "That check could not verify ..." bullet already presents them as unverified.
- **F5: FIXED.** The cell now reads "review correction, not raw: 12.1 h; ~5.09"
  ("about" became "~" in that row to keep 90 characters).
  A bullet names correction 8 of the Phase 15 review (checked in its table) and says
  that g5_perf.py hard-codes 0.01, 12.1 and 12.5 (line 237 and the basis string), so
  0.242 and 5.092 depend on hand-written inputs.
- **N1: FIXED.** The 2 SIGTERM warnings are stated as part of the 4 stderr lines.
  Checked in the raw B1 step log: stderr lines 2, 4, 5 and 6; 5 and 6 are the
  warnings; stdout has 9 matching lines.
- **N2: FIXED.** er-metrics.json is cited (`measured.researcher` and `measured.work`,
  `all paths`, `confusion`). I compared the per-kind cells: researcher 151/0/2/0 and
  10/0/3/0, work 71/0/0/4 and 0/0/0/0. All match.
- **N3: FIXED.** R065 shows the recorded disposition "mitigated" (problems.csv).

## Other changes

- The opening statement, the group 6 cutoff and zero-findings sentences and the
  "Review" threat now give the true review state. No re-check outcome is stated.
- New section "Events after the E3 cutoff (not in the counts)": the P2-T5 deviations
  a to d and limits, the P2-T6 findings, reviewer deviations and coverage limits, and
  my P2-T7 deviations. Sources are named as records, without links.
  The run log has 91 lines, so it holds nothing after the E3 line limit.
  The section does not repeat the reviewer's aws-api deprecation notice (a note, not a
  problem event).
- STATUS.md, Part 2 section only: state block, P2-T6 DONE with verdict, P2-T7
  RUNNING; P2-T8 stays TODO and is named next. The next update must close P2-T7.
  The "no Phase 16 review yet" inside the P2-T4 headline is kept: it states what that
  report said at the cutoff.

STATUS: COMPLETE
OWNER: documentation-engineer
WORK ORDER: Phase 16 Part 2, P2-T7: repair F1 to F5 and N1 to N3; true review state;
post-cutoff events section; STATUS.md Part 2 update.

FILES CREATED: this draft in the scratchpad folder.
FILES MODIFIED:
- /home/ajcreator/scholarchain-p16/docs/evaluation.md (1414 lines, SHA-256
  0ef10cd5271808a4badc9bef0230f8114dab1e5bf1b1b43c1b83c34aa7292bfd)
- /home/ajcreator/scholarchain-p16/STATUS.md (Part 2 section only)

COMMANDS RUN (output observed): read-only cat, sed, grep, awk, wc, ls, head, find,
sha256sum, git status and git diff --stat.

TEST RESULTS: none run (no sbt, no Python, as ordered).

VALIDATION RESULTS:
- `timeout 570 sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256`: rc=0
  after the edits.
- evaluation.md: no line over 90 characters (awk, after the last edit); 0 em-dashes;
  no standalone 12-digit run found by grep.
- STATUS.md: no line over 90 characters in lines 1 to 158; 0 em-dashes.
- All relative link targets in evaluation.md exist (`ls`, "links-ok"; run before the
  last two small edits, which added no link).
- Documented commands: I added none.
- Notes: STATUS.md updated from review-report.md. No other notes file changed.

ASSUMPTIONS:
1. Sums of committed result values are traceable once stated (as the review assumes).
2. "Report only, no saved output" means no saved output in the repository.
3. I named the install name `repair-01-documentation-engineer.md` in evaluation.md and
   assumed it goes to docs/agent-runs/phase-16/. `review-report-02.md` does not exist
   yet; both are named as plain text, not links.

RISKS:
- My deviations:
  a. guard-dangerous blocked one chained check (line length, em-dash, file hash) as
     "a command the guard cannot fully parse"; it used `$'...'` quoting. Nothing in it
     ran. I ran the checks as smaller commands without that construct (the em-dash
     check with `grep -cP`). The earlier P2-T5 run hit the same kind of block.
  b. Three `jq` calls failed with exit 127 (not installed); nothing was read.
  c. I used shell cat, sed, grep and awk for some reads where Read would have served.
  d. Searches covered the whole Phase 15 record folder, and I read lines of the
     human-owned gate file (read only).
  e. I read one frozen 100k Spark manifest and listed its folder in the main checkout
     (read only). It holds local absolute paths; none were copied into new files.
  a to d (in the document's wording) and the manifest read are in evaluation.md.
- I applied F1 and F4 each to one line beyond those the review listed.
- I checked only the sources behind F1 to F5 and N1 to N3. The review's coverage
  limits remain open. g5_perf.py was searched, not run.
- Not done: no edit to frozen files, step reports, run-log.md, e3 files or results; no
  E3 count changed; no commit, no AWS call, nothing left running.
- The aws-api MCP server (not used) announces end of development; migration guide:
  https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md

MANUAL ACTION REQUIRED: the orchestrator installs this draft as
docs/agent-runs/phase-16/repair-01-documentation-engineer.md.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: P2-T8, fresh code-reviewer re-check (review-report-02.md).
