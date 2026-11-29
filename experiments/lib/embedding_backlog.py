"""Experiment C: drain the embedding backlog that experiment B's pipeline enqueued.

Nothing is enqueued here. The backlog is what the pipeline's enqueue-embeddings step sent
(--embed-units 8000). The runner holds the embedding worker at 0 tasks, records the
backlog and a baseline, releases the worker with autoscaling 1..max, and samples queue
depth and task counts until the queue is empty."""

import time

import common
import metrics
from common import Stop, say

WORKER = "embedding-worker"


def stop_reason(history, stop):
    """Pure. history: [(monotonic seconds, remaining, dlq)] since the release."""
    t, remaining, dlq = history[-1]
    if dlq >= stop["maxDlqMessages"]:
        return "dead-letter queue holds %d messages (limit %d)" % (dlq, stop["maxDlqMessages"])
    older = [r for (ts, r, _) in history if t - ts >= stop["noProgressMinutes"] * 60]
    if older and remaining > 0 and remaining >= older[-1]:
        return "no progress for %d minutes (%d messages remain)" % (stop["noProgressMinutes"], remaining)
    return None


def run(ctx):
    aws, out, env, config = ctx.aws, ctx.out, ctx.env, ctx.config
    cluster = env("app/ecs/cluster-name")
    url, dlq_url = env("compute/sqs/embedding-queue-url"), env("compute/sqs/embedding-dlq-url")
    cap = ctx.max_ecs
    start = common.now()
    arrived = common.queue_depth(aws, url)
    out.line("queue-samples.jsonl", {"phase": "arrival", "queue": arrived})
    say("backlog on arrival %s" % arrived)

    common.set_service(aws, out, cluster, WORKER, 0, cap, 0)
    common.wait_running(aws, out, cluster, WORKER, 0, 420)
    held = common.queue_depth(aws, url)
    dlq0 = common.queue_depth(aws, dlq_url)["visible"]
    backlog = held["visible"] + held["inFlight"] + held["delayed"]
    out.line("queue-samples.jsonl", {"phase": "held", "queue": held, "dlq": dlq0})
    if backlog == 0:
        raise Stop("the queue is empty: nothing to drain (did experiment B run with --embed-units 8000, and was the worker already drained?)")
    if backlog > config["maxBacklogMessages"]:
        raise Stop("backlog %d is above the bound %d (the Phase 08 chunk count)" % (backlog, config["maxBacklogMessages"]))
    for _ in range(config["baselineSamples"]):
        out.line("queue-samples.jsonl", {"phase": "baseline", "queue": common.queue_depth(aws, url, soft=True), "dlq": dlq0})
        common.ecs_sample(aws, out, cluster, "baseline")
        time.sleep(config["sampleSeconds"])

    released = common.now()
    common.set_service(aws, out, cluster, WORKER, 1, cap, 1)
    say("==> worker released: the drain is being measured")
    history, empty, max_running, drained_at, why = [], 0, 0, None, None
    last = (backlog, dlq0)
    while why is None and drained_at is None:
        q = common.queue_depth(aws, url, soft=True)
        d = common.queue_depth(aws, dlq_url, soft=True)
        tasks = common.ecs_sample(aws, out, cluster, "drain").get(WORKER, {})
        max_running = max(max_running, tasks.get("running") or 0)
        if q is not None and d is not None:
            last = (q["visible"] + q["inFlight"] + q["delayed"], d["visible"])
            out.line("queue-samples.jsonl", {"phase": "drain", "queue": q, "dlq": last[1]})
            history.append((time.monotonic(), last[0], last[1]))
            empty = empty + 1 if last[0] == 0 else 0
            if empty >= config["emptySamples"]:
                drained_at = common.now()
            else:
                why = stop_reason(history, config["stop"])
            say("remaining=%d dlq=%d desired=%s running=%s" % (last[0], last[1], tasks.get("desired"), tasks.get("running")))
        if why is None and drained_at is None:
            if time.monotonic() >= ctx.deadline:
                why = "time limit reached with %d messages remaining" % last[0]
            else:
                time.sleep(config["sampleSeconds"])

    if drained_at and max_running > 1:
        say("scale-out seen (running %d): watching for scale-in for %d min" % (max_running, config["scaleInTailMinutes"]))
        tail = time.monotonic() + config["scaleInTailMinutes"] * 60
        while time.monotonic() < min(tail, ctx.deadline):
            common.ecs_sample(aws, out, cluster, "tail")
            time.sleep(config["sampleSeconds"])

    time.sleep(config["settleSeconds"])
    end = common.now()
    common.collect_ecs_events(aws, out, cluster, start)
    specs = (metrics.sqs(env("compute/sqs/embedding-queue-name"), env("compute/sqs/embedding-dlq-name"))
             + metrics.worker() + metrics.ecs(cluster, [WORKER]) + metrics.bedrock()
             + metrics.dynamodb([env("data/dynamodb/run-ledger")]))
    common.collect_cloudwatch(aws, out, specs, start, end)
    summary = {
        "backlogOnArrival": arrived, "backlogHeld": backlog, "releasedAt": common.iso(released),
        "drainedAt": common.iso(drained_at) if drained_at else None,
        "drainSeconds": round((drained_at - released).total_seconds(), 1) if drained_at else None,
        "maxRunningTasks": max_running, "scaleOutObserved": max_running > 1,
        "dlqBefore": dlq0, "dlqAfter": last[1], "stopReason": why,
    }
    if why:
        ctx.summary.update(summary)
        raise Stop(why)
    return summary
