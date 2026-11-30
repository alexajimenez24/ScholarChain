HARNESS: claude-code
MODEL: sonnet, effort medium (standard tier in `.agents/models.json`); the session reports `claude-sonnet-5-5`

STATUS: COMPLETE
OWNER: experiment-engineer
WORK ORDER: Phase 16 Part 1, task T1: partial freeze of every raw input that exists today. No metric was computed.

FILES CREATED:
- /home/ajcreator/scholarchain-p16/experiments/phase-16/freeze-raw.sh (file selection and hashing)
- /tmp/claude-1000/-home-ajcreator-scholarchain-p16/624f2957-7402-4182-9dff-9a2ac12d4070/scratchpad/frozen-raw.sha256 (the freeze list; the orchestrator copies it byte for byte to docs/agent-runs/phase-16/frozen-raw.sha256)
- this report, plus verify.out and verify.err in the same scratchpad folder
FILES MODIFIED: none.

COMMANDS RUN:
- Read-only `ls`, `find`, `du`, `grep`, `cat`, `git ls-files`, `git status`, `git rev-parse` and `cmp` over the phase records and candidate inputs.
- `bash -n experiments/phase-16/freeze-raw.sh && TMPDIR=<scratchpad> timeout 570s bash experiments/phase-16/freeze-raw.sh <scratchpad>/frozen-raw.sha256`: exit 0.
- From the worktree root, `timeout 570s sha256sum -c <scratchpad>/frozen-raw.sha256`: exit 0.

TEST RESULTS: no sbt, test or Python run.

VALIDATION RESULTS:
- Freeze list: 1314 lines = 462 tracked files (repo-relative) + 852 main-checkout files (absolute). No comment lines; sorted by path in the C locale.
- Verification: 1314 OK, 0 other lines, 0 bytes on stderr.
- SHA-256 of the list itself: e1419a027f81e4df86829b5f9ec31be698515c2ad351228dfda3d684767c22a6.
- Tracked selected files that differ between the worktree and the main checkout: 0 (both at HEAD 383004d). STATUS.md differs in git status but is not selected.
- Hashes that match values recorded earlier (prefix or full value): gold CSV 7fdd7923...; review queue v1 f7520475...; er-policy-v1 82ce9ae5...; er-eval-v1 11031f93...; questions-v1.json 8584d275...; questions_v1.py aebce53a...; 100k dblp.xml.gz, dblp-sample.xml, openalex and crossref; 25k dblp-sample.xml, openalex and crossref; dblp.dtd.
- 0 lines match phase-15, phase-16, 383004d, b-emr-burst or target/experiments.
- Coverage: docs/agent-runs phase-01 to phase-14 including 08b (447 files); datasets manifest, gold and samples/real (7); ER policy and eval config (2); benchmark v1 generator, resources and Benchmark*.scala suites (6); main checkout: er-eval 2, er-review 4, er-source-run 83, er-source-run-v1b 10, er-match-run 17, er-match-run-v1b 16, spark-local-run 92, spark local-run 6 and local-run-r1 5, spark logs 10, phase-08 output and two sbt-check texts 3, samples 2026-11-24 162 and 2026-11-24-25k 410, Phase 14 pipeline-evidence 20, package manifests and SHA256SUMS 12.
- Which runs used which inputs, read from run manifests (upstream run IDs and input paths):
  - Phase 05/06: Hadoop run-6d1175dbfdb874a9 reads datasets/samples/real; er-v1 run-02cecabcf3e68312 reads it; Spark run-4903a4f9eabba786 and r1 run-769e0d672ecd3c19 read both. All present in target/.
  - v1b: run-8f780e21fab13ffd (from run-6d11...) and run-b1098fbaba96c360. Not read by the evaluation; frozen as Phase 05 evidence.
  - 100k (samples/local/2026-11-24): Hadoop run-834f71c82961a194, ER run-85fd79957d197ffc; Spark run-c4b35c788d05a93c (manifest only).
  - 25k (samples/local/2026-11-24-25k): Hadoop run-03a81f6f54f3fc3c, ER run-cb5a0421c406737d, Spark run-c73766e8001fce5a (invariant failures, kept) and run-ccf619c509611f06 (integrated run: Phase 08 ingestion and the Phase 09 benchmark).
- Phase 14 pipeline-evidence membership: the five directories whose run IDs appear in the Phase 14 records (213754z-8e62b2a, 214149z-8e62b2a, 052312z-6493ab9, 173716z-48e171a, 195548z-bc4d671). run-20261129t161529z-383004d is excluded: dated 2026-11-29, at the Phase 15 commit, and not named in the Phase 14 table.

