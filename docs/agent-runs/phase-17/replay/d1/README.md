# Phase 17 task D1: README command replay

Each record holds the command, working directory, commit, start and end time, the full
output and the exit status.
All runs used a copy of the tracked and new unignored files outside the repository, with
a throwaway git repository (source commit `c049830` plus the uncommitted Phase 17 files),
except record 07, which ran one hook test in the main checkout.
No record ran an AWS call, a Terraform plan or apply, or a cloud script.
Records 00 to 04 come from the first D1 agent (cut off by a usage limit at about
10:31 CST).

| Record | Command | Exit | Result |
|---|---|---|---|
| 00-tool-versions.txt (raw: tool-versions.raw) | tool version commands | 0 | pinned versions printed |
| 01-validate-agent-files.txt | `.claude/hooks/validate-agent-files.sh` | 0 | 19 roles, 1162 files with one writer |
| 02-render-check.txt | `.agents/render.sh --check` | 0 | 44 generated files match |
| 03-guard-dangerous-probe.txt | `test_guard_dangerous.py` | 1 | 95 run, 1 failure |
| 03b-guard-dangerous-probe-rerun-failed-test.txt | the failing test alone | 1 | same failure |
| 04-scripts-check.txt | `timeout 50m scripts/check.sh` | 1 | 7 of 8 gates PASS (sbt PASS); terraform FAIL |
| 05-terraform-fmt.txt | `terraform fmt -check -recursive -diff infra` | 0 | no diff |
| 06-terraform-validate-test.txt | init, validate, test for five stacks | 0 | all valid; 23 tests passed |
| 07-guard-dangerous-failed-test-main-checkout.txt | the failing test, main checkout | 0 | OK |
| 08-test-guard-ownership.txt | `test_guard_ownership.py` | 0 | 4 tests OK |
| 09-test-verify-tests-ran.txt | `test_verify_tests_ran.py` | 0 | 17 tests OK |
| 10-dataset-unit-tests.txt | dataset unit tests | 0 | 19 tests OK |
| 11-experiments-tests.txt | `test_experiments.py` | 0 | 23 tests OK |
| 12-experiments-pin-check.txt | `pin.py --check` | 0 | stale: none |
| 13-experiments-analyze.txt | `analyze.py --out /tmp/scholarchain-derived-check` | 0 | 2 runs analyzed |
| 14-experiments-derived-diff.txt | `diff -r experiments/derived ...` | 0 | identical |
| 15-validate-manifest.txt | `validate-manifest.py` | 0 | 5 datasets |
| 16-trivy-config.txt | `trivy config ... infra` | 0 | 25 findings (report only) |
| 17-local-run-hadoop.txt | bounded run, Hadoop | 0 | `run-789d96db9a6835a0` |
| 18-local-run-er.txt | bounded run, entity resolution | 2 | sbt success, `run-f7fc2f7ddbf56e7d`; exit 2 from an added `ls` proving `er-tmp` was removed |
| 19-local-run-spark.txt | bounded run, Spark | 0 | `run-5ae05a040a8c327f` SUCCEEDED, 0 of 116 invariants failed; counts in 20b |
| 20b-local-run-spark-summary.json | not a command record | - | unchanged copy of the `run-5ae05a040a8c327f` summary from the record 19 run, copied during the repair round; SHA-256 `bc6cd85769e8d744e65903a628017010ffebb1d6e3dc80974a97af08fa7662ad` |
| 20-sbt-packageJobs.txt | `sbt packageJobs` | 0 | three job jars in `target/jobs/` |
| 21-sbt-dockerLocal.txt | `sbt dockerLocal` | 1 | docker build: context path not found (snap Docker, copy under `/tmp`; cause unverified) |

Terraform gate cause: the first run set `AWS_PROFILE=offline-no-aws` without a config
file defining it; records 05 and 06 used `AWS_CONFIG_FILE` pointing to an empty offline
profile, `AWS_SHARED_CREDENTIALS_FILE=/dev/null`, `AWS_EC2_METADATA_DISABLED=true` and
`env -i` (no inherited environment).

Hook probe failure: in the copy under `/tmp`, the guard allowed
`find . -type d -name target -exec rm -rf {} +`, which the test expects blocked; in the
main checkout it is blocked.
Owner: factory-engineer. The cause was not known during D1; the final review found it
later (`../../review-report.md`, finding 1): the guard reads names from the live
`project/` tree, so this case is blocked only once `project/target` exists.

Not replayed, for time: per-project tests one by one (inside `sbt check`) and
`toolchain/install.sh`.
Records 05 to 21 come from the D1 rerun.
Cloud commands were not rerun by rule; the README points to the phase evidence.
