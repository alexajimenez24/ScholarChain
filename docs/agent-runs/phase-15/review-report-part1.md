# Phase 15 Part 1 review (code-reviewer, fresh, standard tier)

Saved by the orchestrator from the reviewer's hand-back (condensed; every finding kept).
The Part 2 `review-report.md` is a different, later check.

STATUS: COMPLETE. Verdict: REQUEST_CHANGES (1 MAJOR, 5 MINOR). Read-only.
Observed by the reviewer: experiments 23 of 23, pins "stale: none", aws-guards 18 of 18,
emr-step 10 of 10, experiment B dry run refuses as expected before commit and gate.

| # | Severity | Owner | Finding | Disposition |
|---|---|---|---|---|
| 1 | MAJOR | infra-engineer | `scripts/deploy.sh` (~257): the flat digest query prints one tab-joined line, `sc_describe_tasks` counts one line per task, so verify fails falsely with 2 or more tasks (reproduced with a loopback stub). | the one repair round |
| 2 | MINOR | experiment-engineer | `experiments/lib/common.py` redact(): tags inside the JSON string in `execution-history.json` are not dropped, so the owner tag value would enter immutable raw data (account ID is still replaced). | carried; the human may accept or order a fix before the commit |
| 3 | MINOR | experiment-engineer | `experiments/analysis/analyze.py` 300-302: a POST /v1/query 404 counts in neither errors nor notFound, so errorRate is understated. | carried |
| 4 | MINOR | experiment-engineer | `analyze.py` 306: non-200 explain samples drop out of latency tables with no missing.csv row. | carried |
| 5 | MINOR | experiment-engineer | `experiments/lib/pipeline_watch.py` 213, 175: one failed describe-execution ends B's watcher, the only cost advisory. Workaround: rerun the same command at once. | carried |
| 6 | MINOR | infra-engineer | `scripts/lib/common.sh` 160 suggests profile `scholarchain-dev-deploy`; use `sc2-deploy`. | carried; runbook says so |

Plausible, not verified (no code verdict): the embedding worker may drain part or all of
experiment C's backlog during the app apply before C holds it; foundation fails if
AWSServiceRoleForEMRCleanup already exists while `create_emr_service_linked_role` is
true; the runbook must say how Terraform gets admin credentials.

Checked with no defect: retrieval-mode honesty and unchanged fused stages (fused
planning of quoted names and numeric year reads change on purpose); 422 and idempotency;
experiment code against SSM, API and state-machine shapes; `terraform init -reconfigure`
switches the cached temp backend; new IAM grants scoped as described; time-bound chain;
ownership territories.

Not reviewed: sbt, terraform tests, image checks, the new Scala suites, most of the
experiment tests beyond running them, the SAR citations, policy sizes and price claims,
teardown steps beyond greps, live IAM, the EMR heartbeat and CloudWatch metric names.
