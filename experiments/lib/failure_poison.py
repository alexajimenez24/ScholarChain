"""Experiment F: ONE poison message into the embedding queue.

Why this failure: it touches no stored data, interrupts no service and is deterministic.
The worker cannot parse it, so it never acknowledges it; SQS redelivers it after each
visibility timeout and moves it to the dead-letter queue after maxReceiveCount. A task
stop would only show a replacement task unless a backlog existed, and a backlog exists
only inside experiment C, which it would contaminate.

The runner deletes from the dead-letter queue only the message whose body is exactly the
one it sent (after saving it), so the DLQ alarm clears. Any other message is left."""

import json
import time

import api as apimod
import common
import metrics
from common import Stop, say

WORKER = "embedding-worker"


def poison_body(run_id):
    return json.dumps({"runId": "experiment-f-" + run_id, "document": None}, sort_keys=True)


def run(ctx):
    aws, out, env, config = ctx.aws, ctx.out, ctx.env, ctx.config
    cluster = env("app/ecs/cluster-name")
    url, dlq_url = env("compute/sqs/embedding-queue-url"), env("compute/sqs/embedding-dlq-url")
    start = common.now()
    before, dlq_before = common.queue_depth(aws, url), common.queue_depth(aws, dlq_url)
    if sum(before.values()) or sum(dlq_before.values()):
        raise Stop("the queue and the DLQ must be empty first (queue %s, dlq %s): the poison must be the only message" % (before, dlq_before))
    common.set_service(aws, out, cluster, WORKER, 1, 1, 1)
    common.wait_running(aws, out, cluster, WORKER, 1, 420)
    time.sleep(config["baselineSeconds"])
    body = poison_body(out.run_id)
    sent = aws.call("sqs", "send-message", "--queue-url", url, "--message-body", body)
    injected = common.now()
    out.write_json("poison.json", {"sentAt": common.iso(injected), "messageId": sent.get("MessageId"), "body": body})
    say("poison message sent")
    arrived = None
    limit = time.monotonic() + config["dlqWaitMinutes"] * 60
    while arrived is None and time.monotonic() < min(limit, ctx.deadline):
        time.sleep(config["sampleSeconds"])
        q, d = common.queue_depth(aws, url, soft=True), common.queue_depth(aws, dlq_url, soft=True)
        tasks = common.ecs_sample(aws, out, cluster, "poison").get(WORKER, {})
        out.line("queue-samples.jsonl", {"phase": "poison", "queue": q, "dlq": d["visible"] if d else None})
        say("queue=%s dlq=%s running=%s" % (q, d, tasks.get("running")))
        if d and d["visible"] >= 1:
            arrived = common.now()
    if arrived is None:
        common.collect_cloudwatch(aws, out, metrics.sqs(env("compute/sqs/embedding-queue-name"), env("compute/sqs/embedding-dlq-name")) + metrics.worker(), start, common.now())
        raise Stop("the poison message did not reach the DLQ within %d min" % config["dlqWaitMinutes"])

    got = aws.call("sqs", "receive-message", "--queue-url", dlq_url, "--attribute-names", "All",
                   "--max-number-of-messages", "10", "--wait-time-seconds", "10", "--visibility-timeout", "30")
    removed, receive_count = False, None
    for msg in got.get("Messages", []):
        mine = msg.get("Body") == body
        attrs = {k: v for k, v in msg.get("Attributes", {}).items() if k in ("ApproximateReceiveCount", "SentTimestamp", "ApproximateFirstReceiveTimestamp")}
        out.line("dlq-messages.jsonl", {"mine": mine, "messageId": msg.get("MessageId"), "attributes": attrs, "body": msg.get("Body") if mine else "<not stored>"})
        if mine:
            receive_count = int(attrs.get("ApproximateReceiveCount", 0))
            aws.call("sqs", "delete-message", "--queue-url", dlq_url, "--receipt-handle", msg["ReceiptHandle"])
            out.line("actions.jsonl", {"action": "deleted own poison message from the DLQ"})
            removed = True
        else:
            aws.call("sqs", "change-message-visibility", "--queue-url", dlq_url, "--receipt-handle", msg["ReceiptHandle"], "--visibility-timeout", "0", soft=True)

    time.sleep(config["recoverySeconds"])
    q, d = common.queue_depth(aws, url), common.queue_depth(aws, dlq_url)
    tasks = common.ecs_sample(aws, out, cluster, "recovery").get(WORKER, {})
    out.line("queue-samples.jsonl", {"phase": "recovery", "queue": q, "dlq": d["visible"]})
    alarms = aws.call("cloudwatch", "describe-alarms", "--alarm-name-prefix", env.name + "-", soft=True)
    if alarms is not None:
        out.write_json("alarms.json", [{k: a.get(k) for k in ("AlarmName", "StateValue", "StateUpdatedTimestamp")} for a in alarms.get("MetricAlarms", [])])
    time.sleep(config["settleSeconds"])
    end = common.now()
    common.collect_ecs_events(aws, out, cluster, start)
    common.collect_cloudwatch(aws, out, metrics.sqs(env("compute/sqs/embedding-queue-name"), env("compute/sqs/embedding-dlq-name"))
                              + metrics.worker() + metrics.ecs(cluster, [WORKER]), start, end)
    idem = idempotency_probe(ctx)
    summary = {"injectedAt": common.iso(injected), "deadLetteredAt": common.iso(arrived),
               "secondsToDeadLetter": round((arrived - injected).total_seconds(), 1),
               "approximateReceiveCount": receive_count, "ownMessageRemovedFromDlq": removed,
               "queueAfter": q, "dlqAfter": d, "workerRunningAfter": tasks.get("running"), "apiIdempotency": idem}
    if not removed or sum(q.values()) or tasks.get("running") != 1:
        ctx.summary.update(summary)
        raise Stop("recovery not shown: %s" % json.dumps({"removed": removed, "queue": q, "running": tasks.get("running")}))
    return summary


def idempotency_probe(ctx):
    """Replays one abstaining query (no model call) with the same Idempotency-Key. Skipped,
    and said so, without a token. It shows API idempotency, not worker idempotency."""
    if not ctx.environ.get("SCHOLARCHAIN_SMOKE_TOKEN"):
        return {"status": "skipped: no SCHOLARCHAIN_SMOKE_TOKEN"}
    cluster = ctx.env("app/ecs/cluster-name")
    try:
        client = apimod.Api(ctx.env("app/api/endpoint"), common.api_token(ctx.environ, 900))
        common.set_service(ctx.aws, ctx.out, cluster, "query-service", 1, 1, 1)
        apimod.wait_ready(client, ctx.out, ctx.config["probeQuestion"], ctx.config["readySeconds"])
        rows = []
        for attempt in (1, 2):
            status, headers, body, _ = client.request("POST", "/v1/query", {"question": ctx.config["probeQuestion"]},
                                                      {"Idempotency-Key": "f-" + ctx.out.run_id})
            row = {"attempt": attempt, "status": status, "queryId": body.get("queryId"), "replayed": headers.get("idempotent-replayed")}
            ctx.out.line("idempotency.jsonl", row)
            rows.append(row)
        ok = rows[0]["status"] == 200 and rows[1]["replayed"] == "true" and rows[0]["queryId"] == rows[1]["queryId"]
        return {"status": "replayed" if ok else "not shown", "attempts": rows}
    except Stop as e:
        ctx.out.line("errors.jsonl", {"kind": "idempotency", "error": str(e)})
        return {"status": "not run: %s" % e}
