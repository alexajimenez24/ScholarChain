HARNESS: claude-code
MODEL: opus (raised by work order; default tier standard maps to sonnet)

STATUS: COMPLETE
OWNER: documentation-engineer
WORK ORDER: Phase 17 task D3 (T6): reports/final-report.md, then docs/deliverables.md
and STATUS.md Phase 17 section.
FILES CREATED:
- reports/final-report.md (25 sections, the spec's titles and order)
FILES MODIFIED:
- docs/deliverables.md (D18 PRESENT, pending final review; D17 note; index line)
- README.md (three pointers: report source, cost section 20, limitations section 23)
- STATUS.md (Phase 17: T6 DONE, state after T6, T8 next, uncommitted list)
COMMANDS RUN:
- date; grep, sed, awk, wc, ls reads of spec, gate notes, reports, docs, B manifests
- grep of the B Spark summary: graph-nodes 392350 and graph-edges 2201040 present
- grep of scripts/deploy.sh: plan SHA-256 checked against APPROVED-PLAN-SHA256
- awk line-length check, em dash count, link existence loop over the report
TEST RESULTS: none run (no sbt, by work order).
VALIDATION RESULTS:
- 25 numbered sections present, in order.
- Every relative link and the reference link in the report resolve to existing paths.
- No em dash in the four files; edited lines at most 90 characters, except the section 9
  heading (114 characters), kept to match the spec title exactly.
- No 12-digit account ID in the report.
- Manual-change check: all 18 gate notes read; Phase 12 (and Phase 02 human acts)
  listed; Phases 14 to 17 have no "none" line, so "none" is not claimed for them.
ASSUMPTIONS:
- $22.25 total, student identity and deadline move are human-given (work order, run log).
- Remainder of about $17 attributed to the first account and idle hours is labelled an
  inference.
- R6-1 is said to be carried into Phase 11 as C09; its closure was not re-verified.
RISKS:
- Phase 15 cost-limit lowering: the gate does not say whether by hand; not classed (c).
- Per-experiment cost cannot be split from the bill; only B's estimate exists.
- Not done: final review, test run, release manifest results (pending, named as files).
- Section 9 heading exceeds the 90-character rule by design.
MANUAL ACTION REQUIRED: the human fills in the final report and video links.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: T8 test-engineer clean-copy sbt clean check; then T9 and T10 review.
