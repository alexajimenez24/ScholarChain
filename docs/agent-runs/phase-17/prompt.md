```text
Use the documentation-engineer agent to create the complete ScholarChain documentation from verified repository state and archived experiment evidence.

Required documentation:
- README.md with student name, university email, project summary, architecture, prerequisites, exact build commands, exact local test commands, exact Terraform plan commands, deployment path, bounded data-run path, query examples, cleanup path, and known limitations.
- docs/architecture.md with build-time and runtime diagrams.
- docs/agents.md already owned by factory-engineer and referenced, not rewritten.
- docs/data-lineage.md tracing source dataset to Hadoop output, Spark output, stores, evidence, and answer.
- docs/threat-model.md covering prompt injection, data poisoning, credential exposure, over-permission, denial of service, destructive commands, and provenance tampering.
- docs/service-limits.md recording the current verified limits and Region availability used by the implementation.
- docs/runbook.md covering deployment, smoke tests, common failures, rollback, incident escalation, and cleanup.
- docs/evaluation.md with methods, raw-result pointers, tables, plots, uncertainty, and threats to validity.
- reports/final-report.md with problem, motivation, architecture, implementation, agentic workflow, experiments, results, costs, failures, lessons, and limitations.
- docs/demo-script.md for the final demonstration.
- An API specification or route reference.
- A complete deliverable index.

Rules:
- Replay commands before documenting them.
- Do not invent successful results.
- Link every result table to raw or derived evidence.
- State when an optional component was not implemented.
- Do not edit docs/agents.md or constitutional artifacts; route corrections to factory-engineer.

After documentation, use code-reviewer for a final read-only repository review and test-engineer for a final test run.
Create a release manifest containing commit SHA, image digests, Terraform plan checksum, dataset snapshots, run IDs, prompt versions, model versions, test counts, and artifact checksums.
```

Final gate, from the assignment:
- `sbt clean check` succeeds from a clean checkout.
- Terraform validates and the archived plan matches the deployed environment or
  documented final state.
- README commands have been replayed.
- The bounded pipeline can be rerun.
- Query and evidence examples work.
- Final reviewer returns APPROVE.
- Cleanup script has been rehearsed in a safe environment.
- Release manifest is complete.

Addendum from the human architect for this repository:

- The README also follows the assignment's README requirements: the agent catalog (one
  row per submitted subagent with name, purpose, owned paths, tool fence, prerequisites,
  an exact `Use the <name> agent to ...` instruction, the deterministic verification
  command and the expected report fields), the subsection named exactly
  `Reproducing the agentic workflow` with its eleven steps in project-specific form, one
  bounded reproduction exercise a grader can run without the cloud, and every external
  tool, MCP server, permission, environment variable or model endpoint an agent needs,
  with how the grader checks it is available. The student name and university email
  are given by the human in this session; the final report and video links are left as
  clearly marked placeholders that the human fills in before tagging.
- Final state of the cloud: the environment was deployed in Phase 14, used in Phase 15
  and removed with scripts/cleanup.sh, so cleanup was rehearsed in the course
  environment. The documented final state is "removed"; cite the Phase 14 plan checksums
  and deployment report and the Phase 15 cleanup output. Terraform fmt and validate and
  the mock-provider tests are rerun now; no plan or apply is run against AWS.
- Replay rules: every README and runbook command that runs without AWS is replayed in
  this phase and its output saved under docs/agent-runs/phase-17/replay/. Cloud
  commands (plan, deploy, smoke test, bounded cloud pipeline, experiments, cleanup) are
  not rerun; each is documented with a pointer to the phase evidence where it was run,
  and the README says so. Query and evidence examples come from the Phase 14 smoke test
  and Phase 15 experiment G raw data, or from a documented local mode if one exists and
  is replayed now. The bounded pipeline rerun is the local Hadoop and Spark run on the
  sample.
- Carried-forward items assigned to Phase 17 in earlier gate notes are part of this
  phase (from Phase 05: the module notes' known issues omit MINOR-1, and the docs omit
  that the scratch folder is deleted only if that run created it; plus any later ones).
  The orchestrator lists them first in docs/agent-runs/phase-17/carried-items.md.
