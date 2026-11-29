"""Experiment G (E is computed from it): run the Phase 09 benchmark question set against
the deployed POST /v1/query in all three retrieval modes (options.retrievalMode: fused,
graph-only, vector-only; retrieval-mode-v1) and save raw answers, retrieved items with
ranks, evidence IDs and latencies. NO scoring.

The loop is per question (all modes, then the next question), so a run that stops early
still holds paired comparisons. A vector-only abstention is a valid captured result.

Ranks: the API returns no rank field. rank is the 1-based position of an item in
GET /v1/explain evidence.scoreComponents, which lists the whole bundle in bundle order
(deterministic, identity, then semantic by score); typeRank counts within one type.

query-service is pinned to ONE task: query records, the audit record and the evidence
index are in memory, so explain and evidence reads must reach the same task."""

import time
import urllib.parse

import api as apimod
import common
from common import Stop, say


def request_body(q, mode):
    """The same mapping the Phase 09 benchmark uses (tests/adversarial/.../
    BenchmarkRuntime.scala `request`), except constraints.metric: the API has no
    rankingMetric field, so the question text alone must carry it."""
    c = q.get("constraints", {})
    cons = {}
    if "windows" not in c:
        lo, _, hi = q["window"].partition("-")
        cons["yearFrom"], cons["yearTo"] = int(lo), int(hi)
    if c.get("topic"):
        cons["topics"] = [c["topic"]]
    if c.get("institution"):
        cons["institutions"] = [c["institution"]]
    body = {"question": q["question"], "options": {"retrievalMode": mode}}
    if cons:
        body["constraints"] = cons
    return body


MODES = ("fused", "graph-only", "vector-only")
RANK_BASIS = "1-based position in explain evidence.scoreComponents (bundle order: deterministic, identity, semantic by score)"


def ranked_items(explain):
    """Bundle order (EvidenceBundle.all) is the retrieval order the API exposes; rank is
    the 1-based position in it, typeRank the position among items of the same type."""
    seen = {}
    items = []
    for i, e in enumerate(explain.get("evidence", {}).get("scoreComponents", []), 1):
        t = e.get("evidenceType")
        seen[t] = seen.get(t, 0) + 1
        items.append({"rank": i, "typeRank": seen[t], "evidenceId": e.get("evidenceId"), "evidenceType": t,
                      "score": e.get("score"), "values": e.get("values")})
    return items


def cited(body):
    ids = []
    for claim in (body.get("answer") or {}).get("claims", []):
        ids += [x for x in claim.get("evidenceIds", []) if x not in ids]
    return ids


