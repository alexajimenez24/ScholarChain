# Phase 15 Part 2 runbook (draft, infra-engineer, 2026-11-29 07:50)

Not run against AWS. Flags checked against the scripts; `--dry-run` of the B start and
smoke test ran offline (they refuse now only for the dirty tree and the missing gate).
Times are ESTIMATES (est.), local time (CST; if the 15:00 go/no-go means another zone,
shift every time below). `<sc2-account-id>` is a placeholder: never write the real one.

## REVISION (human decisions, 2026-11-29 08:55): overrides sections 1.5, 5 and 7 below
- Neptune 1 to 8 NCU, loader wait 7200 s, execution cap 14400 s. The 1.5 decision is
  closed; every 16 NCU, 10800, 25200, 15.5, 45-minute or 14.77 figure below is obsolete.
  Owner tag in raw data: accepted.
- Order: foundation, profiles, data (`--window on`), compute (`--window on`), then B at
  once. Go/no-go: B started by 11:15. App, observability, smoke, C, D, F, G, A after
  20:00. App is NOT deployed before B.
- Before B: `human-gate.md` lines (section 3); for the watcher also B's
  `APPROVED-EXPERIMENT-SHA256` (section 4, hash taken after the commit).
- B start (sc2-deploy), `--keep-services` required without the app stack:
  `scripts/run-bounded-pipeline.sh --env dev --phase 15 --snapshot-dir datasets/samples/local/2026-11-24 --neptune-load true --embed-units 8000 --keep-services`
  (from code: EMR does not use the NAT, which the app stack creates; not run on AWS).
- About 20:00: `scripts/run-bounded-pipeline.sh --env dev --finish <run label> --keep-services`,
  then plan and deploy app once with `--serving-manifest <uri>`, then C and the smoke
  test (section 5), then observability and the rest. Without the flag, or if finish
  fails, GUARD-FAILED about the ECS cluster name is expected while app is absent.
- B watcher: may be started right after B and left running (details and its expected
  GUARD-FAILED without the app: experiments/README.md).
- 11:30 to 20:00 nobody can abort: only automatic bounds hold, and the 14400 s timeout
  does not by itself stop the cluster or a started Neptune load. Cost (Phase 12 prices,
  not rechecked): B expected 3.03 to 3.34; at its bounds 5.33; true tail 9.64. Phase:
  expected 8.64 to 8.95; at bounds 10.94; true worst 15.25 (cap 10).
- B fits the 4 h cap only with a load speed-up of at least 1.86x to 2.21x and
  load-dynamo plus the final steps within about 1915 to 2585 s (all unmeasured).
- On return: finish, then check active EMR clusters and the Neptune capacity first.

## 0. Rules for every shell
- `cd ~/scholarchain && source toolchain/env.sh` and ALWAYS `export AWS_PROFILE=...`
  explicitly. `default`, `scholarchain-deploy` and `scholarchain-tf` point at TEMP: never
  use them for Part 2 (a shell without AWS_PROFILE uses `default` = temp).
- Identity: sc2-admin-tf for the foundation plan and apply; sc2-tf for plan.sh and
  deploy.sh of data, compute, app, observability (Terraform); sc2-deploy for
  run-bounded-pipeline.sh start, run-experiment.sh, smoke-test.sh, read checks; sc2-admin
  for the API token, EMR terminate, Neptune stop, `--finish` of a leftover cluster.
- The refusal text in scripts/lib/common.sh says `AWS_PROFILE=scholarchain-dev-deploy`:
  that name is wrong for sc2; use sc2-tf (Terraform scripts) or sc2-deploy (others).
- Clean tree from the commit until the last run: no edit outside
  `docs/agent-runs/phase-15/`. STATUS.md updates, `import_raw.py` and `analyze.py` dirty
  the tree, so notes go to `docs/agent-runs/phase-15/` until the last run has ended.
  Saved plans (`~/.scholarchain/plans/dev/`), `target/`, `.terraform/` and `*.tfplan` are
  outside the tree or git-ignored; an uncommitted `phase-15/human-gate.md` is exempt.
  Never commit human-gate.md mid-phase: HEAD would move off APPROVED-COMMIT.
- Never two pipeline executions at once (start refuses while one is RUNNING).
- Offline gate: `infra/stacks/*/.terraform/` still caches temp's backend. plan.sh and
  deploy.sh run `init -reconfigure` (switches to the sc2 bucket, migrates nothing);
  check.sh uses `-backend=false`. Never run `terraform init -migrate-state` here.

## 1. Before the Part 1 commit (human, sc2-admin, read only) est. 20 min
1. `aws iam get-role --profile sc2-admin --role-name AWSServiceRoleForEMRCleanup --query Role.Arn --output text`
   ARN: the role exists, so `create_emr_service_linked_role` (now `true` in
   `infra/environments/dev/foundation.json`) must become `false` BEFORE the commit
   (infra-engineer one-line change, then `scripts/check.sh`). `NoSuchEntity`: keep true.
