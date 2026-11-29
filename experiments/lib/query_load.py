"""Experiment D: closed-loop load from this machine at fixed concurrency levels.

Each client sends the next request when the previous one returns. Every client cycles
through config 'mix' (one POST /v1/query, then graph neighbourhood reads), so
query-service (retrieval, ranking, synthesis) and graph-service both get load.
Client latency INCLUDES the network path from this machine to us-east-2 (and TLS on a
new connection). LLM spend is bounded by request caps and a running token estimate."""

import json
import threading
import time
import urllib.parse

import api as apimod
import common
from common import Stop, say


class Budget:
    """Running LLM cost estimate: mean token cost of the sampled explain records (or the
    conservative prior until one exists) times the queries sent."""

    def __init__(self, prices, prior_usd, limit_usd, max_queries):
        self.prices, self.prior, self.limit, self.max_queries = prices, prior_usd, limit_usd, max_queries
        self.queries = 0
        self.sampled = []
        self.lock = threading.Lock()

    def per_query(self):
        return sum(self.sampled) / len(self.sampled) if self.sampled else self.prior

    def estimate(self):
        return self.queries * self.per_query()

    def take(self):
        with self.lock:
            if self.queries >= self.max_queries or (self.queries + 1) * self.per_query() > self.limit:
                return False
            self.queries += 1
            return True

    def sample(self, tokens_in, tokens_out):
        with self.lock:
            self.sampled.append((tokens_in * self.prices["llmInputPerMTokUsd"] + tokens_out * self.prices["llmOutputPerMTokUsd"]) / 1e6)


def explain_row(body):
    c = body.get("counters", {})
    return {
        "stages": body.get("stages", []),
        "graphCalls": [{k: g.get(k) for k in ("stage", "templateId", "millis", "rows", "status")} for g in body.get("graphCalls", [])],
        "latencyMs": c.get("latencyMs"), "inputTokens": c.get("inputTokens"), "outputTokens": c.get("outputTokens"),
        "synthesisAttempts": c.get("synthesisAttempts"), "synthesisFallback": body.get("synthesisFallback"),
        "modelVersion": body.get("versions", {}).get("modelVersion"),
    }


class Level:
    def __init__(self, ctx, client, budget, questions, nodes, clients, spec):
        self.ctx, self.client, self.budget = ctx, client, budget
        self.questions, self.nodes, self.clients, self.spec = questions, nodes, clients, spec
        self.lock = threading.Lock()
        self.sent = {"query": 0, "graph": 0}
        self.recent = []
        self.halt = None
        self.ok_queries = 0

    def note(self, status):
        with self.lock:
            self.recent = (self.recent + [status == 0 or status >= 500])[-self.spec["errorWindow"]:]
            if status in (401, 403):
                self.halt = "auth refused (%d)" % status
            elif len(self.recent) == self.spec["errorWindow"] and sum(self.recent) > self.spec["errorWindow"] * self.spec["maxErrorShare"]:
                self.halt = "error share above %.0f%% over the last %d requests" % (100 * self.spec["maxErrorShare"], self.spec["errorWindow"])

    def next_index(self, kind):
        with self.lock:
            if self.sent[kind] >= self.spec["maxPerLevel"][kind]:
                return None
            self.sent[kind] += 1
            return self.sent[kind] - 1

    def send(self, kind, i):
        if kind == "query":
            status, headers, body, ms = self.client.request("POST", "/v1/query", {"question": self.questions[i % len(self.questions)]})
        else:
            node = urllib.parse.quote(self.nodes[i % len(self.nodes)], safe="")
            status, headers, body, ms = self.client.request("GET", "/v1/graph/nodes/%s/neighbors?pageSize=20" % node)
        row = {"level": self.clients, "kind": kind, "index": i, "status": status, "latencyMs": round(ms, 1),
               "requestId": headers.get("x-request-id")}
        if status != 200:
            row["errorCode"] = (body.get("error") or {}).get("code") if isinstance(body, dict) else None
            row["clientError"] = body.get("clientError") if isinstance(body, dict) else None
        elif kind == "query":
            row["queryId"] = body.get("queryId")
            row["abstained"] = (body.get("answer") or {}).get("abstained")
        self.ctx.out.line("requests.jsonl", row)
        self.note(status)
        if kind == "query" and status == 200:
            with self.lock:
                self.ok_queries += 1
                sample = (self.ok_queries - 1) % self.spec["explainEvery"] == 0
            if sample:
                st, _, ex, ems = self.client.request("GET", "/v1/explain/%s" % body.get("queryId"))
                rec = {"level": self.clients, "queryId": body.get("queryId"), "status": st, "fetchLatencyMs": round(ems, 1)}
                if st == 200:
                    rec.update(explain_row(ex))
                    if rec["inputTokens"] is not None:
                        self.budget.sample(rec["inputTokens"], rec["outputTokens"] or 0)
                self.ctx.out.line("explain-samples.jsonl", rec)
        if status == 429:
            time.sleep(1.0)

    def worker(self, number, end):
        mix = self.spec["mix"]
        step = number
        exhausted = set()
        while time.monotonic() < end and not self.halt:
            kind = mix[step % len(mix)]
            step += 1
            if kind not in exhausted:
                if kind == "query" and not self.budget.take():
                    exhausted.add(kind)
                    self.ctx.out.line("actions.jsonl", {"action": "llm-budget-or-query-cap-reached", "level": self.clients,
                                                        "queries": self.budget.queries, "estimateUsd": round(self.budget.estimate(), 4)})
                else:
                    i = self.next_index(kind)
                    if i is None:
                        exhausted.add(kind)
                    else:
                        self.send(kind, i)
            if exhausted >= set(mix):
                return

    def go(self, seconds, sampler):
        end = time.monotonic() + seconds
        threads = [threading.Thread(target=self.worker, args=(n, end), daemon=True) for n in range(self.clients)]
        for t in threads:
            t.start()
        while any(t.is_alive() for t in threads):
            sampler("level-%d" % self.clients)
            for t in threads:
                t.join(timeout=self.spec["sampleSeconds"] / len(threads))
        for t in threads:
            t.join()


