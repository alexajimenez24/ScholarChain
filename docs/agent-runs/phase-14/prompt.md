```text
Use the deploy-engineer agent to deploy the exact approved ScholarChain commit and Terraform plan to the approved course environment.

Requirements:
- Refuse a dirty working tree.
- Record commit SHA, plan checksum, target account, Region, and environment.
- Execute only approved source-controlled deployment scripts.
- Do not edit Terraform, scripts, or application source.
- Wait for service stabilization with a bounded timeout.
- Verify deployed image digests and task revisions.
- Run smoke-test.sh.
- On failure, collect evidence and follow the approved rollback policy.
- Do not perform destructive data repair.
- Return a deployment report with outputs, health status, smoke results, revisions, alarms, and any rollback action.
```

Addendum from the human architect for this repository:

- Scope: the Phase 14 gate. Services are healthy and ready, deployed image digests match
  the commit, the smoke query returns an evidence-backed response, no critical alarm stays
  active, and the deployment report is archived. Nothing beyond that.
- Keep usage low: reports under 60 lines with the required fields. The orchestrator reads
  only each report's STATUS, results and BLOCKED-ON lines, answers stop-hook messages in one
  line, and does not restate earlier reports. While waiting for my approval it stops and
  waits; it does not poll.
- HEAD must not move during this phase: deploy.sh applies a plan only when the plan's
  revision equals HEAD. Nothing is committed until every apply is done. Evidence under
  docs/agent-runs/phase-14/ is exempt from the clean-tree check.
- Approval is per stack, in order: foundation, data, compute, app, observability. For each
  stack, deploy-engineer:
  1. runs scripts/plan.sh for that stack on the clean committed tree and saves the summary
     (add, change and destroy counts, IAM changes, stateful resources, high-cost resources)
     and the plan checksum as docs/agent-runs/phase-14/plan-<stack>.txt, with the account
     ID shown as <account-id>; for the foundation stack it also compares the plan with
     docs/agent-runs/phase-12/output-plan-foundation.txt and lists any difference;
  2. stops and reports READY-FOR-APPROVAL with the stack name, the checksum, the commit SHA,
     the Region and the expected hourly cost of the stack once applied, and waits. It never
     writes, edits or guesses the approval. Any destroy or replacement of a stateful
     resource is listed in that report;
  3. only after I have added the APPROVED-PLAN-SHA256 line for that checksum to
     docs/agent-runs/phase-14/human-gate.md (with APPROVED-COMMIT, APPROVED-ENVIRONMENT,
     COST-ESTIMATE-USD and BUDGET-REMAINING-USD), runs scripts/deploy.sh for that stack
     and saves its output as deploy-<stack>.txt.
  The foundation plan contains IAM, budget and network-structure changes, so deploy.sh
  refuses to apply it as the deployment role: I apply the foundation myself with
  administrator credentials, using the same deploy.sh command, and deploy-engineer then
  verifies its outputs. The other four stacks are applied by deploy-engineer as the
  deployment role, so the $20 budget action covers them.
- Images: the app-stack deploy builds the three images from the approved commit, tags each
  with the full Git SHA and pushes it to ECR. Record each image digest and check it against
  the SHA tag.
- Model path: the services deploy with `LLM_ENABLED=true` only if I state in the approval
  that the Bedrock test call succeeded; otherwise they deploy with it false, and that is
  recorded.
- Smoke test: scripts/smoke-test.sh runs only against the deployed services, with a token
  obtained the way Phase 13 documented (a Cognito test user created by me; no password or
  token is ever printed or saved). It also records the query task's memory use, because
  query data loading uses a stand-in whose memory was never measured; if it exceeds 80% of
  the task memory, report it. If the stores need data for the smoke query, load it only
  through the approved source-controlled path documented in Phase 13; if there is none,
  report BLOCKED-ON infra-engineer instead of improvising.
- Save the deployment report as agent-report.md: commit SHA, plan checksums, Region,
  environment, outputs, health and readiness, image digests, task revisions, smoke results
  with the evidence ID fetched, task memory use, alarm states, the hourly cost of what is
  running (pricing URL and date), and any rollback action with its evidence. Archive it
  with scripts/archive-evidence.sh.
- On any failure: collect evidence, follow the documented rollback policy, report, and
  stop. No destructive data repair, no edit of Terraform, scripts or source, and no
  resource created outside the approved scripts.
- Then one fresh code-reviewer read-only check of the deployment report against the saved
  outputs (review-report.md). No repair round in this phase: a defect in Terraform, scripts
  or code goes back to its owner as a carried item.
- Cost: $25 is the hard limit for the whole project. Everything that bills by the hour runs
  only while it is needed. Report the expected hourly cost of what is running, and remind me
  that Phase 15 should follow directly, and that cleanup.sh runs the same day if it cannot.
- The account ID, access keys, session tokens, passwords and secret values never appear in
  any file, report or log.
- Machine limits (8 GB laptop, 5 GB for WSL): one terraform, sbt or docker process at a
  time, no background shells, no polling or wait loops; every command runs in the
  foreground with a bounded timeout. If the harness moves a command to the background, do
  not start anything else and do not poll; wait for it.
- No agent commits, runs cleanup.sh, or runs terraform apply or destroy directly.