2. Spend (the budget is annual, so year to date):
   `aws ce get-cost-and-usage --profile sc2-admin --region us-east-1 --time-period Start=2026-01-01,End=2026-11-30 --granularity MONTHLY --metrics UnblendedCost --query 'ResultsByTime[].Total.UnblendedCost.Amount' --output text`
   BUDGET-REMAINING-USD = 25 - 7 (temp) - this sum. Fails if Cost Explorer is not
   enabled yet: use the Billing console instead.
3. vCPU quota (B needs 4 x m6g.xlarge = 16 vCPU, all of a 16 quota):
   `aws service-quotas get-service-quota --profile sc2-admin --region us-east-2 --service-code ec2 --quota-code L-1216C47A --query Quota.Value`
   Below 16: stop, B cannot reach its maximum.
4. Bedrock prices: https://aws.amazon.com/bedrock/pricing/ (Claude Haiku 4.5 US profile,
   Titan Text Embeddings V2, us-east-2); compare with the prices in
   `experiments/g-benchmark-capture/config.json`. A higher price: G's 1.15 bound grows.
5. OPEN decision, Neptune (decide BEFORE the commit): the automatic bounds allow about
   14.77 USD worst case (16 NCU x 3 h loader wait 7.72, EMR 4 nodes x 7 h 5.40, other 1.65;
   B config costBasis) against the 10 USD cap; only your manual abort holds 4.75.
   - Keep 16 NCU (fastest load, best chance at 15:00): no change.
   - Or lower: `"neptune_max_ncu": 8` in `infra/environments/dev/data.json` (worst case
     about 10.9) and/or `"neptune_wait_seconds"` in `compute.json` with
     `pipeline_timeout_seconds >= 2700 + 7200 + wait + 1800` (e.g. wait 5400,
     timeout 18000: about 7.4 worst case, est.). Risk: a 100k load that outlasts the wait
     fails B and costs the serving manifest. Changes: infra-engineer (env JSON; the
     tftests use variable defaults, so they stay green; rerun `scripts/check.sh`), and
     experiment-engineer: B `config.json` stop `pinnedNcu` 15.5 -> 7.5 for 8 NCU and the
     costBasis and automatic-bound text, then the manifest's `config-sha256` re-pinned and
     `python3 -I -B experiments/lib/pin.py --check` plus
     `python3 -I -B experiments/analysis/test_experiments.py`. Then `sbt check`.
6. Commit (human). The manifest `commitSha` stays the placeholder `${COMMIT_SHA}`: the
   runner records the real HEAD in each run's meta.json, so nothing is edited after commit.

## 2. Profiles (human, ~/.aws/config, never in the repository) est. 10 min
Before foundation:
```ini
[profile sc2-admin-tf]
credential_process = aws configure export-credentials --profile sc2-admin --format process
region = us-east-2
```
Check (prints 12, no ID): `aws sts get-caller-identity --profile sc2-admin-tf --query 'length(Account)'`.
After the foundation apply (the role exists then):
```ini
[profile sc2-deploy]
role_arn          = arn:aws:iam::<sc2-account-id>:role/scholarchain-dev-deployment
source_profile    = sc2-admin
role_session_name = deploy
region            = us-east-2

[profile sc2-tf]
credential_process = aws configure export-credentials --profile sc2-deploy --format process
region = us-east-2
```
No `duration_seconds`: if sc2-admin is itself a role session, role chaining caps the
session at 1 h and 7200 fails; the CLI and the SDK refresh expired credentials.
Check: `aws sts get-caller-identity --profile sc2-tf --query 'contains(Arn, `scholarchain-dev-deployment`)'`
-> `true` (same with sc2-deploy). Expired login: `aws login --profile sc2-admin`, rerun.
Start Claude Code for Part 2 with `AWS_API_MCP_PROFILE_NAME=sc2-deploy claude` (if the MCP
reports a credential error, restart with sc2-tf), and `TF_VAR_owner` exported if an agent
runs plan.sh.