def run(ctx):
    aws, out, env, config = ctx.aws, ctx.out, ctx.env, ctx.config
    load = config["load"]
    cluster = env("app/ecs/cluster-name")
    bench = ctx.benchmark()
    questions = [q["question"] for q in bench["questions"]]
    nodes = bench["nodeIds"]
    need = len(load["levels"]) * (load["levelSeconds"] + load["gapSeconds"]) + config["readySeconds"] + 120
    token = common.api_token(ctx.environ, need)
    client = apimod.Api(env("app/api/endpoint"), token)
    start = common.now()
    for svc in ("query-service", "graph-service"):
        common.set_service(aws, out, cluster, svc, 1, ctx.max_ecs, 1)
    ready = apimod.wait_ready(client, out, config["probeQuestion"], config["readySeconds"], services=("query", "graph"))
    budget = Budget(config["prices"], load["priorUsdPerQuery"], load["llmBudgetUsd"], load["maxQueries"])
    spec = dict(load, sampleSeconds=config["sampleSeconds"])

    def sampler(phase):
        common.ecs_sample(aws, out, cluster, phase)

    levels, halted, peak = [], None, 1
    for clients in load["levels"]:
        if clients > load["maxClients"]:
            raise Stop("level %d is above maxClients %d" % (clients, load["maxClients"]))
        say("level %d clients, at most %ss" % (clients, load["levelSeconds"]))
        level = Level(ctx, client, budget, questions, nodes, clients, spec)
        began = common.now()
        level.go(load["levelSeconds"], sampler)
        rec = {"clients": clients, "startTime": common.iso(began), "endTime": common.iso(), "sent": level.sent,
               "halt": level.halt, "llmCostEstimateUsd": round(budget.estimate(), 4)}
        out.line("levels.jsonl", rec)
        levels.append(rec)
        say("level %d done: %s" % (clients, json.dumps(level.sent)))
        if level.halt:
            halted = "level %d halted: %s" % (clients, level.halt)
            break
        for _ in range(max(1, load["gapSeconds"] // config["sampleSeconds"])):
            sampler("gap")
            time.sleep(config["sampleSeconds"])

    say("idle tail of %d min (scale-in needs sustained low CPU)" % config["scaleInTailMinutes"])
    tail = time.monotonic() + config["scaleInTailMinutes"] * 60
    while time.monotonic() < min(tail, ctx.deadline):
        sampler("tail")
        time.sleep(config["sampleSeconds"])
    time.sleep(config["settleSeconds"])
    end = common.now()
    common.collect_ecs_events(aws, out, cluster, start)
    common.collect_cloudwatch(aws, out, apimod.service_metrics(env, ["query-service", "graph-service"]), start, end)
    with open(out.path("ecs-samples.jsonl"), encoding="utf-8") as h:
        for line in h:
            peak = max(peak, json.loads(line).get("running") or 0)
    summary = {"levels": levels, "readySeconds": ready, "queriesSent": budget.queries,
               "llmCostEstimateUsd": round(budget.estimate(), 4), "llmCostSamples": len(budget.sampled),
               "maxRunningTasksSampled": peak, "scaleOutObserved": peak > 1, "halt": halted,
               "latencyNote": "client-side latency includes the network path from the load machine to us-east-2"}
    if halted:
        ctx.summary.update(summary)
        raise Stop(halted)
    return summary
