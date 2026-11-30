# Phase 15 human gate

APPROVED-COMMIT: 383004d7aad4b7986af1f94cdd9b61e23453ade0
APPROVED-ENVIRONMENT: dev
COST-ESTIMATE-USD: 6.00
BUDGET-REMAINING-USD: 6.00
APPROVED-PLAN-SHA256: 16be55dc55e729c83ad197eeab4f85e53f816aca472f61eb5c2356d78f48703c
APPROVED-PLAN-SHA256: 1065fb29a2b92edfecde1eb262c5438e54712b5741418448e40bf4dc203860e0
APPROVED-PLAN-SHA256: 1065fb29a2b92edfecde1eb262c5438e54712b5741418448e40bf4dc203860e0
APPROVED-PLAN-SHA256: afd7a2d3711caa1eb5e2b8033300c9ca35025046a030468afee3cf238d09956f
APPROVED-EXPERIMENT-SHA256: bfb4f97929827b8fd88fcbc7de6284a8922451676becf408c26fdc2a4d0e6090

## Phase 15 decision

Phase 15 is closed as **partial**. Of the experiments, only B ran, and it failed (TIMED_OUT). It still provides the gate's scaling evidence: an EMR scale-out and scale-in with synchronized UTC timestamps. Raw data from every run, including the failed ones, is preserved. Costs and limits are stated. Every failure is reported in agent-report.md and findings-b.md. A, C, D, E, F and G were not run, and none of the Phase 14 deployment checks were met in sc2. Each one is recorded with its cause.

## Why the deployment moved to a second account

In the Phase 14 account ("temp"), every Bedrock call failed with `authorizationStatus NOT_AUTHORIZED`. AWS Support said authorization would take 2–3 business days, which is after the deadline. A second account in the same organization ("sc2") was already authorized. Before switching, I checked it read-only: Haiku 4.5 answered through `us.anthropic.claude-haiku-4-5-20251001-v1:0`, and Titan Text Embeddings V2 answered. Phase 15 then deployed fresh in sc2, under the same environment name `dev` in us-east-2. I tore temp down tonight with `scripts/cleanup.sh`, run from a git worktree checked out at the Phase 14 commit, whose backend still points at temp's state bucket.

## Part 1 (offline, overnight) and my decisions

All Part 1 changes went into five commits, ending at 383004d:
- the image directory permissions fix, plus a package-time check that runs each image as uid 10001;
- retrieval modes in the API, and the smoke-answer fixes;
- infrastructure for sc2: the new state backend, an $18 budget with the deny at $14, Neptune at most 8 NCU, a 2 h loader wait and a 4 h pipeline cap, the ECS read and EMR cleanup-role permissions plus the dependent-actions sweep, the duplicate-start guard, LLM on, and 3072 MiB for the query service;
- the experiment manifests, runners and analysis;
- the docs.

Before the commit I lowered the cost limits, from 16 NCU and longer waits, so that a run I couldn't watch during my shift had a bounded worst case. I accepted the owner tag (my name) in raw data and plan files. I reordered the run so that only foundation, data and compute went before B, because I was away from 11:30 to 20:00.

## Experiment B (run-20261129t161529z-383004d, 100k snapshot 2026-11-24)

- Hadoop, entity resolution and Spark completed on EMR. Spark took 68 minutes.
- **EMR scaled out from 3 to 4 instances**: the fourth was created at 10:26:59 CST and ready at 10:29:35. **It scaled back in to 3** at 11:58:58, when the instance group was resized. The extra node was ready for only about 77 s of the Hadoop step, and CloudWatch returned no data on requested capacity, so the capacity-over-time evidence is thin.
- neptune-load started at 12:57. The loader ran out of Java memory and logged no load ID. Neptune storage barely changed, so the graph is very probably not loaded. The 4 h cap ended the run at 14:15 (TIMED_OUT). load-dynamo and the embedding enqueue never ran.
- The timed-out run skips its cluster-termination step, and the cluster sat in WAITING. From my phone, I terminated it at about 14:25, before the 30-minute idle limit would have.
- The collector's `aws emr list-instance-groups` call does not exist in my AWS CLI, so the per-group requested and running counts are missing. The 3 → 4 → 3 evidence comes from the per-instance list instead.

After B's results, I decided against any rerun. The loader's out-of-memory failure means a rerun would probably fail the same way, and the remaining budget and time did not allow it.

## Budget

The sc2 budget alerts were not working, so nothing protected spending automatically. I checked the management account's bill by hand: $16.11 combined for both accounts at 21:09 on 2026-11-29, with usage still lagging. My working estimate of real spend at that point was about $18–19, and I set the gate lines to $6.00 remaining. The final total will be read from the bill on 2026-11-30 and recorded in Phase 17.

## Cleanup

- **sc2:** torn down at about 23:10. Direct checks show no Neptune cluster, VPC endpoint, NAT gateway, VPC, active EMR cluster, DynamoDB table or ECS cluster. The kept items are the data-lake buckets, the artifact and RAG buckets, and the state bucket, which holds evidence and costs only storage. A first run of the foundation destroy hit a DeleteConflict on the budget deny policy, an IAM timing race; the rerun completed. The tagging index still listed deleted resources for some minutes afterwards.
- **temp:** torn down tonight with cleanup.sh from the Phase 14 worktree.

## Carried to Phase 16 and 17 (limitations)

1. The Neptune loader (PipelineCli on the EMR node) runs out of memory at 100k.
2. A timed-out pipeline skips cluster termination.
3. The collector's list-instance-groups call does not exist in the CLI, and no requested-capacity metrics were captured.
4. The budget alerts were not set up correctly, and the budget deny does not cover the app's Bedrock spend.
5. The embedding worker scales on CPU, not on queue backlog.
6. Bedrock is authorized in sc2, but the app was never deployed there, so no LLM or embedding call was made in the deployed system.
7. STATUS.md and versions.md were not updated after B. The reviewer's 8 minor findings on agent-report.md were not repaired.
8. The orchestrator ran on Sonnet, below the tier the matrix calls for.