CHOICES MADE:
1. All tracked records of phase-01 to phase-14 are frozen, not only 05, 06-09, 13 and 14, because E3 counts groups 6 and 7 from them. phase-15, phase-16, docs/agent-runs/README.md, STATUS.md and PROJECT_MEMORY.md are not frozen (living documents or later phases). A count that needs one of them must add it to the freeze first. Git history is pinned by commit, not hashed.
2. Scratch is excluded: `_checkpoints` (Spark lineage checkpoints; 2120 files, 2.6G in the 25k run, 696 files in spark-local-run), `_local-tmp` (0 files where counted), `_er-profiles` (ER-J1 intermediates, 12 files in each folder counted; the S3b record cites its size only, so that size cannot be checked against this freeze) and `.crc` sidecars (derived from data files that are hashed). `_SUCCESS` and `_counters.json` files are kept. No cited result was found that reads an excluded file. This rests on the records searched, not on a read of the pipeline code.
3. Failed and superseded runs are kept (run-4903..., run-c737..., v1b, local-run captures).
4. The 100k raw inputs, including dblp.xml.gz, are frozen although the integrated run is the 25k one.
5. Source and test code is not frozen (pinned by commit 383004d), except the benchmark v1 generator and Benchmark*.scala suites, which define the questions and the semantic relevance rule, and the two ER JSON configs.
6. datasets/samples/fixtures, datasets/scripts and datasets/schemas are not frozen (test fixtures and code).
7. /home/ajcreator/scholarchain/target/tests/adversarial/benchmark-results-v1.md is NOT frozen: its mtime is 2026-11-29 09:27, so a later run overwrote it and it is not the Phase 09 output. The recorded benchmark output is the tracked docs/agent-runs/phase-09/output-benchmark.md (frozen), with phase-08b/output-benchmark.md.
8. Package folders for 90370d8-dirty, 8e62b2a, 6493ab9, 48e171a, bc4d671 and 69daf65 are frozen (manifest and SHA256SUMS only, no jars); 383004d is excluded as Phase 15. Docker images and jars are not frozen.
9. Phase 13 "plan evidence" is read as the tracked Phase 13 outputs (including output-dry-plan.txt); the real plan texts are the Phase 14 plan-*.txt files. ~/.scholarchain/plans is outside the repository and was neither read nor frozen.
10. The script defaults to /home/ajcreator/scholarchain for the git-ignored inputs (override SCHOLARCHAIN_MAIN) and refuses to write under it. It selects tracked files from the git index, so Part 2 must extend it for Phase 15 and compare the old 1314 lines unchanged; Monday's rebase must not alter a frozen tracked file.

MISSING INPUTS (cited, not found, not regenerated):
1. run-74832c9d4a53a2b0 (100k Spark, out of memory): manifest, .crc and _checkpoints-08b-a1 were deleted in Phase 08b step 01 (recorded there); no output was ever produced and the step report says no log survived.
2. run-c4b35c788d05a93c (100k Spark): only its manifest (and .crc) exists; no output tables or summary. The 2.1G checkpoint folder that the 08b report said was left is no longer there; when it was removed was not established.
3. modules/hadoop/datasets/samples/local/.../run-8e1abb4c22da9c06.json and .crc (stray folder in the Phase 08 review): not found under modules/.
4. Phase 08 scratch files under /tmp, checked and absent: capture-00b and capture-00d (Spark listener captures of run-c737... and run-ccf6...), s00run1.log, s00run2.log, s00b-time.txt, s00d-time.txt, s00d-run1.log, s3run1.log, s3-time.txt, s3b-time.txt, s2run1.log, s2run2.log, s2b-run.log, run8000.log, r2/sbt-check.txt (a copy, target/phase-08-sbt-check-r2.txt, is frozen), sbt-check-r1.txt (target/phase-08-sbt-check-r1.txt is frozen; byte equality cannot be checked). Other cited /tmp and scratchpad paths from other phases were not checked one by one.
5. The original Phase 09 generated benchmark-results-v1.md (overwritten, choice 7).
6. target/er-eval/output-er-evaluation.md was never created (guard block recorded in Phase 05 step 03); the tracked docs copy is frozen.
7. target/experiments/a2-dry-check/exp-20261126t234219z/experiment-record.txt: named by a Phase 13 dry run as "would write"; not present (target/experiments holds only b-emr-burst).
8. Phase 14: releases/ has no release record, and the Phase 14 report says no smoke test ran. The pipeline outputs it names by S3 URI have no local copy among the folders searched.

ASSUMPTIONS:
- The main-checkout target and sample files are the originals of the recorded runs. Where an earlier record gives a hash, it matches; most run outputs have no earlier hash, so this freeze only fixes their content from today.
- The five Phase 14 pipeline-evidence folders are unchanged since Phase 14; their file times are 2026-11-28 or earlier.

RISKS:
- Most frozen files exist only on this machine and are git-ignored. A cleanup of target/ or datasets/samples/local would break the final check. Phase 15 work in the main checkout (for example another sbt run or package run) could change files under target/; the final check would show it.
- Not done: no metric, no Phase 15 input, no write under /home/ajcreator/scholarchain or docs/agent-runs, no AWS call, no commit.
- No resource was left running.
- The aws-api MCP server carries a deprecation notice (not used here); migration guide: https://github.com/awslabs/mcp/blob/main/src/aws-api-mcp-server/MIGRATION.md

MANUAL ACTION REQUIRED: none now. Keep the main checkout's target/ and datasets/samples/local/ until Phase 16 closes.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: the orchestrator copies the freeze list into docs/agent-runs/phase-16/, reruns `sha256sum -c` there, then routes T2.
