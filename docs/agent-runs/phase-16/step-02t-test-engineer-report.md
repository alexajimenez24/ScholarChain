HARNESS: claude-code
MODEL: claude-opus-5-5 (Opus), high tier (test-engineer default: Claude Code `opus`, effort high, per `.agents/models.json`)

STATUS: COMPLETE
OWNER: test-engineer
WORK ORDER: Phase 16 Part 2, task P2-T2: keep relevance labels v1 as an artifact and mark them "not human-reviewed; unused, because no retrieval output exists" in the JSON, the review sheet and the generator, reproducibly; change no label, exclusion or question; extend test_relevance_labels_v1.py to assert the status and run it once. (An earlier sonnet run was stopped by the orchestrator before it changed anything; this run started fresh.)

FILES CREATED:
- /tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/step-02t-test-engineer-report.md (this draft)
- Scratchpad only, not in the repository: p2t2-regen.json and p2t2-regen.md in the same scratchpad folder (the reproducibility copies)

FILES MODIFIED:
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance_labels_v1.py (sha256 95789032387805f9533d3dcf2bf93fccb3b14ffef7a9fbd04bf800ca425449fb). Four text edits, no logic change:
  - the docstring status line now reads "not human-reviewed; unused, because no retrieval output exists" and says the labels are kept as an artifact that no metric uses;
  - `STATUS = "not human-reviewed; unused, because no retrieval output exists"`;
  - sheet status line: "Status: **<status>**. The labels are kept as an artifact; no metric uses them." (it said "Do not use these labels before the human review.");
  - sheet heading "What the reviewer decides" is now "Decision points, if the labels are ever reviewed".
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance-labels-v1.json (regenerated; sha256 ed4da8423c3a5b901094253a2c97431a6d8a81fd318aba352403b9f45b3e51ca)
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance-labels-v1-review.md (regenerated; sha256 bf73b726e620f17cc930156e632084a4e88a7859abd715f068c3469f5f895908)
- /home/ajcreator/scholarchain-p16/tests/benchmark/test_relevance_labels_v1.py (sha256 799e06147601b755f4e6042e578f6878d086e750b2abedf9d220d1df199fabb7): new class `Status` with 4 tests; the docstring now says that this class reads the two committed outputs.
- Not touched: questions_v1.py (frozen; `git diff --quiet` is clean), the freeze list, docs/agent-runs/**, datasets/gold/, any src/main file, any retrieval output.

COMMANDS RUN (all from /home/ajcreator/scholarchain-p16; I saw the output of each):
- `timeout 600 python3 -I -B tests/benchmark/relevance_labels_v1.py tests/adversarial/resources/benchmark/questions-v1.json docs/agent-runs/phase-16/frozen-raw.sha256 $B/spark/snapshot=2026-11-24/run_id=run-ccf619c509611f06 $B/run-manifests/run-ccf619c509611f06.json tests/benchmark/relevance-labels-v1.json tests/benchmark/relevance-labels-v1-review.md`, with B=/home/ajcreator/scholarchain/datasets/samples/local/2026-11-24-25k/spark-out (read only). Output: "relevance-labels-v1: 32 questions labelled, 1 excluded (bq-v1-12); 18 inputs checked against the freeze list", exit 0. This checks the inputs against the current freeze list, which now has 1463 lines.
- `git diff --stat -- tests/benchmark` and `git diff -U0` of the two outputs against HEAD (below).
- `timeout 120 python3 -I -B -m unittest discover -s tests/benchmark -p 'test_relevance_labels_v1.py' -v`: Ran 19 tests, OK, exit 0. Run once.
- The same generator command a second time, writing to the scratchpad (p2t2-regen.json, p2t2-regen.md), then `cmp` of each against the committed-path files: IDENTICAL. The same command also ran `git diff --quiet -- tests/benchmark/questions_v1.py` (clean), `sha256sum` and a grep for the old status text.
- `grep -rIl -i ready-for-human-review` over the repository (excluding .git and target).

TEST RESULTS:
- test_relevance_labels_v1.py: 19 passed, 0 failed (DeriveLabels 10, MatchSummary 3, Freeze 2, Status 4).
- New Status tests:
  - test_generator_status_is_exact: `rl.STATUS` equals the exact string, and the generator source has no "ready-for-human-review" or "awaiting (human) review" text.
  - test_json_artifact_carries_the_status_and_is_not_for_use: the committed JSON has `status` equal to the exact string, `useBeforeHumanReview` false and version relevance-labels-v1, and none of the old marks.
  - test_review_sheet_carries_the_status: line 3 of the committed sheet holds "Status: **<exact string>**.", and the sheet has none of the old marks.
  - test_sheet_renderer_writes_the_status_from_the_result: `review_sheet()` on a minimal synthetic result writes the status line.
- No failing test, so nothing goes to the fairness loop.

VALIDATION RESULTS:
- Labels, exclusions and questions are unchanged. This is the complete diff of the outputs against HEAD:
  - relevance-labels-v1.json, 1 line (2768): `"status": "READY-FOR-HUMAN-REVIEW",` became `"status": "not human-reviewed; unused, because no retrieval output exists",`. Nothing else in the JSON changed: labels, documents, excluded (bq-v1-12), summary, provenance and semantics are byte-identical.
  - relevance-labels-v1-review.md, 2 lines: the status line on line 3 and the decision-points heading on line 13. Every per-question table, the excluded section and the counts are byte-identical.
  - The generator's diff stat is 5 lines changed, all of them text (docstring, STATUS constant, two sheet strings). No function body that derives or matches labels was edited.
- Reproducibility: a fresh regeneration is byte-identical to the files in tests/benchmark (cmp).
- Protected now: the exact status string in the generator, the JSON and the sheet, and the absence of the READY-FOR-HUMAN-REVIEW and "awaiting review" marks in all three. A later edit by hand or a drift in the generator turns the Status tests red.

ASSUMPTIONS (choices made with the human away):
1. `useBeforeHumanReview: false` stays in the JSON. It is a use flag, not status text, it is still true, and dropping it would change the JSON beyond the status. The test asserts it.
2. The sheet heading "What the reviewer decides" was reworded to "Decision points, if the labels are ever reviewed", because as written it implied a pending review. The five decision points and the per-question "Review: [ ] accept" boxes are kept unchanged, so a future review can still use the sheet. The work order's "no rating sheet" applies to answer rating, not to this label sheet. The orchestrator can overrule this and ask for the heading back.
3. The title "Retrieval relevance labels v1: human review sheet" and the file name are kept, because the file name is fixed by the work order and the title names the document type, not a status.
4. The status text gives no reason beyond the one in the work order (for example, it does not name experiment G), so the generator states no fact I have not verified.

RISKS:
- Other files still carry READY-FOR-HUMAN-REVIEW for these labels, outside my territory: STATUS.md (documentation-engineer), and docs/agent-runs/phase-16/prompt.md, run-log.md and step-00t-test-engineer-report.md (orchestrator; the step-00t report is a historical record and should stay as is). The orchestrator decides whether documentation-engineer updates STATUS.md.
- The sha256 values that the step-00t report gives for the three label files no longer match. That report is historical; the new values are above.
- `sbt check` was not run: the work order asks for one unit-test run, and no sbt source or build file changed (as of the T2 report, only BenchmarkQuestionSetSuite names tests/benchmark, and only for questions_v1.py, which is unchanged).
- The Status tests read the committed outputs, so the suite is no longer purely synthetic. The docstring says so.
- State left: 4 modified, uncommitted files under tests/benchmark/; no __pycache__ (every run used -B); scratchpad copies p2t2-regen.json and p2t2-regen.md.

MANUAL ACTION REQUIRED: none for this task (the human commits it with the rest of Part 2).
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: code-reviewer trace check of Part 2; documentation-engineer may align the STATUS.md wording for the labels.