## 3. Deploy (step 1) pattern per stack, est. times
`export TF_VAR_owner=...` (foundation also `TF_VAR_budget_alert_email=...` and
`TF_VAR_state_bucket_name=scholarchain-tfstate-ae6f1d69`, equal to the backend file).
For each stack S: plan (human, or an agent read-only), review the summary (STATEFUL lines
first, IAM, counts), append `APPROVED-PLAN-SHA256: <PLAN-SHA256 line>` to
`docs/agent-runs/phase-15/human-gate.md`, dry-run, deploy:
```bash
scripts/plan.sh --env dev --stack S [--window on]
scripts/deploy.sh --env dev --stack S --phase 15 --dry-run   # exit 0
scripts/deploy.sh --env dev --stack S --phase 15             # ends ==> [deploy] OK: deployed dev/S at <HEAD>
```
human-gate.md, written once before the first deploy (one line each, plans appended):
`APPROVED-COMMIT: <git rev-parse HEAD>`, `APPROVED-ENVIRONMENT: dev`,
`COST-ESTIMATE-USD: 10` (>= 4.75, the largest manifest, and <= remaining),
`BUDGET-REMAINING-USD: <from 1.2>` (<= 25).
| Stack | Profile | Flags | Expect | est. |
|---|---|---|---|---|
| foundation | sc2-admin-tf | - | admin-changes > 0, "applied with the human's administrator credentials" | 25 min |
| (profiles sc2-deploy, sc2-tf) | - | - | checks above `true` | 5 min |
| data | sc2-tf | `--window on` | Neptune create (20 min) | 35 min |
| compute | sc2-tf | `--window on` (after data: reads the Neptune endpoint) | endpoints, state machine | 15 min |
| app | sc2-tf | no `--serving-manifest` yet (query-service unready, 503) | images built, pushed, digests verified | 55 min |
| observability | sc2-tf | - | alarms, dashboard | 10 min |
If deploy.sh fails: nothing is retried automatically; keep the output, hand it to
deploy-engineer/infra-engineer; a fix means a new commit and new plans. App apply failing
on "has no RUNNING task" or digest: read-only `aws ecs describe-services` first.
Gate items now (agent read-only, sc2-deploy): services healthy, digests (deploy.sh
lines), memory (Container Insights or `AWS/ECS MemoryUtilization`), no critical alarm
(`aws cloudwatch describe-alarms --state-value ALARM --alarm-name-prefix scholarchain-dev-`),
and `scripts/smoke-test.sh --env dev --unauthenticated-only --expect-commit <HEAD>` ->
`result=PASS-UNAUTHENTICATED-ONLY`. The evidence-backed answer comes only after B (5).

## 4. Manifests (step 3, human) est. 10 min, can be done while the app images build
`sha256sum experiments/*/manifest.json`; one `APPROVED-EXPERIMENT-SHA256: <hex>` line per
approved manifest; `scripts/run-experiment.sh --env dev --phase 15 --manifest experiments/b-emr-burst/manifest.json --dry-run` -> exit 0.