def run(ctx):
    aws, out, env, config = ctx.aws, ctx.out, ctx.env, ctx.config
    bench = ctx.benchmark()
    questions = bench["questions"]
    if len(questions) * len(MODES) > config["maxQueries"]:
        raise Stop("%d queries exceed maxQueries %d" % (len(questions) * len(MODES), config["maxQueries"]))
    token = common.api_token(ctx.environ, config["tokenSeconds"])
    client = apimod.Api(env("app/api/endpoint"), token)
    cluster = env("app/ecs/cluster-name")
    url, dlq_url = env("compute/sqs/embedding-queue-url"), env("compute/sqs/embedding-dlq-url")
    depth, dlq = common.queue_depth(aws, url), common.queue_depth(aws, dlq_url)
    if depth["visible"] or depth["inFlight"]:
        raise Stop("the embedding backlog is not drained (%s): the vector indexes are incomplete; finish experiment C first" % depth)
    start = common.now()
    common.set_service(aws, out, cluster, "query-service", 1, 1, 1)
    ready = apimod.wait_ready(client, out, config["probeQuestion"], config["readySeconds"])
    for mode in MODES:
        out.line("modes.jsonl", {"mode": mode, "requested": True, "rankBasis": RANK_BASIS})
    failed, fetched, done = [], set(), {m: 0 for m in MODES}
    spent = 0.0
    for q, mode in [(q, m) for q in questions for m in MODES]:
        qid, tag = q["id"], "%s/%s" % (q["id"], mode)
        stop = None
        if time.monotonic() >= ctx.deadline:
            stop = "time limit reached before %s" % tag
        elif spent >= config["llmBudgetUsd"]:
            stop = "LLM token cost estimate %.2f USD reached the budget before %s" % (spent, tag)
        if stop:
            ctx.summary.update({"llmCostEstimateUsd": round(spent, 4), "failed": failed, "answered200ByMode": done})
            raise Stop(stop)
        req = request_body(q, mode)
        status, headers, body, ms = client.request("POST", "/v1/query", req, {"Idempotency-Key": "g-%s-%s-%s" % (out.run_id, qid, mode)})
        out.line("answers.jsonl", {"questionId": qid, "category": q["category"], "mode": mode, "request": req,
                                   "status": status, "latencyMs": round(ms, 1), "headers": headers, "response": body})
        say("%s status=%s latencyMs=%.0f" % (tag, status, ms))
        if status != 200:
            failed.append(tag)
            if status in (401, 403):
                raise Stop("the API refused the token (%d)" % status)
            code = (body.get("error") or {}).get("code") if isinstance(body, dict) else None
            field = ((body.get("error") or {}).get("details") or {}).get("field", "") if isinstance(body, dict) else ""
            if code == "unsupported_constraint" and "retrievalMode" in field:
                raise Stop("422 unsupported_constraint on %s: the deployed build does not accept this retrieval mode" % field)
            if status == 0 or status >= 500:
                spent += config["priorUsdPerQuery"]  # a model call may have happened
            time.sleep(config["pauseSeconds"])
            continue
        done[mode] += 1
        st, _, explain, _ = client.request("GET", "/v1/explain/%s" % body["queryId"])
        out.line("explain.jsonl", {"questionId": qid, "mode": mode, "status": st, "explain": explain})
        items = ranked_items(explain) if st == 200 else []
        counters = explain.get("counters", {}) if st == 200 else {}
        tin, tout = counters.get("inputTokens"), counters.get("outputTokens")
        # A readable explain without token counts means no model call (an abstention).
        # An unreadable explain is charged the conservative prior.
        if st != 200:
            spent += config["priorUsdPerQuery"]
        elif tin is not None:
            spent += (tin * config["prices"]["llmInputPerMTokUsd"] + (tout or 0) * config["prices"]["llmOutputPerMTokUsd"]) / 1e6
        out.line("retrieved.jsonl", {"questionId": qid, "mode": mode, "explainStatus": st, "rankBasis": RANK_BASIS,
                                     "evidenceIds": (explain.get("evidence") or {}).get("ids", []) if st == 200 else [],
                                     "items": items, "citedEvidenceIds": cited(body)})
        if st != 200:
            failed.append(tag + ":explain")
        want = (cited(body) + [i["evidenceId"] for i in items if i["evidenceId"] not in cited(body)])[: config["maxEvidenceFetch"]]
        for eid in want:
            if eid in fetched:
                continue  # each evidence ID is read once per run
            time.sleep(config["pauseSeconds"])
            es, _, item, ems = client.request("GET", "/v1/evidence/%s" % urllib.parse.quote(eid, safe=""))
            out.line("evidence.jsonl", {"questionId": qid, "mode": mode, "evidenceId": eid, "status": es, "latencyMs": round(ems, 1), "item": item})
            if es == 200:
                fetched.add(eid)
        time.sleep(config["pauseSeconds"])
    time.sleep(config["settleSeconds"])
    end = common.now()
    common.collect_cloudwatch(aws, out, apimod.service_metrics(env, ["query-service"]), start, end)
    summary = {"questions": len(questions), "failed": failed, "readySeconds": ready, "benchmarkVersion": bench["version"],
               "benchmarkSha256": bench["sha256"], "dlqVisibleAtStart": dlq["visible"],
               "llmCostEstimateUsd": round(spent, 4), "answered200ByMode": done, "rankBasis": RANK_BASIS}
    if not all(done.values()):
        ctx.summary.update(summary)
        raise Stop("a retrieval mode has no answered query: %s" % done)
    return summary
