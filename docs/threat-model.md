# Threat model

Scope: the ScholarChain data pipeline, query services, AWS account and agent team.
The cloud environment is removed; this describes the design and what was tested.

## Control status

| Status | Meaning |
|---|---|
| TESTED | an automated test or a recorded probe exercises it (offline unless stated) |
| UNTESTED | implemented in code or Terraform, with no test of the behavior found here |
| NOT IMPLEMENTED | does not exist |

No control was penetration-tested, and no service control was exercised against a
running cloud service, because no deployed service ever ran.
"TESTED" suites passed in the `sbt` gate of the Phase 17 replay
([record 04](agent-runs/phase-17/replay/d1/04-scripts-check.txt)), which also reports
157 skipped tests: 7 adversarial rag benchmark and workflow-gate suites that need the
git-ignored 25k run, so only their structural tests ran
([test report](agent-runs/phase-17/test-report.md)).
The status of each row comes from test names and phase records, not from a new
security review.

Assets: AWS credentials and the $25 budget, graph and metric integrity, evidence
provenance, gold labels, and the repository's control plane.

## Prompt injection

Attackers: text in a user question, or in a paper title or abstract.

| Control | Status | Evidence |
|---|---|---|
| User text never becomes Cypher or an AWS operation; allowlisted query templates | TESTED | [phase-09 gate](agent-runs/phase-09/human-gate.md); `NeptuneSuite` "a tampered query is not allowlisted" |
| Retrieved text sanitized (`untrusted-text-v1`), bounded, marked `untrusted-data` | TESTED | `SemanticContextSuite` "prompt injection in retrieved text stays data" |
| Claims and figures checked against authoritative evidence (`claim-verifier-v3`) | TESTED with a scripted model | `WorkflowSuite`, `WorkflowGateSuite` injection tests |
| Resistance of a real model | UNTESTED | no LLM call was ever made by the deployed system |

Residuals: sanitizing does not stop the words of an injection
([rag notes](../modules/rag/MODULE.md)).
Free model text, including the summary, can state a false number; it is labeled
`UNVERIFIED interpretation`, not removed
([step 0b](agent-runs/phase-17/replay/step-0b/README.md)).
K13 name and topic matching weaknesses stay open.

## Data poisoning

Attackers: a tampered or wrong source record, upload or vector.

| Control | Status | Evidence |
|---|---|---|
| SHA-256 and size of each snapshot file checked before create-only upload | UNTESTED here (script check) | [run-bounded-pipeline.sh](../scripts/run-bounded-pipeline.sh) |
| Parser rejects bad records with counted reasons; block and team caps | TESTED | `tests/adversarial/.../hadoop` suites |
| Identifier conflicts are CONFLICT, never silently merged; the adjudicator cannot create identifiers | TESTED | [phase-05 gate](agent-runs/phase-05/human-gate.md) |
| Spark invariants; status INVARIANT_FAILURES must not be loaded | TESTED | [spark-jobs.md](spark-jobs.md) |
| Loader refuses a changed export, row-count mismatch or conflicting duplicate | TESTED | `PipelineCliSuite`, `NeptuneSuite`, `LoaderSuite` |
| Detection of false but well-formed records | NOT IMPLEMENTED | - |