## 5. Runs (step 4; B first: it is the run that feeds serving)
Chicken and egg: the app needs a serving manifest from an sc2 pipeline run, and that run
needs the app stack to exist (both exit guards read `/scholarchain/dev/app/ecs/cluster-name`
to scale ECS to 0; without it they print GUARD-FAILED and exit 1). So: app without a
served run (3), B, then the app again with B's manifest. A runs after F (it serves
nothing); this departs from experiments/README.md's A-first order only for the clock.
B (AWS_PROFILE=sc2-deploy; start builds the jars with sbt, about 20 min, est.):
```bash
scripts/run-bounded-pipeline.sh --env dev --phase 15 --snapshot-dir datasets/samples/local/2026-11-24 --neptune-load true --embed-units 8000
scripts/run-experiment.sh --env dev --phase 15 --manifest experiments/b-emr-burst/manifest.json
scripts/run-bounded-pipeline.sh --env dev --finish <run label>
```
Expect `==> PIPELINE-STARTED`, `CLUSTER-ACTIVE`, the services scaled to 0 (queued
embeddings then wait in SQS, 4-day retention), one watcher status line a minute, then
finish `==> SERVING-MANIFEST s3://...` and `==> PIPELINE-FINISHED`. Watcher stops at
220 min while running: rerun the same run-experiment command at once.
Stop conditions (watcher advises, stops nothing): WARN 3.80 USD decide; ABORT at
4.50 USD, 300 min, more than 4 instances, load not started 170 min after start, or the
load 45 min in with the last 10 one-minute NCU maxima >= 15.5.
Abort (copy-paste, no account ID typed):
```bash
SM="$(aws ssm get-parameter --profile sc2-deploy --region us-east-2 --name /scholarchain/dev/compute/pipeline/state-machine-arn --query Parameter.Value --output text)"
aws stepfunctions stop-execution --profile sc2-deploy --region us-east-2 --execution-arn "${SM/:stateMachine:/:execution:}:<run label>"
AWS_PROFILE=sc2-admin scripts/run-bounded-pipeline.sh --env dev --finish <run label>
AWS_PROFILE=sc2-admin aws neptune stop-db-cluster --region us-east-2 --db-cluster-identifier scholarchain-dev-graph
```
(the last only if the bulk load still runs; then rerun the B run-experiment command once
to collect the aborted run).
After B, EMR heartbeat check (agent read-only or human, sc2-deploy):
```bash
LOGS="$(aws ssm get-parameter --profile sc2-deploy --region us-east-2 --name /scholarchain/dev/data/buckets/logs --query Parameter.Value --output text)"
aws s3 ls --profile sc2-deploy --recursive "s3://$LOGS/emr/<cluster id>/steps/" | grep stdout.gz
aws s3 cp --profile sc2-deploy "s3://$LOGS/<key of a pipeline-cli step stdout.gz>" - | zcat | grep 'idle heartbeat'
```
Expect `==> [emr-step] idle heartbeat: touching /emr/metricscollector/isbusy every 60s`
in each pipeline-cli step and no `WARNING: idle heartbeat`.
Serve B, then C at once (C's worker starts draining when the app apply restores desired
counts; chain the commands so C's hold follows within seconds):
```bash
AWS_PROFILE=sc2-tf scripts/plan.sh --env dev --stack app --serving-manifest <uri>
# append its APPROVED-PLAN-SHA256, then:
AWS_PROFILE=sc2-tf scripts/deploy.sh --env dev --stack app --phase 15 && AWS_PROFILE=sc2-deploy scripts/run-experiment.sh --env dev --phase 15 --manifest experiments/c-embedding-backlog/manifest.json
```
At `==> worker released`, second terminal: get the token (experiments/README.md, "API
token", as sc2-admin), then
`AWS_PROFILE=sc2-deploy scripts/smoke-test.sh --env dev --researcher "<author in the 100k snapshot>" --expect-commit <HEAD>`
-> `==> SMOKE ... result=PASS` = the first evidence-backed answer (go/no-go met).
Then G, D, F, A per experiments/README.md (new token before D and G). After the last
run: import, analyze twice, diff (README "After the last run").
After ANY interrupted or failed run: `--finish <label>` (sc2-admin if a cluster is
left), then `aws emr list-clusters --active --profile sc2-admin --region us-east-2 --query 'Clusters[].[Name,Id,Status.State]' --output text`
(expect nothing `scholarchain-dev-*`) and
`aws ecs list-tasks --profile sc2-deploy --region us-east-2 --cluster scholarchain-dev --desired-status RUNNING --query 'length(taskArns)'`.
Watch points: billing console after B; budget mails at 3.5, 7, 10, 14 USD (deny at 14);
Neptune idles at 1 NCU while the window is on (deployment allowance 2.70).

## 6. Temp teardown (step 5, human, plain terminal outside Claude Code)
Only after `result=PASS` above: infra/README.md "Temp teardown" (worktree at 665a705,
`AWS_PROFILE=default`, `SCHOLARCHAIN_PLAN_DIR=~/.scholarchain/plans-temp`, dry run, list
mode, then `SCHOLARCHAIN_CLEANUP_CONFIRM=destroy-dev ... --execute`). It runs terraform:
not while another terraform or sbt runs.

## 7. Clock (est.), human starting about 08:00
ORCHESTRATOR UPDATE: Part 1 finished about 08:50, after two usage-limit stops and a
second `sbt check`. The 08:00 foundation start below has passed. With the same
estimates, a start at 09:00 puts B at about 11:45, so B must take 2 h 20 or less to
reach 15:00 (expected: 3 to 4 h). Full B before 15:00 is unlikely: decide between
options (a), (b) and (c) before the first apply. Option (b) is outside the approved
experiment bounds and needs your explicit approval.

Critical path before B: commit 20 + profiles 15 + foundation 25 + data 35 + compute 15 +
app 55 = about 2 h 45 (observability, gate checks and manifest lines can overlap B or the
image build). After B: finish 5 + app plan and deploy 40 + C hold and smoke 10 = 55 min,
so B must END no later than 14:05.
- B start (jars + run): 3 h 20 expected low -> no later than 10:45; 4 h 20 -> no later
  than 09:45; the 7 h 20 bound cannot fit today.
- Foundation start: no later than 08:00 (B 3 h case); the 4 h case needed 07:00 (passed).
So the go/no-go is at risk even on the best estimate. Options (the human decides):
(a) at the decision point (B not started by 10:45, or not loading Neptune by 12:30)
stop the migration and report, per the go/no-go (finish in temp without Bedrock);
(b) a small serving run first (25k, `--neptune-load true --embed-units 0`, no manifest,
recorded as a deployment run): est. 1 to 1.5 h and 0.6 to 1.0 USD from the 2.70
allowance, answer by about 13:30 if foundation starts at 08:00; B later re-serves 100k;
risk: Neptune then holds both runs' graphs (isolation per run unverified);
(c) skip A (saves 0.70 USD and about 50 min, loses the baseline).
