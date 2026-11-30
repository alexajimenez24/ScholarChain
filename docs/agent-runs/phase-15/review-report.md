# Phase 15 review: trace check of the report against raw data

Saved by the orchestrator from the hand-back of a fresh, read-only code-reviewer
(standard tier). One check, no repair round, by the work order. `agent-report.md` and
`findings-b.md` are left as reviewed; read them with the corrections below.

STATUS: COMPLETE. Verdict: **APPROVE**, no CRITICAL or MAJOR finding, 8 MINOR.

## Corrections (all MINOR)

| # | Where | Correction |
|---|---|---|
| 1 | agent-report, defect 4 | WRONG number: 16 CloudWatch names were never verified offline, not 17 (`ddb.ThrottledRequests.Sum`, the name with no series, is marked "terraform"). |
| 2 | agent-report, defect 4 and gate table | 30 series were requested; 29 returned and all are empty; the 30th returned no series. |
| 3 | findings-b | Neptune storage, write I/O, CPU, the 2.5 NCU peak and DynamoDB counts come from a live read-only AWS query, NOT from raw (raw sampled ncuMax is 1.0). "Dimension 256" has no raw field; it is the config default. |
| 4 | agent-report | Queue depth 0 and "billing continued ... at the last read" are also live-read claims. "Graph very probably missing" rests partly on that read. |
| 5 | agent-report, scale-in note | 11:57:44.041 is when the SparkAnalytics state exited; the Spark EMR step ended 11:56:17.130. The scale-in followed both. |
| 6 | agent-report, elapsed time | "Absence 11:30 to 20:48" is wrong as worded: the planned absence was to 20:00, the human terminated the cluster about 14:25, and 20:48 is the first logged evening message. |
| 7 | agent-report, experiment A | The cause (about 6 USD left) is human-reported; the run log did not record it when the report was written. |
| 8 | agent-report, cost table | The endpoints existed from about 10:10 CST, so about 12.1 h (about 0.24 USD), not 12.5 h. |

## Verified by the reviewer

Both SHA256SUMS pass; both raw runs equal their `target/` sources; the analysis rerun
matched (2 runs, 169 missing entries, empty diff). Scale events (A1 lines 9/10 and
88/89, instance times, resize reason, policy, 77 s), stage and step durations, record
and Hadoop counter numbers, the heap error, the EMR cost (2.674), the sum 5.10 with no
double counting, and the gate verdicts. "sc2 under 10 USD" is qualified "by this
estimate": excluded items are unquantified and billing continues, so it is not proven.

## Scan (79 files: raw, derived, phase-15 .md and .txt)

No email, access key, credential field, JWT, private key, GitHub token or account-ARN
match; the one 12-digit run is a memory byte counter in a Hadoop syslog.
The owner tag value (appears to be a person's name) is unredacted in B1
`execution-history.json` and in `plan-data.txt`, `plan-foundation.txt` and
`plan-compute.txt`. The human accepted the owner tag in raw data (08:55).

## Not verified

The management bill, the 6 USD left, the budget-alert failure, the WAITING observation
and manual termination, all live AWS reads, pricing URL and prices, the Phase 15 test
counts, the app plan hash and IAM details, scaling policies against Terraform, and the
SVG contents.
