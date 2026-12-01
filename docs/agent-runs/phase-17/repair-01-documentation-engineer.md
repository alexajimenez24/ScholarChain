HARNESS: claude-code
MODEL: claude-sonnet-5-5 (sonnet, as the work order set)

# Phase 17 repair 1a, documentation findings 2 to 7

Line numbers are approximate to within a few lines (read after the edits).

- F2 FIXED. README.md:844 (step 6), README.md:873 (exercise step 1),
  README.md:972-984 (replay record cause); docs/threat-model.md:161-167;
  docs/runbook.md:99-104; docs/demo-script.md:35 (a further copy);
  reports/final-report.md:671-675; STATUS.md:50 and the T8 entry.
  Checked in source: `test_guard_dangerous.py` expects 2 for the command, and
  `build_names` in `guard-dangerous.sh` walks the live PROT trees.
  The docs say the names also come from `~/.sbt` and `~/.ivy2`.
  The 10:09:34 `project/target` time is the reviewer's evidence; I did not recheck it.
- F3 FIXED. reports/final-report.md:444-448; docs/demo-script.md, section 7 end.
  `docs/evaluation.md` group 7 is the Phase 16 record about Phases 13 to 16, unchanged.
- F4 FIXED. README.md:286 and :933; reports/final-report.md:16;
  docs/threat-model.md:18; docs/demo-script.md, section 7.
- F5 FIXED. README.md:572; reports/final-report.md:574 (Phases 11 to 16, plus the
  Phase 17 deviation). A grep of the six phases' gate notes and run logs showed a
  Sonnet orchestrator in each.
- F6 FIXED. README.md:541.
- F7 FIXED, pending the orchestrator's copy. The summary was found and copied unchanged
  (`cmp` same) to
  /tmp/claude-1000/-home-ajcreator-scholarchain/f94c9acf-81b1-4d99-88e3-d476a51595ac/scratchpad/repair-01-files/20b-local-run-spark-summary.json
  SHA-256 bc6cd85769e8d744e65903a628017010ffebb1d6e3dc80974a97af08fa7662ad.
  It shows SUCCEEDED, 116 invariants checked, 0 failures, and window 1950-2026 with
  81 researchers, 78 edges, 29 components.
  Scan: 0 matches for 12-digit IDs, AWS key IDs, ARNs, private keys and JWTs; no
  "secret", "token", "password" or "bearer".
  Linked at README.md:960 and docs/demo-script.md:180.
- Later facts: reports/final-report.md:22-24 and section 21 (:671-683).
  The D1 cut-off was already there. docs/deliverables.md (D18 and the review lines)
  and the STATUS.md "Phase 17" section are updated.
  The failed first review attempt and narrowed scope come from the run log and work order.

FILES CREATED: this report; the summary copy above.
FILES MODIFIED: README.md, STATUS.md, reports/final-report.md, docs/threat-model.md,
docs/runbook.md, docs/demo-script.md, docs/deliverables.md.

STATUS: COMPLETE
OWNER: documentation-engineer
WORK ORDER: Phase 17 repair round, documentation part (findings 2 to 7)
COMMANDS RUN: date, grep, sed, find, cmp, sha256sum, git diff --check, git status,
a `python3 -I` line-length and em-dash check. No sbt, Terraform, AWS or commit.
TEST RESULTS: none run (by work order).
VALIDATION RESULTS: `git diff --check` exit 0 (tracked files only).
Present: test-report.md, review-report.md, replay/t8 records 01, 04 and 05b.
Absent as expected: replay/d1/20b-local-run-spark-summary.json and review-report-02.md.
Other new links were not machine-checked.
I added no new documented command that needed replay; the "sbt first" advice rests on
the T8 and reviewer evidence, not on a replay by me.
Line check: the one long prose line I introduced in final-report.md was wrapped;
the other lines it reported are link, heading or STATUS lines I did not rewrite.
ASSUMPTIONS: the 157-skip explanation applies to the D1 record 04 run as well, since
test-report.md says its counts match D1's summaries.
RISKS: the manifest's "73 artifacts" statements stay as T9 recorded them; recheck them
after infra-engineer regenerates the manifest.
Finding 1 is not repaired. The `deployment-iam/main.tf` comment is carried.
The re-check result is stated nowhere.
MANUAL ACTION REQUIRED (orchestrator):
1. Copy the summary to
   /home/ajcreator/scholarchain/docs/agent-runs/phase-17/replay/d1/20b-local-run-spark-summary.json
   before the manifest is regenerated and before the re-check.
2. In replay/d1/README.md, add a row for 20b: unchanged copy of the
   `run-5ae05a040a8c327f` summary JSON written by the record 19 run in the replay copy
   (evidence for 0 of 116 invariants and 81/78/29), with the SHA-256 above, copied
   during the repair round (not a command record). Record 19's row can point to it.
   Its hook-failure text, if it states an unknown cause, can point to review finding 1.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: infra-engineer regenerates the manifest and reruns `--check`; then the fresh
re-check (review-report-02.md).