Residuals: upstream sources are trusted for content; no upstream SHA-256 exists for the
DBLP dump (its MD5 matched).
Planting text in the vector store was not tested (no documented API).
The Phase 16 graph check found 849 orphan institution nodes and 1,203 same-name
researcher cases on one work, causes not established
([evaluation](evaluation.md#group-2-graph-correctness)).
Entity-resolution rejections are effectively unmeasured.

## Credential exposure

| Control | Status | Evidence |
|---|---|---|
| Deny rules on reading `.env`, keys, tfvars, state and credential files | TESTED by a human probe for `.env`; other patterns UNTESTED here | [settings.json](../.claude/settings.json), [phase-11 gate](agent-runs/phase-11/human-gate.md) |
| Pre-commit gate rejects secret files and some key and token patterns | UNTESTED here | [pre-commit](../.agents/githooks/pre-commit) |
| Service JWT checks: RS256, key ID, issuer, audience, expiry, `token_use`, scope | TESTED with local keys | `CommonSuite`, `JwtClaimsSuite` |
| Tokens, secrets and exception text kept out of bodies and logs | TESTED | `CommonSuite` |
| Cognito, JWKS fetch and the API Gateway authorizer at run time | UNTESTED | applied in Phase 14, never exercised by a request |
| Secrets only from Secrets Manager or `${VAR}`; no value in `.mcp.json` | UNTESTED rule | [AGENTS.md](../AGENTS.md) |

Residuals: the Cognito client secret is in the encrypted Terraform state.
A JWKS fetch failure gives 401 instead of 503 (B-17).
A guard residual (K02) was closed in Phase 11, but disguised commands can still get
past the guard (below).
No `scholarchain-readonly` profile was created; agent live checks in Phase 14 used the
deployment role, and the human ran some diagnostics with administrator credentials.
The human accepted the owner tag (the student's name) staying in plan and deploy
evidence.
The `github` MCP server's authorization header is badly formatted, so it does not
connect.

## Over-permission

| Control | Status | Evidence |
|---|---|---|
| Deployment role and permission boundaries; workload roles deny EMR, Step Functions and PassRole | TESTED by Terraform mock-provider tests and review, not by live denial tests | [record 06](agent-runs/phase-17/replay/d1/06-terraform-validate-test.txt), [phase-12 review](agent-runs/phase-12/review-report-04.md) |
| Security groups with no CIDR ingress; S3 public access blocked | UNTESTED live | [security groups](../infra/modules/security-groups/main.tf), [data lake](../infra/modules/data-lake/main.tf) |
| Agent tool fences and write territories | TESTED for file tools | [agents.md](agents.md), `test_guard_ownership.py` |

Phase 14 accepted risks, not tightened afterwards as far as the Phase 15 record shows
([phase-14 gate](agent-runs/phase-14/human-gate.md)):

- The deployment role can create hosted zones **without a VPC condition**.
- It can **read, update and delete any Route 53 health check**.
- `cognito-idp:DescribeUserPoolDomain` is granted on `*`.
- The Cloud Map `GetOperation` and `GetNamespace` reads are **untagged**.
- Some foundation plans and diagnostics used administrator credentials.
- The Phase 14 review minors stay unrepaired (3, 4, 3 and 3 over four repair rounds).

Other recorded residuals:

- IAM does not bound EMR cluster size: the pipeline route lets the deployment role
  change the state machine definition and start it.
  The human accepted this ([phase-12 gate](agent-runs/phase-12/human-gate.md)).
- A `Resource "*"` remains in the EMR permission boundary (accepted).
- Shell writes do not pass the ownership hook; review and git diff are the backstop.
- Auto-allowed `terraform plan` can run a `data "external"` program (B-21).
- Under Codex the tool and MCP fences are instruction-only; Codex is out of scope.
- Evidence read is not scoped to the caller: any holder of `evidence.read` can read any
  indexed item ([API](api.md#authentication)).

## Denial of service and cost exhaustion

| Control | Status | Evidence |
|---|---|---|
| Body, question, option, depth and page bounds | TESTED | service and planner suites |
| Per-attempt timeout, bounded retries, circuit breaker, bounded job and record stores | TESTED | `CommonSuite`, `QueryServiceSuite` |
| API Gateway throttle, rate 10 and burst 20 | UNTESTED | [edge.tf](../infra/stacks/app/edge.tf), [app variables](../infra/stacks/app/variables.tf) |
| Caps: EMR 4 instances, ECS 1 to 3 tasks, Neptune 1 to 8 NCU, pipeline 4 h, EMR idle stop 30 min | the 4 h cap acted once in the cloud; others mostly UNTESTED live | [INC-001](incidents/INC-001.md) |
| Budget alerts and deny action | **did not work in sc2**; the deny does not cover Bedrock spend | [phase-15 gate](agent-runs/phase-15/human-gate.md) |
| Load or abuse testing, WAF | NOT IMPLEMENTED (experiment D never ran; no WAF resource) | `load-tests/` is empty |

Residuals: a timed-out pipeline skips cluster termination, and the loader did not exit
on out-of-memory; the INC-001 controls are proposed, not implemented.
A second stop signal can end the run scripts before the EMR check and ECS scale-down.
If the one cluster-name lookup fails, the scale-downs are affected
([phase-13 gate](agent-runs/phase-13/human-gate.md)).
K14 and K15 (cancelled requests, silent worker loop, eviction race, untrimmed evidence
index, unbounded metric dimension) and R-4 (deterministic failures give a retryable
502) stay open.

## Destructive commands

| Control | Status | Evidence |
|---|---|---|
| `guard-dangerous.sh` blocks apply and destroy, cleanup, force-push, destructive and secret-reading AWS commands; fail-closed parsing and a deadline | TESTED, with one failing case below | [record 03](agent-runs/phase-17/replay/d1/03-guard-dangerous-probe.txt) |
| Three safe probes in a live session | TESTED, all blocked (Phase 11, human) | [phase-11 gate](agent-runs/phase-11/human-gate.md) |
| Permission deny rules | TESTED in part | [settings.json](../.claude/settings.json) |
| Apply only through `deploy.sh` with a signed plan hash | TESTED offline | `scripts/` guard tests in record 04 |
| `force_destroy = false` on data-lake buckets | UNTESTED by a test; buckets were retained at cleanup | [data lake](../infra/modules/data-lake/main.tf) |

**The guard is not a sandbox. Open residuals:**

- R5-1, R5-2, R5-3 (CRITICAL): commands split with a backslash; command names built
  with braces, wildcards or variables; `compgen -W` running code.
- R5-4 (a zero deadline disables the guard's timer) and T-4 (two ways to write to
  protected build inputs).
- A file written earlier and then run is unseen; paths built at run time are not
  resolved; `xargs -I{} sh -c` puts file names into code
  ([phase-11 carried items](agent-runs/phase-11/carried-items.md),
  [STATUS.md](../STATUS.md), open CARRY list).
- K01: quote splitting and unlisted writers pass the `human-gate.md` check.
  A shell write that does not name the file literally is not blocked.
- False blocks exist too (K04, S-4).
- One test case **fails in a fresh copy before any sbt run**:
  `find . -type d -name target -exec rm -rf {} +` is allowed there
  ([replay record](agent-runs/phase-17/replay/d1/README.md)).
  The guard collects protected names from the live `project/` tree (also `~/.sbt` and
  `~/.ivy2`), so it blocks this only when `project/target` or another such `target`
  exists ([final review](agent-runs/phase-17/review-report.md), finding 1).
  MINOR, open, owner factory-engineer.
- A hook that times out or exits 1 lets the tool call proceed (Claude Code 2.1.332
  probe, [agents.md](agents.md) section 1), so the guard must decide in time.

R5-1 to R5-3 commands still reach a permission prompt, the second layer recorded by
the human.
In Phase 12 an agent used `awk` after a blocked `grep`; the guard blocked that too
([phase-12 gate](agent-runs/phase-12/human-gate.md)).

## Provenance tampering

| Control | Status | Evidence |
|---|---|---|
| Run IDs derived from inputs and settings; a different logic version for the same run and stage is a conflict | TESTED | `StorageSuite`, `LoaderSuite` |
| Content-addressed keys; hashes rechecked on read; write-once manifests; a manifest whose name is not its hash is refused | TESTED on fakes and stubs | `StorageSuite`, `PipelineCliSuite` |
| Vector `textSha256` checked against the fetched text | TESTED | `SemanticContextSuite` |
| Plan SHA-256 signed in the human gate and checked twice by `deploy.sh` | TESTED offline; used in Phase 14 | [phase-14 gate](agent-runs/phase-14/human-gate.md) |
| Experiment raw files append only; Phase 16 SHA-256 freeze | verified for Phase 16 | [frozen list](agent-runs/phase-16/frozen-raw.sha256), [phase-16 gate](agent-runs/phase-16/human-gate.md) |
| `human-gate.md` and gold labels human-only | TESTED for file tools; shell residuals above | [agents.md](agents.md) section 1 |
| Cryptographic signing of evidence, manifests or commits; S3 Object Lock | NOT IMPLEMENTED | - |

Residuals: whoever can write a store and its manifest can make them consistent again,
because hashes are not signed.
The server-side round trip of the S3 hash header is unverified
([service limits](service-limits.md)).
Some frozen inputs exist only on the build machine.
Two Phase 15 records disagree with raw data and are kept with corrections
([phase-16 gate](agent-runs/phase-16/human-gate.md)).

## Priorities if the system were rebuilt

Close R5-1 to R5-3; make the loader fail fast and terminate on `TIMED_OUT`; tighten
the Route 53 and health-check grants; verify budget alerts before any run.
None of this is implemented.
