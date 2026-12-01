# Phase 17 report (orchestrator)

HARNESS: claude-code
MODEL: claude-sonnet-5-5 (below the orchestrator's high tier; a disclosed deviation)

STATUS: all agent tasks complete at about 12:56 CST on 2026-11-30; waiting on the human
gate. Nothing is committed.

## Result

- Final re-check (review-report-02.md): APPROVE WITH NOTES; 0 critical, 0 major,
  2 minor, 1 nit. It is not a clean APPROVE.
- Clean-copy `sbt clean check` (test-report.md): exit 0; 1189 tests, 1032 passed,
  0 failed, 157 skipped (they need the git-ignored 25k run), 1 ignored (live AWS).
- Release manifest: scripts/release/release-manifest.json; `--check` OK on 145 hashed
  files at 12:55 CST.
- Final gate: the table is in review-report-02.md section E. Met: clean check, local
  bounded rerun, cleanup rehearsal. Partly: Terraform and final state, README replay,
  final APPROVE, manifest. Not met: query and evidence examples.

## After the clean-copy test run

The release manifest script, the repairs (documents, scripts, one Terraform comment) and
the notes came after T8. `sbt` and `scripts/check.sh` were not rerun on that final tree;
the new script passed `bash -n` and shellcheck, and `terraform fmt -check` passed on the
edited file (repair-01-infra-engineer.md). No Scala source changed in Phase 17.
The T8 "clean checkout" was a copy of the tracked and new unignored files.

## Open for the human

| Item | Owner |
|---|---|
| N1: reports/final-report.md about line 749 says P17-06 is open; it is fixed. A fix needs the manifest regenerated | documentation-engineer |
| docs/deliverables.md about line 180 still lists review-report-02.md as PLANNED. Same manifest note | documentation-engineer |
| N3 (nit): manifest job JAR entries have no explicit commit field | infra-engineer |
| Review finding 1: one guard test fails in a fresh clone until sbt has run | factory-engineer |
| `sbt dockerLocal` failed on replay; cause unverified; no release-tree images | build-engineer |
| INC-001: ratify; decide on an alarm before unattended runs and on any 100k rerun | human |
| INC-002 not written | incident-responder |
| 157 benchmark tests do not run from a clean checkout | test-engineer |
| Fill the report and video links, the release commit SHA, and human-gate.md | human |

## Process events and deviations

- Two usage-limit failures (HTTP 429): D1 attempt 1 and final review attempt 1. Both
  were rerun with fresh agents. The Sonnet fallback for the review was not needed.
- The human narrowed the final review and re-check scope (run-log.md).
- Models: Opus for D1, D3, test-engineer, both reviews (high-tier floor) and the
  default-high incident-responder and infra-engineer; Sonnet for D2, repair 1a and
  service-engineer; Haiku for the small notes tasks. The orchestrator read the human's
  "Opus only for D1 and D3" as covering documentation work, not high-tier roles.
- The orchestrator ran on Sonnet 5.5.
- One overlap against one-at-a-time: infra-engineer (T9) started before the T8 notes
  agent had reported; neither ran sbt or Python then.
- Authors were continued, not freshly spawned, only for infra-engineer's regeneration
  and repair. Both reviews used fresh agents.
- The orchestrator retyped both review reports. It also edited
  replay/d1/README.md during the repair and copied in the 20b summary.
- Reports are not pasted in full in the main session (the human asked for short
  reports); they are in this folder. The short notes tasks have hand-backs only, which
  are not saved.

## Reports in this folder

step-00-factory-engineer-report.md, step-0b-service-engineer-report.md,
step-0c-incident-responder-report.md, step-01-, step-02- and
step-03-documentation-engineer-report.md, test-report.md,
step-04-infra-engineer-report.md, review-report.md,
repair-01-documentation-engineer.md, repair-01-infra-engineer.md,
review-report-02.md, run-log.md, carried-items.md, replay/.
