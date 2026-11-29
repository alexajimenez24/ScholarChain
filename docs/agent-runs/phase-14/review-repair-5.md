# Phase 14 repair round 5, narrowed review

Saved by the orchestrator from the code-reviewer's hand-back (fresh agent).

HARNESS: claude-code
MODEL: sonnet, effort medium (standard tier, .agents/models.json)

**Verdict: CHANGES REQUIRED.** I found no HCL defect that blocks the fix, and no clearly missing action in my spot-check. The required changes are correcting the stale security documentation (F2) and getting the human's informed acceptance of the widening (F1). Fixing F2 changes no policy JSON. If the human accepts F1, the IAM change itself can be planned.

## Findings

**F1. MAJOR (IAM decision for the human). `infra/modules/deployment-iam/main.tf:940-950`. Owner: infra-engineer, decided by the human.**
- **What is new (verified from code and IAM `ForAllValues` semantics):** a `CreateHostedZone` request with no `route53:VPCs` key is now allowed. The deployment role can therefore create public hosted zones with any name, directly by CLI or SDK, not only through Cloud Map.
- **Failure input:** `route53 create-hosted-zone --name anything.example` with no VPC, run as `scholarchain-dev-deployment`.
- **Cost (verified, Route 53 pricing page):** a standard zone is $0.50 per month for the first 25 and $0.10 after that. It is not prorated and is charged at creation. A zone deleted within 12 hours is not charged. Public-zone queries are still billed. Looped creates could pass the $25 cap, up to the account's zone quota (500 per the pricing page's "need more than 500" note).
- **Nothing else limits it (verified):**
  - `aws_iam_role.deployment` (line 505) has no permissions boundary.
  - No statement in `guards` denies any route53 action.
  - The budget stop policy `deny_billable` (`infra/modules/budget-guard/main.tf:125-164`), which the budget action attaches to this role, does not list `route53:CreateHostedZone`. Creation stays possible after the budget trips.
  - I did not check SCPs.
- **What the role can do with a zone it creates:**
  - `ChangeResourceRecordSets` is on `hostedzone/*`, limited to `dev.scholarchain.internal` and `*.dev.scholarchain.internal` (`ForAllValues:StringLike`, pre-existing). A public `example.com` zone therefore gets only its default NS and SOA records from this role. Records are possible only under the namespace name.
  - Pre-existing and unchanged: `HostedZoneReadAndDelete` lets the role read or delete any zone in the account.
  - The role could already create private zones with any name in the project VPC.
- **Tighter scoping:**
  - The Service Authorization Reference (SAR) lists only `route53:VPCs` for `CreateHostedZone`. The Route 53 guide says Route 53 has no tag condition keys. I found no key for zone name or for public versus private. The resource must be `*`.
  - **`aws:CalledVia` / `aws:CalledViaFirst`:** the IAM global-keys page I fetched has no list of supported principals in its text, and no mention of `servicediscovery.amazonaws.com`. I **cannot confirm** that Cloud Map is supported. Do not rely on it.
  - **`aws:ViaAWSService=true`:** the same page says this key is always in the request context, and is true when a service uses forward access sessions. It would stop direct public-zone creation. Whether Cloud Map's asynchronous call uses forward access sessions is **not documented in what I read**. If it does not, the apply fails again, so it is risky in a last round.
  - **Option that does not risk the Cloud Map call:** add `route53:CreateHostedZone` to `deny_billable`, so the budget stop covers it. This acts only after the threshold and is not a hard scope. It is also a budget-guard change the human would apply, and I did not check its size or tests.
- **Needed:** the human explicitly accepts that the role can create public zones, and decides on the `deny_billable` addition.

**F2. MAJOR (unsupported documentation claim). `infra/README.md:222` and `main.tf:923`. Owner: infra-engineer.**
- README line 222 still says `route53:CreateHostedZone` is allowed "(only with `route53:VPCs` = the project VPC)". That is now false.
- The `main.tf:923` comment says "zone membership is limited to the project VPC". That is also now misleading. The new note at lines 927-933 does not say that public zones are allowed.
- **Failure input:** a human approving from the README's IAM scope table.
- **Impact:** they would believe public zones are blocked.
- README lines 230-236 also omit the new `healthcheck/*` grant from the "Narrower than `*`" list. The README is not in the diff.
- **Fix:** state that a request without a VPC is allowed, including public zones, and add the health-check row.

**F3. MINOR (residual risk of the root-cause inference). `main.tf:927-933`. Owner: infra-engineer.**
- **Verified:** the error in `deploy-app-4.txt` is an implicit deny ("no identity-based policy allows") on `CreateHostedZone`, from an asynchronous Cloud Map operation under the role session.
- **Verified:** the old `Null=false` check would fail if the key were absent. With only `ForAllValues`, an absent key passes.
- **Inferred, not proven:** that the key was absent. The Route 53 guide and SAR say `route53:VPCs` applies to `CreateHostedZone`. If the key is present with a value that does not match, the old policy gives the same error and **this diff does not fix it**. The value format matches the guide.
- I did not re-verify the author's live-policy and VPC ID reads.
- I found no better-supported alternative cause. The other documented dependencies (`GetHostedZone`, `ListHostedZonesByName`, `ec2:Describe*` for VPCs and regions) are granted according to the code and the author. `CreateHostedZone` has no region condition.
- **For the human:** since public creation is now open, the kept `ForAllValues` mainly blocks private zones attached to *other* VPCs. It is also the only part of this statement that could still cause the denial. Removing the condition would remove that risk, but it would additionally allow private zones in other VPCs. That is a trade-off for the human; I am not recommending it silently.