- Order, one owner at a time:
  1. documentation-engineer, task D1: README.md, the deliverable index, and the replay of
     the local commands. Report as step-01-documentation-engineer-report.md.
  2. documentation-engineer, task D2: docs/architecture.md (build-time and runtime
     diagrams of this repository's design), docs/data-lineage.md, docs/threat-model.md,
     docs/service-limits.md, docs/runbook.md, docs/demo-script.md, the route reference,
     and the carried Phase 17 items. Report as step-02-documentation-engineer-report.md.
  3. documentation-engineer, task D3: reports/final-report.md, built from
     docs/evaluation.md and the phase evidence, with the failures, disclosures and
     negative results as recorded in the gate notes. Report as
     step-03-documentation-engineer-report.md.
  4. Corrections to docs/agents.md or any constitutional file go to factory-engineer as
     BLOCKED-ON; nothing else edits them.
  5. test-engineer: copy the tracked and new unignored files to a fresh directory outside
     the repository and run `sbt clean check` there once, then the agent-validation
     command and the dangerous-command probe; save the outputs. Report as
     test-report.md.
  6. The owner of scripts/ (per docs/agents.md): the release manifest in a tracked file
     (commit SHA placeholder filled by the human after the release commit, image
     digests, the Terraform plan checksums, dataset snapshot IDs, run IDs, prompt and
     model versions, test counts per project, and the SHA-256 of every release artifact),
     produced by a committed script. Report as step-04-<owner>-report.md.
  7. code-reviewer: one fresh read-only final review of the whole repository and the
     Phase 17 diff (review-report.md); one repair round by the owners (repair-01*.md); one
     fresh final re-check (review-report-02.md) that returns APPROVE or lists what blocks
     it. Anything still open goes to the human with owner and reason.
- Before the human commits, check that no secret, .env file, account ID, Terraform state
  or large raw file is tracked; list any file over 5 MB.
- Machine limits (8 GB laptop, 5 GB for WSL): one sbt, terraform or Python process at a
  time, no background shells, no polling or wait loops; every command runs in the
  foreground with a bounded timeout. If the harness moves a command to the background,
  do not start anything else and do not poll; wait for it.
- No agent commits, tags, runs cleanup.sh or touches cloud resources in this phase.

## Additions from the human architect (2026-11-30, deadline 20:00 CST today)

**Identity:** student Alexa Jimenez, university email ajime72@uic.edu (individual project). The final-report and video links stay as clearly marked placeholders; the human fills them in before tagging.

**Time box:** all agent work, including the final review, re-check and the release manifest, must finish by **16:00**. Priority order if time runs short: README (with the agent catalog and "Reproducing the agentic workflow"), reports/final-report.md, release manifest, docs/demo-script.md, then the other docs. Anything unfinished is listed as such. One review, one repair round and one re-check, as above; open findings go to the human.

**Step 0, before anything else (factory-engineer):** restore code-reviewer to its high tier (model and effort), which was lowered for Phases 12–16 to save usage. This is a constitutional change: present the diff and stop for ratification. The human ratifies and restarts the session before step 7 runs.

**Step 0b, time-boxed to 30 minutes (service-engineer, read-only first):** find whether the repository has a documented local mode that runs a query end to end without AWS, for example the services wired to local or fake stores over the frozen local run outputs, or the Phase 10 end-to-end bounded-fixture test. Replay the best one available now, and save its output under `docs/agent-runs/phase-17/replay/`: a query with an evidence-backed answer, the evidence lookup for one claim, the explain output, and one unsupported-claim rejection. **Don't build a new mode.** If none exists beyond tests, replay the end-to-end fixture test and say plainly what it does and doesn't show. The README's query examples and the demo script use this replay. They must say clearly that no deployed query was ever answered in the cloud: the Phase 14 services failed to start, and the Phase 15 app was not deployed.

**Incident report (incident-responder):** write `docs/incidents/INC-001.md` from one real recorded incident: the Phase 15 experiment B Neptune loader running out of memory, the 4 h cap timeout and the cluster left in WAITING. Use the required fields: incident ID, start and end time, detection source, user-visible impact, trace and run IDs, timeline, root cause, recovery action, data-integrity assessment, follow-up owner, preventive test or control. Use only facts from the Phase 15 evidence. Add `INC-002.md` only if time allows (the Phase 14 Java 8 `UnsupportedClassVersionError` on neptune-load).

**Coverage the documents must state honestly** (from the gate notes of Phases 08 and 14–16):
- **Datasets:** count the enrichment datasets actually processed by the pipeline snapshots (25k and 100k) against the manifest. If fewer than three were processed, say so; don't add any.
- **Scale:** the 25k integrated run and the 100k EMR run (Hadoop, entity resolution and Spark completed; Neptune load failed). Give the 100k edge count from B's Spark manifest if it's recorded there.
- **What was never done in the cloud:** S3 Vectors was never populated, no LLM or embedding call was ever made by the deployed system, no deployed query was ever answered, and the DynamoDB metrics were never loaded at 100k. Give the causes: Bedrock was NOT_AUTHORIZED in the first account, the second account was used only for B, and B timed out.
- **Final cloud state:** both accounts torn down with `scripts/cleanup.sh`; temp from a Phase 14 worktree, sc2 in Phase 15. List the retained S3 buckets and state buckets, with the inventories before and after.
- **Deviations without instructor approval:** below-recommended scale, partial OpenAlex, the account switch, and the missing experiments. The deadline was moved to 2026-11-30 20:00 by the instructor.
- **Cost:** the human gives the final management-account bill in this session. Use it as the authoritative total, with the per-experiment estimates and the largest cost drivers.
- **Final report:** must distinguish artifacts that were agent-generated and accepted, agent-generated and repaired by another agent, agent-generated and manually edited, and human-authored (prompts, labels, decisions, gate notes). Use the gate notes for the manual edits.

**Demo script:** map each of the assignment's 22 demonstration items to one of: shown live (and how), shown from archived evidence (the file path), or not available (the reason).

**Bounded pipeline rerun:** use the small committed sample under `datasets/samples/`, not the 25k or 100k snapshots, so it runs within the machine limits. Time-box it.
