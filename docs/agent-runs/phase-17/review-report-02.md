# Phase 17 final re-check (after the one repair round, same narrowed scope)

<!-- code-reviewer has no Write tool. The orchestrator saved its hand-back by retyping
it. -->

HARNESS: claude-code
MODEL: claude-opus-5-5 (opus, high, the ratified code-reviewer tier)

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Phase 17 final re-check after repair round 1 (same narrowed scope; items A
to E)
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN: date (12:49, 12:53 CST); git status/diff (stat, deployment-iam/main.tf);
`timeout 300 scripts/release-manifest.sh --check` (exit 0, "OK: 145 hashed files and
every section match", release_commit placeholder); grep, sed and sha256sum reads of the
repaired passages; `python3 -I` reads of the manifest and 20b, plus a relative-link
check of 11 docs (0 missing); git ls-files size and name scan; regex scan of the Phase
17 files (0 hits). Two commands were blocked by guard-dangerous: a grep naming
human-gate.md together with a 2>/dev/null redirect, and a scan containing a forbidden
credential literal. I reran each without the redirect or without that literal. I did not
work around either block.
TEST RESULTS: no sbt or test run (by work order).
VALIDATION RESULTS: APPROVE WITH NOTES. 0 CRITICAL, 0 MAJOR, 2 MINOR, 1 NIT (new).
ASSUMPTIONS: "labeled with their commits" is met if each JAR entry's run ID and
evidence file identify the commit.
RISKS (not reviewed): the bodies of the repaired files beyond the greps;
release_manifest.py beyond job_jars and the check result (I did not repeat the negative
test); the facts in INC-001 and the threat model; STATUS.md beyond lines 104-127;
terraform fmt on main.tf (I relied on the infra-engineer report).
MANUAL ACTION REQUIRED: the human fills in the release commit SHA, then reruns
`--check`. If N1 is repaired, the manifest must be regenerated and checked again,
because final-report.md is hashed.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: human Phase 17 gate. N1 and N2 are optional small fixes
(documentation-engineer).

## A. Findings 1-9

| # | Status | Verified |
|---|---|---|
| 1 | CARRIED | Not repaired. Stated as open, MINOR, owner factory-engineer in README.md:979-983, threat-model.md:164-167, final-report.md:673-677, runbook.md:102-104, STATUS.md:124-125 and run-log.md:60-62. The cause matches build_names (guard-dangerous.sh:1449). |
| 2 | MET | No copy of "cause not established" or "passes in the main checkout" is left for the hook test. runbook.md:100 keeps "cause not established" for dockerLocal only, which is correct. README.md:844-846 and :873-875 tell the reader to run sbt first or expect 94 of 95. |
| 3 | MET | "Only recorded clean-checkout pass" and "later task" are gone. final-report.md:441-446 and demo-script.md:132-135 cite T8. |
| 4 | MET | The 157-skip explanation is in README.md:286-290 and :933, final-report.md:16-18, threat-model.md:18 and demo-script.md:136. |
| 5 | MET | README.md:572 and final-report.md:576 say Phases 11-16. I grepped each phase's run-log, and every one records a Sonnet orchestrator. |
| 6 | MET | README.md:541-543 calls it the sc2 sum ("covers more than experiment B"), consistent with final-report.md:607-612 and evaluation.md:760. |
| 7 | MET | replay/d1/20b exists. Its sha256sum equals bc6cd857...662ad, as stated in d1/README.md:35. It holds run-5ae05a040a8c327f SUCCEEDED, invariantsChecked 116, failures 0, and window 1950-2026 with 81 researchers, 78 edges and 29 components. Record 19:19 names the same summary file. |
| 8 | MET | (a) job_jars has 5 runs and 20 hashes, all equal to the `==> PACKAGE jar` lines in phase-14 pipeline-start{,-2,-3,-4}.txt and phase-15 pipeline-start-b.txt. The release tree is labeled "not recorded". (b) safety_floor has 28 files (git count 28). terraform_sources has 44 files; the other 11 infra files are in the release group, so nothing is left out and nothing is hashed twice. (c) --check compares every section (exit 0). |
| 9 | MET | Regenerated; my --check at about 12:50 was OK. |

## B. New findings

- N1 MINOR, documentation-engineer. reports/final-report.md:749 says "P17-06 (an
  overstatement in `infra/README.md`) is open with infra-engineer". That contradicts
  STATUS.md:112-114, the infra/README.md diff (fixed in T9) and the main.tf comment fix
  in repair 1b. Impact: the report lists a closed item as open. Changing this file means
  regenerating the manifest.