**F4. MINOR. `CloudMapHealthCheckCleanup`, `main.tf` about lines 910-922. Owner: infra-engineer.**
- **Verified:** the Cloud Map permissions reference lists Get, Update and Delete health check for `DeregisterInstance` and `UpdateService`. The SAR lists resource type `healthcheck*` for Update and Delete. I did not separately check the Get row's resource type.
- `CreateHealthCheck` is not granted in the new statement. The same reference lists it for `UpdateService` and `RegisterInstance`.
- **Need is doubtful:** the services use `health_check_custom_config` only. The grant exists to meet the "every documented action" requirement.
- **Scope:** `healthcheck/*` lets the role update or delete **any** health check in the account. **Failure input:** `delete-health-check` on an unrelated check, which could affect DNS failover.
- No billable create is granted. I did not verify whether `UpdateHealthCheck` can change any priced option.
- `servicediscovery:UpdatePrivateDnsNamespace` is documented (it also needs `ChangeResourceRecordSets`, already granted). It sits in the project-tag-conditioned statement. I found no issue; I did not fetch the Cloud Map SAR page.

**F5. MINOR (test strength). `deployment_iam.tftest.hcl:122-146`. Owner: infra-engineer (confirm the territory row, since `infra/**` covers this path).**
- Both asserts check what their main claim says, and both pass.
- The first uses `anytrue`. A second, broader `CreateHostedZone` Allow would still pass. Nothing asserts that Associate and Disassociate keep `Null=false` after the split.
- The second checks `UpdatePrivateDnsNamespace` only for presence in any statement, with no Effect, resource or tag-condition check.
- "Never `CreateHealthCheck`" is a literal string search in the edge policy only. `route53:Create*`, `route53:*` or a grant in another policy would pass.

## Missing actions (spot-check)
I found no clear gap by comparing the code with the policy:
- Cloud Map namespace and service create and delete.
- The ECS service with `service_registries`.
- The Application Auto Scaling target and policy, and the target-tracking alarms.
- API Gateway v2 through `apigateway:*` verbs on `apis/*`.
- The SSM write, read, delete and tag actions.
- Observability: it has only metric alarms, a dashboard and SSM data reads. Alarm and dashboard names match the `var.name-*` scopes.

This is a code-level check. I did not fetch the ECS, scaling, API Gateway, SSM, CloudWatch or Cloud Map SAR pages. The ECS caller-side Cloud Map behavior is unverified.

**Policy size:** the existing test asserts that each of the six policies is at most 6,144 characters, and it passed.

STATUS: COMPLETE
OWNER: code-reviewer
WORK ORDER: Narrow adversarial review of the uncommitted `git diff -- infra` at HEAD bc4d671 (phase 14 repair round 5).
FILES CREATED: none
FILES MODIFIED: none
COMMANDS RUN:
- `date -u`, `git status`, `git diff -- infra`, `git log`, and `grep`/`sed` reads of the repo.
- `timeout 150s terraform -chdir=infra/stacks/foundation test`.
- No aws-docs tool was available to me, so I used `curl` with a generic user agent on five public AWS pages: the Route 53 condition-keys guide, the Cloud Map API permissions reference, the SAR Route 53 page, the IAM global condition keys page and Route 53 pricing. I saved them in a new scratchpad directory (my only writes). I also attempted a throwaway `strip.py` redirect in the scratchpad; that command reported no error, and I never used the file.
- Hooks blocked some commands: reads after `cd` into the unresolved temp path, and one command containing arithmetic expansion. I reran them with absolute paths and fixed line ranges.

TEST RESULTS: foundation terraform test, 2 passed and 0 failed (finished 04:20:28Z). I did not run sbt check or check.sh, as instructed.
VALIDATION RESULTS: **REQUEST_CHANGES (CHANGES REQUIRED)**. F1 MAJOR, F2 MAJOR, F3 to F5 MINOR. No CRITICAL.
ASSUMPTIONS: the author's live IAM and VPC reads are accurate.
RISKS: not reviewed:
- Live AWS state, CloudTrail and SCPs.
- The app tests and the check.sh claim.
- A terraform plan.
- The SAR pages listed under "Missing actions".
- Most of the other deployment-iam statements and earlier-round grants.
- The non-infra files in the working tree.

MANUAL ACTION REQUIRED: the human decides on F1 (public-zone creation, the optional `deny_billable` addition, and the F3 trade-off) before signing the foundation plan.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: infra-engineer corrects F2, then the human accepts F1, then the foundation plan and admin apply.
