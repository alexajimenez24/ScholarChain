HARNESS: claude-code
MODEL: claude-sonnet-5-5 (sonnet, the role's default standard tier; effort not observed)

STATUS: COMPLETE
OWNER: documentation-engineer
WORK ORDER: Phase 17 task D2. All ten work-order items were addressed.

FILES CREATED:
- docs/demo-script.md (22 items: 8 live, 8 archived, 6 not available: 11-15 and 19)
- docs/architecture.md, docs/threat-model.md, docs/runbook.md
- scratchpad replay-d2/01-demo-readonly.txt
- scratchpad d1-tools/linkcheck-d2.py (helper; not for the repository)
- this report

FILES MODIFIED:
- docs/data-lineage.md, docs/service-limits.md, docs/api.md
- docs/evaluation.md (completeness note; two Phase 16 nits)
- docs/spark-jobs.md, docs/entity-resolution.md
- modules/entity-resolution/MODULE.md, modules/spark/MODULE.md, modules/rag/MODULE.md
- docs/deliverables.md, README.md (scratch-folder wording; doc links), STATUS.md

COMMANDS RUN:
- Read-only git, ls, grep, sed, awk, wc, head.
- Replayed (record 01): date, git rev-parse, git ls-tree, ls .claude/agents, ls modules,
  validate-manifest.py (exit 0), wc, grep -c, head of the DBLP sample.
- A link check script, python3 -I under timeout.
- aws-docs reads (public pages): HTTP API quotas, S3 Vectors Regions, Neptune
  Serverless capacity, EMR emr-spark-8.0.0 release.
- No sbt, Terraform, AWS CLI/API, commit or background process.

TEST RESULTS: none run in D2. Test claims cite step 0b and D1 records.

VALIDATION RESULTS:
- Links: 327 checked over the 15 touched Markdown files (STATUS.md not checked).
  The only missing targets were two links to replay/d2/01-demo-readonly.txt, which
  resolve after the orchestrator copies it. A later check of README.md and
  demo-script.md (112 links) showed only that same target. Anchors were not tested.
- No em dash found in the checked files. Long lines remain in tables, link lines and
  older prose (entity-resolution docs); one new link line in demo-script.md is 92.
- Scan of the new and main edited docs and replay-d2 for 12-digit IDs, AKIA keys and
  account ARNs: no match.
- Sum from D1 record 04 suite lines: 1189 tests, 0 failed, 157 skipped, 1 ignored.
- Notes: P17-01, 02 (er MODULE.md, entity-resolution.md, README; checked against
  MatchJob.scala), P17-03 (spark-jobs.md, spark MODULE.md; review-report-02),
  P17-04 (service-limits.md; the STATUS part was already corrected in Phase 07),
  P17-05 (rag and spark MODULE.md; 08b step 6 report), P17-09/10 threat-model parts.
- Routes in docs/api.md match the route definitions. Fixed: "no Main class or image"
  claim, queryService readiness/503, production resilience policy, stale R6-1 note;
  examples are now labeled request format.
- evaluation.md: methods, raw pointers, tables, uncertainty and threats are present.
  Plots are largely missing (two Neptune SVG files, neither embedded); said so.

FINDINGS FOR OTHER OWNERS:
- P17-06, infra-engineer, still open: the named file is infra/README.md. The text
  review 4 flagged is still there (about lines 369 "every Write-level cluster action"
  and 390 "only a signed compute plan changes"). Not edited.
- factory-engineer: the /tmp-copy hook-test failure from D1 is still open. Also
  guard false blocks seen in D2 (below). No constitutional file needed a correction
  for D2, so nothing is BLOCKED-ON.

DEVIATIONS (guard blocks, none of the blocked commands ran):
1. sed over several scripts including the cleanup script: blocked. I did not read
   that script; cleanup text comes from infra/README.md, README and the Phase 15 gate.
2. A grep whose pattern held the Terraform destroy words: blocked; rerun without them.
3. Two read-only commands naming human-gate.md or near it: blocked as a shell write;
   rerun as narrower reads.
4. Running the D1 check-links.sh through a variable path: blocked. I did not retry
   that script; I used awk and then my own Python link check.
5. Two commands that failed to parse (ANSI-C quoting; a complex loop): blocked;
   replaced by simpler commands.
I also made one no-op "cat > /dev/null" in an ls command.

ASSUMPTIONS:
- D1 record 04 stands for the sbt gate; the cited suites ran there, though 157 tests
  were skipped and I did not check which.
- Threat-model TESTED labels rest on test names and phase records, not on reading
  every assertion.

RISKS:
- Not replayed: every live demo command that needs a fresh clone, the clone itself,
  the two "head -c" sample lines, the inert hook probe (Phase 11 human record only),
  and all cloud commands. Items 5, 7 and 16 rest on D1 and step 0b records.
- Mermaid diagrams were not rendered.
- Service limits: only four public pages were re-read, partly. Region availability and
  quotas for other services are marked unverified. Older storage sections were not
  re-read.
- Demo items 6, 9, 10, 17, 18, 20-22 are saved files and do not meet "not only
  prerecorded" evidence; items 11-15 and 19 cannot be shown. The script says so.
- The rag "Communities" weakening is still unverified and is noted as such.
- STATUS.md older sections were not re-audited.

MANUAL ACTION REQUIRED:
- Orchestrator: copy scratchpad replay-d2/ to docs/agent-runs/phase-17/replay/d2/
  (two doc links need it) and this report to
  docs/agent-runs/phase-17/step-02-documentation-engineer-report.md; update the
  run log.
- Human: rehearse the live demo items in a fresh clone of the tag.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: T6 (D3, reports/final-report.md).