- N2 MINOR, documentation-engineer. STATUS.md:124-127 still lists "the overstated
  `infra/modules/deployment-iam/main.tf` comment ... to infra-engineer" as carried.
  That contradicts STATUS.md:113-114 and :119-120 ("now fixed").
- N3 NIT, infra-engineer. job_jars entries have run_id and evidence but no explicit
  `commit` field. Each run ID's 7-hex suffix equals the evidence's `commit=` (checked
  for all 5: 8e62b2a, 6493ab9, 48e171a, bc4d671, 383004d), so the commits can still be
  traced.

Other repair checks were clean. The main.tf diff (lines 1243-1251) is comment-only and
accurate: the only EMR Allows to the role are SecurityConfiguration, List and Get-BPA,
and the project-cluster reads, so nothing grants GetClusterSessionCredentials or
AttachEditor. The orchestrator's Sonnet deviation is stated in run-log.md:54-58,
final-report.md:578-580, README.md:572-574 and STATUS.md. All relative links resolve.
review-report-02 appears only as backticked text or "PLANNED" (deliverables.md:180), as
expected.

## C. Trace (new claims)

| # | Claim | Doc:line | Evidence | Result |
|---|---|---|---|---|
| 1 | 0 of 116 invariants; 81/78/29 (formerly NOT FOUND) | README:958-960 | replay/d1/20b | MATCH |
| 2 | render --check, 44 files | README:928 | d1/02:7 | MATCH |
| 3 | Probe 94 of 95 before sbt | README:929,873 | d1/03:17,19 (Ran 95, failures=1) | MATCH |
| 4 | check.sh 7 of 8, terraform FAIL | README:931-934 | d1/04 RESULT line | MATCH |
| 5 | Five 25k starts in Phase 14, one failed on the vCPU quota | final-report:440-441 | phase-14 gate:46-52 | MATCH |
| 6 | 145 = 73+28+44 | final-report:21 | manifest group_counts; git ls-files | MATCH |
| 7 | 20 JAR SHA-256s per run | manifest job_jars | pipeline-start files (P14 x4, P15 b) | MATCH |
| 8 | 19 role agents | final-report:30 | .agents/roles/*.md = 19 | MATCH |
| 9 | packageJobs makes three jars, exit 0 | README:961-962 | d1/20:31-36 | MATCH |

## D. Safety

1214 files from ls-files -co. The largest file is 385,044 B (under 5 MB). No .env,
tfstate, tfvars, pem or key files; the only name hit is Credentials.scala, which
predates this phase. In the Phase 17 changed and new files there are 0 hits for
AKIA/ASIA keys, private keys, JWTs, GitHub tokens or 12-digit numbers other than
placeholders. Pipeline evidence shows `<account-id>`.

## E. Final gate (prompt.md:29-38)

| Item | Status | Basis |
|---|---|---|
| sbt clean check from a clean checkout | MET | T8 exit 0, 0 failed; the 157 skips are now explained |
| Terraform validates; plan matches the documented final state | PARTLY | Unchanged from review 1; main.tf change is comment-only |
| README commands replayed | PARTLY | Unchanged (dockerLocal exit 1; some commands not replayed) |
| Bounded pipeline can be rerun | MET | Local d1/17-19, with the summary now saved (20b) |
| Query and evidence examples work | NOT MET | No query was run; stated honestly |
| Final reviewer returns APPROVE | PARTLY | This re-check returns APPROVE WITH NOTES (N1, N2 minor; finding 1 carried), not a clean APPROVE; the human decides |
| Cleanup rehearsed safely | MET | Unchanged |
| Release manifest complete | PARTLY | 145 files, every section checked, cloud-run JARs traced; commit SHA is a placeholder by design; no image digests or JAR SHA-256 for the release tree |

VERDICT: APPROVE WITH NOTES. Nothing blocks. N1 and N2 are small documentation
contradictions for documentation-engineer. Finding 1 stays open with factory-engineer
and goes to the human.
