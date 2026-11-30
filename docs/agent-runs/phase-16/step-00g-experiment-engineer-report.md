HARNESS: claude-code
MODEL: sonnet, effort medium (standard tier in `.agents/models.json`); the session reports `claude-sonnet-5-5`; the applied effort is not visible to the agent

# Phase 16 Part 2, task P2-T1: freeze extension

STATUS: COMPLETE (draft ready; the append is the orchestrator's step and has not been run)
OWNER: experiment-engineer
WORK ORDER: P2-T1. Add the Phase 15 raw inputs and the other files Part 2 counts from or runs to the freeze, by appending only, before anything is computed from them.

FILES CREATED:
- /home/ajcreator/scholarchain-p16/experiments/phase-16/extend-freeze.sh (selects and hashes the appended lines only)
- /tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/frozen-raw.append.sha256 (149 lines to append)
- /tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/frozen-raw.combined.sha256 (scratch copy of old plus new, 1463 lines)
- this report; also append.rerun in the same scratchpad folder
FILES MODIFIED: none. `docs/agent-runs/phase-16/frozen-raw.sha256` is unchanged (1314 lines). `freeze-raw.sh` is unchanged and was not rerun.

## Append command (orchestrator, once, from the repo root)

```bash
cat /tmp/claude-1000/-home-ajcreator-scholarchain-p16/95c962f3-6d56-4e73-b2cf-fafe81e7e7cc/scratchpad/frozen-raw.append.sha256 >> docs/agent-runs/phase-16/frozen-raw.sha256
```

Then check:
- `timeout 570 sha256sum --quiet -c docs/agent-runs/phase-16/frozen-raw.sha256` exits 0.
- `sha256sum docs/agent-runs/phase-16/frozen-raw.sha256` gives `af33f5813cb787a4f334f5d730def0e4176652fbcbec85c16bb22bb77a00fd9d`.
- `head -n1314 docs/agent-runs/phase-16/frozen-raw.sha256 | sha256sum` gives `e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6`.
- `git diff b5d9eea -- docs/agent-runs/phase-16/frozen-raw.sha256` shows added lines only.

SHA-256 of the appendix: `64ecef18049fc7c6d366a49a8e4ef0299a439ab2489569504c857a1b9e55b0bf`.

COMMANDS RUN (from the worktree root, output observed):
- Read-only inspection (`cat`, `grep`, `sed`, `ls`, `find`, `git ls-files`, `git status`, `git diff --stat`, `git log`, `cmp`, `diff -rq`, short `python3 -I` readers). The main checkout was only read.
- In each of the two B run folders, `sha256sum -c SHA256SUMS`: exit 0, with no unlisted file.
- `bash -n experiments/phase-16/extend-freeze.sh`: ok. The script run with `TMPDIR` set to the scratchpad: exit 0.
- `timeout 570 sha256sum --quiet -c <scratchpad>/frozen-raw.combined.sha256`: exit 0.
- The script rerun with the combined list as its input: exit 0, output identical (`cmp`).
- `spark_test_summary.main()` imported under `python3 -I -B` with `write_json` replaced, so nothing was written: its result from the nine XML files equals the committed `spark-known-graph-tests.json`.

TEST RESULTS: no sbt run and no unit test run.

VALIDATION RESULTS:
- No experiment was run and no Phase 16 metric computed. `analyze.py` and `e3_tables.py` were not run. Manifest, scale events, latency, throughput, errors: not applicable. Cost: $0.
- Counts: 1314 old + 149 appended = 1463 lines. Duplicate paths: 0. Malformed appended lines: 0. First 1314 lines hash to `e1419a02...2a6`.
- The 149: 134 tracked (repo-relative) and 15 git-ignored (absolute).

| Appended group | Lines |
|---|---|
| `experiments/b-emr-burst/raw/` (8 in exp-20261129t161731z, 31 in exp-20261130t041558z, SHA256SUMS included) | 39 |
| B `manifest.json`, `config.json`, `run.sh` | 3 |
| `experiments/derived/` | 22 |
| `docs/agent-runs/phase-15/` (all files, human gate included) | 23 |
| `experiments/analysis/` | 2 |
| `experiments/lib/` | 11 |
| A, C, D, E, F, G (3 files each), `experiments/README.md`, `aws-api-calls.md` | 20 |
| Phase 16 `prompt.md` and the reports step-00f, 00t, 01a, 03a | 5 |
| Part 1 results of groups 1 and 2 | 9 |
| Main checkout `target/pipeline-evidence/run-20261129t161529z-383004d/` | 4 |
| Main checkout `target/package/383004d.../` (manifest, SHA256SUMS) | 2 |
| Worktree `modules/spark/target/test-reports/TEST-*.xml` | 9 |

- B raw SHA256SUMS: 7 of 7 and 30 of 30 files OK; each list names exactly the files in its folder.
- The committed B raw runs equal their sources under the main checkout's `target/experiments/b-emr-burst/` (`diff -rq`: the only difference is the added SHA256SUMS). Those sources are therefore not listed again.
- The checked tracked Phase 15, B and derived files, and all other appended tracked files outside the Phase 16 paths, do not differ from the main checkout.

## Did Part 1 count from an unfrozen file?

Checked by reading the input code of the Part 1 scripts, `e3-citations.json` and the report passages that name unfrozen paths. This was not a line-by-line audit of every number in the two E1 and E3 reports.
- **Added:** the nine sbt JUnit XML files. `spark_test_summary.py` counted 48 of 48 tests from them.
- **Not added, `STATUS.md`:** `e3_tables.py` reads it from git blob 383004d (SHA-256 `8f283b9e...d9955d9`, as recorded in step-03a). It supplies the count of carried-forward sections and their verbatim text; step-03a says no count comes from it, but the generated tables do print the section count. The blob is pinned by commit, and the work order excludes the working file.
- **Not added, `PROJECT_MEMORY.md`:** step-03a says it was read and nothing was counted or cited from it.
- `e3-citations.json` lists 368 files read; only `STATUS.md` is marked not frozen.
- `er_eval.py`, `graph_check.py` and `recorded_runs.py` take their data inputs through `frozen.py`.
- Observations that cite source or test trees (for example empty `tests/integration`) rest on commit-pinned files.

## Choices made (recorded, not asked)

1. Appended lines are sorted by path within the appended block (C locale). The whole list is no longer globally sorted.
2. `run-log.md` of Phase 16 and `STATUS.md` are not frozen (Part 2 changes them).
3. `experiments/phase-16/e3/`, `results/e3-*` and `e3_tables.py` are not frozen: P2-T4 changes them. Their Part 1 versions are pinned by commit b5d9eea.
4. The other Part 1 scripts are not frozen either (committed computations, pinned by b5d9eea; a review repair may need to change one).
5. The four `tests/benchmark/` label files are not frozen: P2-T2 changes the label status.
6. All of `experiments/lib/`, `experiments/analysis/` and the other experiment folders are frozen, because Part 2 reruns the analysis and cites the manifests, and the order asks for no code repair.
7. Absence of runs for A and C to G cannot be hashed. The evidence is the frozen `derived/runs.csv`, `derived/missing.csv` and Phase 15 records, plus the frozen folders' file sets (no `raw/` entry).
8. The nine XML files are listed by absolute worktree path, by hash only. Copying them into the repository was rejected: their properties include the local user name and home paths.
9. `scripts/`, `infra/`, `docs/spec/` and module source are not frozen (pinned by commit, as in Part 1).

ASSUMPTIONS:
- The git-ignored Phase 15 files in the main checkout are unchanged since Phase 15 (directory times are 2026-11-29). No earlier hash was compared for these six, so the freeze fixes their content from now.
- The XML files are the originals of the Part 1 run (suite timestamps 2026-11-29 10:45 to 10:52, and they reproduce the committed JSON).

RISKS:
- **P2-T4, important:** `e3_tables.py` selects pipeline runs as every frozen path under `target/pipeline-evidence/` ending in `describe-execution.json`. With the extended list it will also pick up the Phase 15 run `...-383004d` and put it under the heading "Replay of the bounded pipeline (frozen Phase 14 evidence)". P2-T4 must count it as Phase 15, separately. The other Part 1 scripts select from named folders or files.
- **P2-T4:** `analyze.py` writes to `experiments/derived/` by default, which is now frozen. Run it with `-I -B` and `--out <new scratch folder>`, then `diff -r` against `experiments/derived/`.
- **XML fragility:** any run of the `sparkAnalytics` tests in this worktree, including `sbt check`, overwrites the nine XML files. Their 9 lines would then fail the check. Run the final freeze check before any such sbt run. A later failure limited to these 9 lines would come from that rewrite; the committed log and JSON stay frozen. If the orchestrator wants a list that survives sbt, that needs a decision to drop these 9 lines before appending; I kept them because the order says to add unfrozen files Part 1 counted from.
- The 15 absolute-path lines exist only on this machine (6 in the main checkout, 9 in this worktree). Removing the worktree or a `target/` folder, or checking the list elsewhere, makes them fail. The same applies to Part 1's main-checkout lines.
- The nine appended Part 1 results can no longer be rewritten in place. A repair that regenerates one must write a new file and disclose it. Rerunning `er_eval.py`, `graph_check.py`, `recorded_runs.py` or `spark_test_summary.py` writes into `results/`; do that only if the output stays byte-identical, or not at all.
- Known bad cells are frozen as they are: the Phase 15 report says not to quote the cost and peak-instance cells of `derived/pipeline-cost.csv` that it names.
- `extend-freeze.sh` is new, untracked and uncommitted. It was not run through `sbt check` (not an sbt input).
- Deviations of my own: none noticed. No guard block, no background command, no AWS call, no commit, no write under /home/ajcreator/scholarchain, `datasets/gold/` or `docs/agent-runs/`.
- Resources left running: none started.
- The aws-api MCP server carries a deprecation notice (not used here); migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md

MANUAL ACTION REQUIRED: the orchestrator runs the append command and the four checks above, and installs this report as `docs/agent-runs/phase-16/step-00g-experiment-engineer-report.md`.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: append and check; then P2-T2 (test-engineer).
