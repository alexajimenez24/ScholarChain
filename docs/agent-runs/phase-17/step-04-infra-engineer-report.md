HARNESS: claude-code
MODEL: opus (Claude Opus 5.5), effort high (infra-engineer default high tier)

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 17 task T9, release manifest (A), carried item P17-06 in infra/README.md (B), edits other owners need to make (C)

FILES CREATED:
- /home/ajcreator/scholarchain/scripts/release-manifest.sh (wrapper: strict mode through lib/common.sh, `==>` markers, timeouts, no AWS calls, no network, no prompts)
- /home/ajcreator/scholarchain/scripts/lib/release_manifest.py (generator and checker; it holds the explicit RELEASE_ARTIFACTS list of 73 files)
- /home/ajcreator/scholarchain/scripts/release/release-manifest.json (the generated manifest, 42574 bytes)

FILES MODIFIED:
- /home/ajcreator/scholarchain/infra/README.md (P17-06, documentation only, no .tf change)

COMMANDS RUN (all exited 0 unless noted):
- `bash -n scripts/release-manifest.sh`
- `shellcheck -x -P scripts scripts/release-manifest.sh` (same flags as the check.sh shell gate)
- an `ast.parse` check on scripts/lib/release_manifest.py (the same check check.sh runs on plan_summary.py)
- `scripts/release-manifest.sh`, run 3 times. The last 2 runs gave byte-identical output, sha256 9bb524026224d0cf10ef38942e76b0aed93bf3aefb1041e3d97c3e3818ecc82f, generated from HEAD c049830 with a dirty tree.
- `scripts/release-manifest.sh --check`: 73 release artifacts match.
- Negative test: I made a copy of the manifest with one changed checksum and one dropped entry and ran `check` on it. It exited 1 and named both problems. I deleted the copy afterwards.
- A grep of the manifest for 12-digit account IDs, `arn:` and email addresses: 0 hits.
- No sbt, terraform, AWS or MCP aws-api call, and I did not run the full scripts/check.sh.

Regenerate: `scripts/release-manifest.sh` (after the release commit: `scripts/release-manifest.sh --release-commit <40-hex SHA>`. Once the SHA is filled in, later runs without the flag keep it.)
Check: `scripts/release-manifest.sh --check`. It exits 1 if a required file is missing, a checksum differs, or the artifact list and the manifest disagree.

TEST RESULTS: There is no sbt test (none was asked for). The script checks above passed.

VALIDATION RESULTS:
- Stateful replacements: none. No plan was run and no .tf file changed.
- Manifest contents:
  - Release commit: a placeholder for now, plus the HEAD it was generated from.
  - Image digests: 3 recorded pushes from Phase 14 (deploy-app.txt, deploy-app-4.txt and deploy-app-5.txt, environment dev). Each has the digests and git-SHA tags of 3 services. The manifest states that none of these services ever became healthy, and that the final-tree images were not built (sbt dockerLocal exited 1 on replay d1/21). It also records the base image digest.
  - Terraform: 15 distinct approved plan SHA-256 values (16 gate lines; the Phase 15 data plan appears twice). Every one is mapped to its stack, environment and plan revision from plan-*.txt.
    - 13 were applied.
    - 2 Phase 14 app plans were not applied (0296ceff and 03d65c8d failed at apply).
    - Plan 00d35d0d was applied, but its verify step failed.
    - No apply of an unapproved plan was found. 3 recorded app plans were never approved.
    - Final cloud state: "removed", with pointers to the Phase 15 cleanup evidence. No new plan was run in Phase 17.
  - Datasets: snapshots 2026-11-24-25k and 2026-11-24 (100k), plus the manifest SHA-256.
  - Runs: 6 cloud runs, all FAILED or TIMED_OUT, with a note from the gate notes on each. Run 213754z has "not recorded" for its snapshot because no start file records one. Also 3 Phase 17 local sample runs (hadoop run-789d96db9a6835a0, ER run-f7fc2f7ddbf56e7d, spark run-5ae05a040a8c327f).
  - Prompts: 7 prompts and schemas with version and sha256, plus ER policy er-v1.
  - Models: Haiku 4.5 US profile, Titan embed v2 and deterministic-verifier-v1. The manifest states that the deployed system made no LLM or embedding call.
  - Tests: per-project counts from replay/t8/test-counts.tsv. Totals: 1189 tests, 1032 passed, 0 failed, 157 skipped, 1 ignored.
  - Terraform providers: hashicorp/aws 6.74.0 in all 5 lock files.
  - Artifact checksums: 73 files. The manifest excludes itself, and the script fails if it is ever listed.
- IAM changes: none.
- Cost: $0.
- Script gates: bash -n and shellcheck pass on my script. Its own check mode passes, and the negative test fails as it should.

ASSUMPTIONS:
- Account labels "temp" and "sc2" come from phase-15/human-gate.md. Phase 14 evidence maps to temp and Phase 15 to sc2.
- The ER adjudicator model is the configured models.synthesisModel, as the BedrockAdjudicator doc comment says.
- The output goes in scripts/release/, as the work order allows. releases/ was left alone.

RISKS:
- The artifacts will change in the repair round. After that round, run `scripts/release-manifest.sh` and then `--check` again. `generated_from.head` and `working_tree_dirty` will change after the commit.
- Part of P17-06 is still open: the comment at infra/modules/deployment-iam/main.tf:1242-1246 ("every EMR cluster write ... is the step-functions role's alone") still overstates the deny. I left it because the order said to change no .tf file.
- The README's other review-4 minor, m3 (lines about the ARN and NoSuchEntity lookup), was not part of P17-06 and is not fixed.
- scripts/check.sh will now lint the new script, since it is a new shell file under scripts/. It has no gate that parses the manifest JSON or compiles the new .py file.

MANUAL ACTION REQUIRED:
- No plan was run, so there is no plan SHA-256 or cost to sign.
- After the release commit, the human runs `scripts/release-manifest.sh --release-commit <SHA>` (or edits release_commit.sha), then runs `--check`.
- For documentation-engineer:
  - docs/deliverables.md:106: replace "Release manifest: PLANNED (Phase 17 task T9, infra-engineer, under `releases/`)." with "Release manifest: [scripts/release/release-manifest.json](../scripts/release/release-manifest.json), PRESENT (task T9), generated by `scripts/release-manifest.sh` and checked by `scripts/release-manifest.sh --check`."
  - docs/deliverables.md:171-172: replace "`releases/` and `scripts/`, PLANNED (task T9, infra-engineer)." with "`scripts/release/release-manifest.json` made by `scripts/release-manifest.sh` (artifact list in `scripts/lib/release_manifest.py`), PRESENT (task T9, infra-engineer)."
  - Optional, README.md (scripts or cleanup section): add the regenerate and check commands.

BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: code-reviewer final review (step 7). Rerun the regenerate and check commands after the repair round.
