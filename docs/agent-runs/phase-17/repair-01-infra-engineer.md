HARNESS: claude-code
MODEL: opus (Claude Opus 5.5), effort high (infra-engineer default high tier)

STATUS: COMPLETE
OWNER: infra-engineer
WORK ORDER: Phase 17 repair round, review-report.md findings 8 and 9, plus the P17-06 comment in main.tf

Finding 8a (job JAR SHA-256): FIXED as far as saved evidence allows.
- The new `job_jars` section copies the JAR SHA-256 values that package.sh printed (`==> PACKAGE jar ... sha256=`) in the Phase 14 and 15 pipeline-start files, one entry per run with its evidence path.
- For the release tree the manifest says "not recorded": replay d1/20 saved only JAR names and sizes. It also says the release commit pins the sources, not the JAR bytes.
- I hashed no JAR and ran no sbt.

Finding 8b (safety floor and Terraform sources): FIXED.
- Two hash groups are new, both listed by git (tracked files plus new unignored files):
  - `safety_floor`: 28 files (.claude/settings.json, .claude/hooks, .agents/roles).
  - `terraform_sources`: 44 files under infra/, excluding .terraform/, *.tfstate*, *.tfplan and *.tfvars.
- The files are read and hashed only.
- The hashed-file count is now 145: 73 release artifacts + 28 + 44.

Finding 8c (--check covers every section): FIXED.
- --check now also:
  - recomputes the file lists;
  - compares tests.source_sha256 with the test-count file;
  - regenerates the whole manifest in memory and fails on any difference.
- Only release_commit.sha (when filled) and generated_from.head and working_tree_dirty are taken from the file.
- A copy of the manifest can now be checked from outside the repository, which the negative test uses.

Finding 9 (regenerate after the repairs): FIXED.
- I regenerated after documentation-engineer's repairs and the orchestrator's d1/20b and d1/README.md edits.
- Final manifest sha256: 0e537e3ce35a3d3b80ba750abf1d4a28c0b1b2799f23da11e88e232e316e2cf4, generated from HEAD c049830 with a dirty tree.

P17-06 comment: FIXED.
- The comment at infra/modules/deployment-iam/main.tf (about lines 1243-1249) is reworded: the deny patterns do not match every Write-level EMR action (for example GetClusterSessionCredentials, AttachEditor), and no Allow grants those actions to this role.
- The change is to a comment only, with no HCL change. `terraform fmt -check` on that file exits 0.

FILES MODIFIED:
- /home/ajcreator/scholarchain/scripts/lib/release_manifest.py
- /home/ajcreator/scholarchain/scripts/release-manifest.sh (header comment only)
- /home/ajcreator/scholarchain/scripts/release/release-manifest.json (regenerated)
- /home/ajcreator/scholarchain/infra/modules/deployment-iam/main.tf (comment only)

COMMANDS RUN (all observed):
- `terraform fmt -check infra/modules/deployment-iam/main.tf`: exit 0.
- `bash -n` and `shellcheck -x -P scripts` on scripts/release-manifest.sh: pass.
- A Python parse check on release_manifest.py: pass.
- `timeout 300 scripts/release-manifest.sh`: exit 0, 145 hashed files.
- `timeout 300 scripts/release-manifest.sh --check`: exit 0.
- Positive and negative checks on scratchpad copies:
  - An unchanged copy passed (exit 0).
  - A copy with tests.source_sha256 and models.embedding_model_id changed exited 1. It printed "tests.source_sha256 differs" and "content differs ... in: models, tests".
- No sbt, AWS, plan or commit.

Document lines that still say 73 and should now say 145 hashed files (73 release artifacts + 28 safety floor + 44 Terraform sources). I did not edit them:
- reports/final-report.md:21 "check passed for 73 artifacts." (documentation-engineer)
- docs/agent-runs/phase-17/step-04-infra-engineer-report.md:10, :21, :48 (orchestrator; historical T9 report, may stay as recorded)
- docs/agent-runs/phase-17/review-report.md:17 (historical; leave)
- docs/evaluation.md:880 has a 73 that is unrelated (manual intervention rows).

RISKS:
- Any later edit to a hashed file, including the safety floor and infra/*.tf, makes --check fail until the manifest is regenerated. Run regenerate and then --check again just before review-report-02 and again after the release commit.
- The job JARs of the release tree remain unhashed by design.

MANUAL ACTION REQUIRED: none beyond filling in the release commit (`scripts/release-manifest.sh --release-commit <SHA>`, then `--check`).
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: code-reviewer re-check (review-report-02.md)
