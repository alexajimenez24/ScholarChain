"""Builds every Phase 15 table (CSV) and plot (SVG) from raw data only.

Python standard library only (no venv needed). Output is a pure function of the raw
files: no clock, no network, sorted iteration, so two runs give identical bytes.
Every run folder is listed, failed ones included; anything expected and absent is
written to missing.csv and shown as an empty cell, never as zero.

Usage: python3 -I -B experiments/analysis/analyze.py [--raw-root experiments] [--out experiments/derived]"""

import argparse
import csv
import datetime as dt
import html
import json
import math
import os
import sys

EXPECTED = {
    "a-emr-baseline": ["meta.json", "run-end.json", "capacity-samples.jsonl", "execution-history.json", "cloudwatch.json"],
    "b-emr-burst": ["meta.json", "run-end.json", "capacity-samples.jsonl", "execution-history.json", "cloudwatch.json"],
    "c-embedding-backlog": ["meta.json", "run-end.json", "queue-samples.jsonl", "ecs-samples.jsonl", "scaling-activities.json", "cloudwatch.json"],
    "d-query-load": ["meta.json", "run-end.json", "requests.jsonl", "levels.jsonl", "explain-samples.jsonl", "ecs-samples.jsonl", "scaling-activities.json", "cloudwatch.json"],
    "f-poison-message": ["meta.json", "run-end.json", "poison.json", "queue-samples.jsonl", "dlq-messages.jsonl", "cloudwatch.json"],
    "g-benchmark-capture": ["meta.json", "run-end.json", "modes.jsonl", "answers.jsonl", "explain.jsonl", "retrieved.jsonl", "evidence.jsonl", "cloudwatch.json"],
}
# SemanticContext.scala: the descriptive (vector-retrieved) evidence types.
DESCRIPTIVE = {"SEMANTIC_PROFILE", "TEXT_CHUNK"}


def ts(v):
    if isinstance(v, (int, float)):
        return dt.datetime.fromtimestamp(v, dt.timezone.utc)
    return dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))


def percentile(values, p):
    """Nearest-rank percentile; None for no data."""
    if not values:
        return None
    s = sorted(values)
    return s[max(0, math.ceil(p / 100.0 * len(s)) - 1)]


class Run:
    def __init__(self, ident, name, path, missing):
        self.ident, self.name, self.path, self.missing = ident, name, path, missing

    def gap(self, what, why):
        self.missing.append([self.ident, self.name, what, why])

    def json(self, name):
        try:
            with open(os.path.join(self.path, name), encoding="utf-8") as h:
                return json.load(h)
        except FileNotFoundError:
            return None
        except ValueError as e:
            self.gap(name, "unreadable JSON: %s" % e)
            return None

    def lines(self, name):
        rows = []
        try:
            with open(os.path.join(self.path, name), encoding="utf-8") as h:
                for n, line in enumerate(h, 1):
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        self.gap(name, "line %d is not JSON (truncated run?)" % n)
        except FileNotFoundError:
            pass
        return rows


def write_csv(out, name, header, rows):
    with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(header)
        w.writerows([["" if c is None else c for c in r] for r in rows])


def svg(out, name, title, series, ylabel):
    """series: [(label, [(seconds, value)])]. A step line per series; no data, no file."""
    series = [(label, pts) for label, pts in series if pts]
    if not series:
        return False
    w, h, left, top, bottom, right = 900, 360, 70, 40, 40, 210
    xmax = max(1.0, max(x for _, p in series for x, _ in p))
    ymax = max(1.0, max(y for _, p in series for _, y in p))
    colors = ("#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b")

    def px(x):
        return left + (w - left - right) * x / xmax

    def py(y):
        return h - bottom - (h - top - bottom) * y / ymax

    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12">' % (w, h),
         '<rect width="100%" height="100%" fill="white"/>',
         '<text x="%d" y="22" font-size="14">%s</text>' % (left, html.escape(title))]
    for i in range(5):
        y = ymax * i / 4
        p.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#ddd"/>' % (left, py(y), w - right, py(y)))
        p.append('<text x="%d" y="%.1f" text-anchor="end">%.6g</text>' % (left - 6, py(y) + 4, round(y, 2)))
        x = xmax * i / 4
        p.append('<text x="%.1f" y="%d" text-anchor="middle">%.1f min</text>' % (px(x), h - bottom + 18, x / 60.0))
    p.append('<text x="14" y="%d" transform="rotate(-90 14 %d)" text-anchor="middle">%s</text>' % (h // 2, h // 2, html.escape(ylabel)))
    for i, (label, pts) in enumerate(series):
        c = colors[i % len(colors)]
        d = "M%.1f %.1f" % (px(pts[0][0]), py(pts[0][1])) + "".join(" H%.1f V%.1f" % (px(x), py(y)) for x, y in pts[1:])
        p.append('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (d, c))
        p.append('<text x="%d" y="%d" fill="%s">%s</text>' % (w - right + 8, top + 16 * i + 10, c, html.escape(label)))
    p.append("</svg>\n")
    with open(os.path.join(out, name), "w", encoding="utf-8") as fh:
        fh.write("\n".join(p))
    return True


def rel(rows, key):
    """[(seconds since the first row, value)] of the rows that have the value."""
    got = [(ts(r["ts"]), key(r)) for r in rows]
    got = [(t, v) for t, v in got if v is not None]
    if not got:
        return []
    t0 = got[0][0]
    return [((t - t0).total_seconds(), v) for t, v in got]


def discover(raw_root, missing):
    runs = []
    for ident in sorted(EXPECTED):
        base = os.path.join(raw_root, ident, "raw")
        names = sorted(n for n in os.listdir(base) if os.path.isdir(os.path.join(base, n))) if os.path.isdir(base) else []
        if not names:
            missing.append([ident, "-", "run", "no raw run exists"])
        for n in names:
            r = Run(ident, n, os.path.join(base, n), missing)
            for f in EXPECTED[ident]:
                if not os.path.isfile(os.path.join(r.path, f)):
                    r.gap(f, "file absent")
            cw = r.json("cloudwatch.json")
            if cw:
                for k in cw.get("failedToPull", []):
                    r.gap("cloudwatch:" + k, "pull failed")
                with_data = {s["key"] for s in cw.get("series", []) if s.get("values")}
                unverified = {s["key"]: s.get("nameVerified") for s in cw.get("series", [])}
                for k in cw.get("requested", []):
                    if k not in with_data:
                        r.gap("cloudwatch:" + k, "no datapoints%s" % (" (metric name not verified offline)" if unverified.get(k, "no") == "no" else ""))
            for e in r.lines("errors.jsonl"):
                r.gap("errors.jsonl:" + e.get("kind", "?"), e.get("error", ""))
            runs.append(r)
    return runs


def table_runs(runs, out):
    rows = []
    for r in runs:
        m, e = r.json("meta.json") or {}, r.json("run-end.json") or {}
        rows.append([r.ident, r.name, e.get("status", "no run-end (killed or incomplete)"), e.get("error"), m.get("commitSha"),
                     m.get("snapshot"), m.get("region"), m.get("startTime"), e.get("endTime")])
    write_csv(out, "runs.csv", ["experiment", "runId", "status", "error", "commitSha", "snapshot", "region", "startTime", "endTime"], rows)


def table_pipeline(runs, out):
    stages, instances, costs, caps = [], [], [], []
    for r in runs:
        if r.ident not in ("a-emr-baseline", "b-emr-burst"):
            continue
        label = (r.json("run-end.json") or {}).get("summary", {}).get("pipelineRun")
        hist = r.json("execution-history.json")
        if hist:
            entered = {}
            for e in hist.get("events", []):
                if "stateEnteredEventDetails" in e:
                    entered[e["stateEnteredEventDetails"]["name"]] = ts(e["timestamp"])
                if "stateExitedEventDetails" in e:
                    n = e["stateExitedEventDetails"]["name"]
                    if n in entered:
                        stages.append([r.ident, r.name, label, n, (ts(e["timestamp"]) - entered[n]).total_seconds()])
        emr = os.path.join(r.path, "emr")
        for cid in sorted(os.listdir(emr)) if os.path.isdir(emr) else []:
            data = r.json("emr/%s/instances.json" % cid) or {}
            for i in data.get("Instances", []):
                tl = i.get("Status", {}).get("Timeline", {})
                a, b, c = (ts(tl[k]) if tl.get(k) is not None else None for k in ("CreationDateTime", "ReadyDateTime", "EndDateTime"))
                instances.append([r.ident, r.name, cid, i.get("Ec2InstanceId"), i.get("InstanceGroupId"),
                                  a.isoformat() if a else None, b.isoformat() if b else None, c.isoformat() if c else None,
                                  (c - a).total_seconds() if a and c else None])
        samples = r.lines("capacity-samples.jsonl")
        if samples:
            last = samples[-1]
            peak = max(s.get("activeInstances", 0) for s in samples)
            costs.append([r.ident, r.name, label, last.get("emrCostUsd"), last.get("neptuneCostUsd"), peak,
                          max((s["ncuMax"] for s in samples if s.get("ncuMax") is not None), default=None)])

        def total(s, field):
            vals = [g[field] for g in s.get("groups", []) if g.get(field) is not None]
            return sum(vals) if vals else None

        for s in samples:
            caps.append([r.ident, r.name, s["ts"], ",".join(s.get("state", [])), total(s, "requested"), total(s, "running"), s.get("activeInstances"), s.get("ncuMax")])
        svg(out, "capacity-%s-%s.svg" % (r.ident, r.name), "%s %s: EMR instances requested and running" % (r.ident, r.name),
            [("requested", rel(samples, lambda s: total(s, "requested"))), ("running", rel(samples, lambda s: total(s, "running")))], "instances")
        svg(out, "neptune-%s-%s.svg" % (r.ident, r.name), "%s %s: Neptune capacity" % (r.ident, r.name),
            [("NCU max", rel(samples, lambda s: s.get("ncuMax")))], "NCU")
    write_csv(out, "pipeline-stages.csv", ["experiment", "runId", "pipelineRun", "state", "seconds"], stages)
    write_csv(out, "pipeline-instances.csv", ["experiment", "runId", "cluster", "instance", "group", "created", "ready", "ended", "lifetimeSeconds"], instances)
    write_csv(out, "pipeline-capacity.csv", ["experiment", "runId", "time", "state", "requested", "running", "activeInstances", "ncuMax"], caps)
    write_csv(out, "pipeline-cost.csv", ["experiment", "runId", "pipelineRun", "emrCostEstimateUsd", "neptuneCostEstimateUsd", "peakActiveInstances", "peakNcu"], costs)
    table_pipeline_records(runs, out)


def flatten(prefix, v, rows):
    if isinstance(v, dict):
        for k in sorted(v):
            flatten(prefix + "." + k if prefix else k, v[k], rows)
    elif isinstance(v, (int, float)) and not isinstance(v, bool):
        rows.append((prefix, v))


HADOOP_LOG_COUNTERS = ("Launched map tasks", "Launched reduce tasks", "Failed map tasks", "Failed reduce tasks",
                       "Killed map tasks", "Killed reduce tasks", "Map input records", "Map output records",
                       "Reduce input records", "Reduce output records", "Reduce shuffle bytes", "Shuffled Maps")


def table_pipeline_records(runs, out):
    """Records, task counts and shuffle: numbers of the run manifests/summaries, and the
    MapReduce framework counters printed in the EMR step logs. Spark shuffle is not
    recorded by the job (see README limitations)."""
    numbers, counters = [], []
    for r in runs:
        if r.ident not in ("a-emr-baseline", "b-emr-burst"):
            continue
        for folder, _, files in sorted(os.walk(r.path)):
            for f in sorted(files):
                relpath = os.path.relpath(os.path.join(folder, f), r.path)
                if relpath.startswith("manifests") and f.endswith(".json"):
                    rows = []
                    flatten("", r.json(relpath) or {}, rows)
                    numbers += [[r.ident, r.name, relpath, k, v] for k, v in rows]
                elif relpath.startswith("emr-step-logs"):
                    sums = {}
                    with open(os.path.join(folder, f), encoding="utf-8", errors="replace") as h:
                        for line in h:
                            k, sep, v = line.strip().partition("=")
                            if sep and k in HADOOP_LOG_COUNTERS and v.isdigit():
                                sums.setdefault(k, []).append(int(v))
                    counters += [[r.ident, r.name, relpath, k, len(v), sum(v)] for k, v in sorted(sums.items())]
        if r.json("execution-history.json") and not any(c[1] == r.name and c[0] == r.ident for c in counters):
            r.gap("hadoop task and shuffle counters", "no MapReduce counter lines in the collected step logs")
    write_csv(out, "pipeline-record-numbers.csv", ["experiment", "runId", "file", "field", "value"], numbers)
    write_csv(out, "pipeline-hadoop-counters.csv", ["experiment", "runId", "log", "counter", "jobs", "sum"], counters)


def table_backlog(runs, out):
    rows = []
    for r in runs:
        if r.ident != "c-embedding-backlog":
            continue
        s = (r.json("run-end.json") or {}).get("summary", {})
        cw = {x["key"]: x for x in (r.json("cloudwatch.json") or {}).get("series", [])}

        def total(key):
            v = cw.get(key, {}).get("values")
            return sum(v) if v else None

        written, drain = total("emf.worker.VectorsWritten"), s.get("drainSeconds")
        received, deleted = total("sqs.queue.NumberOfMessagesReceived"), total("sqs.queue.NumberOfMessagesDeleted")
        rows.append([r.name, s.get("backlogHeld"), drain, round(s["backlogHeld"] / drain, 3) if drain and s.get("backlogHeld") else None,
                     written, received, deleted, received - deleted if received is not None and deleted is not None else None,
                     total("emf.worker.FailedBatches"), total("emf.worker.Rejected"), total("emf.worker.Malformed"),
                     s.get("dlqAfter"), s.get("maxRunningTasks"), s.get("stopReason")])
        q = r.lines("queue-samples.jsonl")
        svg(out, "backlog-%s.svg" % r.name, "C %s: messages remaining" % r.name,
            [("visible+in flight", rel(q, lambda x: x["queue"]["visible"] + x["queue"]["inFlight"] if x.get("queue") else None))], "messages")
        tasks = [x for x in r.lines("ecs-samples.jsonl") if x.get("service") == "embedding-worker"]
        svg(out, "tasks-c-%s.svg" % r.name, "C %s: embedding-worker tasks" % r.name,
            [("desired", rel(tasks, lambda x: x.get("desired"))), ("running", rel(tasks, lambda x: x.get("running")))], "tasks")
    write_csv(out, "c-backlog.csv", ["runId", "backlog", "drainSeconds", "messagesPerSecond", "vectorsWritten", "sqsReceived", "sqsDeleted",
                                     "receivedMinusDeleted", "failedBatches", "rejected", "malformed", "dlqAfter", "maxRunningTasks", "stopReason"], rows)


def table_load(runs, out):
    levels, stage, graph = [], [], []
    for r in runs:
        if r.ident != "d-query-load":
            continue
        reqs = r.lines("requests.jsonl")
        spans = {x["clients"]: x for x in r.lines("levels.jsonl")}
        for level in sorted({x["level"] for x in reqs}):
            span = spans.get(level)
            seconds = (ts(span["endTime"]) - ts(span["startTime"])).total_seconds() if span else None
            if not span:
                r.gap("levels.jsonl", "level %s has requests but no end record: throughput unknown" % level)
            for kind in sorted({x["kind"] for x in reqs if x["level"] == level}):
                g = [x for x in reqs if x["level"] == level and x["kind"] == kind]
                ok = [x["latencyMs"] for x in g if x["status"] == 200]
                n404 = sum(1 for x in g if kind == "graph" and x["status"] == 404)
                throttled = sum(1 for x in g if x["status"] == 429)
                errors = sum(1 for x in g if x["status"] == 0 or x["status"] >= 500 or (400 <= x["status"] < 500 and x["status"] not in (404, 429)))
                levels.append([r.name, level, kind, len(g), len(ok), n404, throttled, errors, round(errors / len(g), 4),
                               percentile(ok, 50), percentile(ok, 95), percentile(ok, 99),
                               round(len(ok) / seconds, 3) if seconds else None])
        ex = [x for x in r.lines("explain-samples.jsonl") if x.get("status") == 200]
        for level in sorted({x["level"] for x in ex}):
            by = {}
            calls = []
            for x in [x for x in ex if x["level"] == level]:
                for s in x.get("stages", []):
                    by.setdefault(s["stage"], []).append(s["millis"])
                by.setdefault("workflow-total", []).extend([x["latencyMs"]] if x.get("latencyMs") is not None else [])
                calls += [c["millis"] for c in x.get("graphCalls", [])]
            for name in sorted(by):
                v = by[name]
                stage.append([r.name, level, name, len(v), percentile(v, 50), percentile(v, 95), percentile(v, 99)])
            graph.append([r.name, level, len(calls), percentile(calls, 50), percentile(calls, 95), percentile(calls, 99)])
        samples = r.lines("ecs-samples.jsonl")
        for svc in ("query-service", "graph-service"):
            t = [x for x in samples if x.get("service") == svc]
            svg(out, "tasks-d-%s-%s.svg" % (r.name, svc), "D %s: %s tasks" % (r.name, svc),
                [("desired", rel(t, lambda x: x.get("desired"))), ("running", rel(t, lambda x: x.get("running")))], "tasks")
    write_csv(out, "d-levels.csv", ["runId", "clients", "kind", "requests", "ok", "notFound", "throttled429", "errors", "errorRate",
                                    "p50Ms", "p95Ms", "p99Ms", "okPerSecond"], levels)
    write_csv(out, "d-stage-latency.csv", ["runId", "clients", "stage", "samples", "p50Ms", "p95Ms", "p99Ms"], stage)
    write_csv(out, "d-graph-call-latency.csv", ["runId", "clients", "calls", "p50Ms", "p95Ms", "p99Ms"], graph)


def table_cloudwatch(runs, out):
    rows = []
    for r in runs:
        for s in (r.json("cloudwatch.json") or {}).get("series", []):
            v = s.get("values", [])
            rows.append([r.ident, r.name, s["key"], s.get("label"), s.get("stat"), s.get("nameVerified"), len(v),
                         min(v) if v else None, max(v) if v else None, round(sum(v), 4) if v and s.get("stat") == "Sum" else None])
    rows.sort(key=lambda x: [str(c) for c in x[:4]])
    write_csv(out, "cloudwatch-summary.csv", ["experiment", "runId", "metric", "label", "stat", "nameVerified", "datapoints", "min", "max", "sum"], rows)


def table_scaling_events(runs, out):
    rows = []
    for r in runs:
        for a in r.json("scaling-activities.json") or []:
            desc = a.get("Description", "")
            rows.append([r.ident, r.name, "autoscaling", str(a.get("StartTime")), a.get("ResourceId", "").split("/")[-1], desc, a.get("StatusCode"), a.get("Cause")])
        tasks = r.lines("ecs-samples.jsonl")
        for svc in sorted({x["service"] for x in tasks}):
            previous = None
            for x in [x for x in tasks if x["service"] == svc]:
                if previous is not None and x["running"] != previous:
                    # Runner-made changes (hold, release) show up too: x["phase"] tells.
                    rows.append([r.ident, r.name, "sampled-running-count", x["ts"], svc, "%s -> %s" % (previous, x["running"]), x.get("phase"), None])
                previous = x["running"]
    write_csv(out, "scaling-events.csv", ["experiment", "runId", "source", "time", "service", "change", "statusOrPhase", "cause"], rows)


def table_failure(runs, out):
    rows = []
    for r in runs:
        if r.ident == "f-poison-message":
            s = (r.json("run-end.json") or {}).get("summary", {})
            for k in sorted(s):
                rows.append([r.name, k, json.dumps(s[k], sort_keys=True)])
    write_csv(out, "f-failure.csv", ["runId", "fact", "value"], rows)


def mode_violation(mode, explain, items):
    """What in a captured explain contradicts the requested retrieval mode (the API does
    not echo the mode): skipped stages and evidence types."""
    skipped = {s["stage"] for s in explain.get("stages", []) if s.get("status") == "skipped"}
    kinds = {i.get("evidenceType") for i in items}
    if mode == "fused" and skipped:
        return "fused has skipped stages"
    if mode == "graph-only" and kinds & DESCRIPTIVE:
        return "graph-only returned descriptive items"
    if mode == "vector-only" and kinds - DESCRIPTIVE - {"IDENTITY_RESOLUTION"}:
        return "vector-only returned structural items"
    return None


def table_retrieval(runs, out):
    """G per question and mode, and E: the mode comparison computed from G's capture.
    rank is the item's position in bundle order (the API returns no rank field). An
    abstention is a result, not a failure."""
    questions, items, modes, types = [], [], [], {}
    for r in runs:
        if r.ident != "g-benchmark-capture":
            continue

        def keyed(name):
            return {(x["questionId"], x["mode"]): x for x in r.lines(name)}

        answers, retrieved, explains = keyed("answers.jsonl"), keyed("retrieved.jsonl"), keyed("explain.jsonl")
        violations = {}
        for key in sorted(answers):
            qid, mode = key
            a = answers[key]
            ans = (a.get("response") or {}).get("answer") or {}
            got = retrieved.get(key, {})
            ex = (explains.get(key, {}).get("explain") or {}) if explains.get(key, {}).get("status") == 200 else {}
            if a.get("status") == 200 and not ex:
                r.gap("explain %s %s" % key, "no readable explain: no ranks or stage times")
            stage = {s["stage"]: s["millis"] for s in ex.get("stages", []) if s.get("status") != "skipped"}
            c = ex.get("counters", {})
            bad = mode_violation(mode, ex, got.get("items", [])) if ex else None
            if bad:
                violations[mode] = violations.get(mode, 0) + 1
                r.gap("mode check %s %s" % key, bad)
            questions.append([r.name, qid, a.get("category"), mode, a.get("status"), a.get("latencyMs"), ans.get("abstained"),
                              ans.get("abstentionReason"), len(ans.get("claims", [])) if ans else None,
                              len(got.get("evidenceIds", [])) if got else None, ";".join(got.get("citedEvidenceIds", [])),
                              stage.get("semantic"), stage.get("synthesis"), c.get("latencyMs"), c.get("inputTokens"),
                              c.get("outputTokens"), ans.get("modelVersion"), bad])
            for i in got.get("items", []):
                items.append([r.name, qid, mode, i["rank"], i["typeRank"], i["evidenceType"], i["score"], i["evidenceId"],
                              i["evidenceId"] in got.get("citedEvidenceIds", [])])
                k = (r.name, mode, str(i["evidenceType"]))
                types[k] = types.get(k, 0) + 1
        for mode in ("fused", "graph-only", "vector-only"):
            asked = [x for k, x in answers.items() if k[1] == mode]
            if not asked:
                r.gap("mode " + mode, "no captured query")
                modes.append([r.name, mode, "NOT CAPTURED"] + [None] * 8)
                continue
            ok = [x for x in asked if x.get("status") == 200]
            lat = [x["latencyMs"] for x in ok]
            mine = [i for k, q in retrieved.items() if k[1] == mode for i in q.get("items", [])]
            modes.append([r.name, mode, "CAPTURED", len(asked), len(ok),
                          sum(1 for x in ok if (x["response"].get("answer") or {}).get("abstained")),
                          percentile(lat, 50), percentile(lat, 95), len(mine),
                          sum(1 for i in mine if i.get("evidenceType") in DESCRIPTIVE), violations.get(mode, 0)])
    write_csv(out, "g-questions.csv", ["runId", "questionId", "category", "mode", "status", "latencyMs", "abstained", "abstentionReason",
                                       "claims", "evidenceItems", "citedEvidenceIds", "semanticStageMs", "synthesisStageMs", "workflowMs",
                                       "inputTokens", "outputTokens", "modelVersion", "modeCheckViolation"], questions)
    write_csv(out, "g-retrieved-items.csv", ["runId", "questionId", "mode", "rankByBundleOrder", "typeRank", "evidenceType", "score", "evidenceId", "cited"], items)
    write_csv(out, "e-retrieval-modes.csv", ["runId", "mode", "availability", "queries", "answered200", "abstained", "p50Ms", "p95Ms",
                                             "retrievedItems", "descriptiveItems", "modeCheckViolations"], modes)
    write_csv(out, "e-evidence-types.csv", ["runId", "mode", "evidenceType", "retrievedItems"], [list(k) + [n] for k, n in sorted(types.items())])


# The assignment's scaling-rule table, row by row, against the component that carries it
# here (queryService = vector retriever, ranking and synthesis; graphService = graph
# retriever).
SCALING_RULES = [
    ["EMR", "EMR (transient cluster)", "managed scaling, core 2 fixed, units 2..3 plus primary (infra/stacks/compute/pipeline.tf)", "pipeline-capacity.csv; pipeline-instances.csv; pipeline-stages.csv"],
    ["Embedding workers", "embeddingWorker", "CPU target tracking 60 percent, 1..3 tasks (infra/modules/ecs-service). NOT the required SQS backlog-per-task policy", "c-backlog.csv; scaling-events.csv; backlog-*.svg"],
    ["Graph retriever", "graphService (also in-process in queryService for RAG graph context)", "CPU target tracking 60 percent, 1..3 tasks; API latency alarm", "d-levels.csv (kind graph); cloudwatch-summary.csv; scaling-events.csv"],
    ["Vector retriever", "queryService", "CPU target tracking 60 percent, 1..3 tasks", "d-stage-latency.csv (semantic); d-levels.csv (kind query)"],
    ["Rank and synthesis services", "queryService (same tasks as the vector retriever)", "CPU target tracking 60 percent, 1..3 tasks; no queue", "d-stage-latency.csv (synthesis); d-levels.csv"],
    ["DynamoDB", "project tables", "capacity mode per infra/modules/dynamodb-tables (read the plan)", "cloudwatch-summary.csv (ddb.*)"],
    ["Step Functions and SQS", "pipeline state machine; embedding queue and DLQ", "state timeouts and Catch to terminate; redrive after 5 receives", "pipeline-stages.csv; f-failure.csv; c-backlog.csv"],
]


def analyze(raw_root, out):
    os.makedirs(out, exist_ok=True)
    missing = []
    runs = discover(raw_root, missing)
    table_runs(runs, out)
    table_pipeline(runs, out)
    table_backlog(runs, out)
    table_load(runs, out)
    table_cloudwatch(runs, out)
    table_scaling_events(runs, out)
    table_failure(runs, out)
    table_retrieval(runs, out)
    write_csv(out, "scaling-rules.csv", ["requiredComponent", "carriedBy", "policyAsBuilt", "evidenceTables"], SCALING_RULES)
    write_csv(out, "missing.csv", ["experiment", "runId", "what", "why"], sorted(missing, key=lambda x: [str(c) for c in x]))
    return len(runs), len(missing)


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-root", default=root)
    ap.add_argument("--out", default=os.path.join(root, "derived"))
    a = ap.parse_args()
    n, m = analyze(a.raw_root, a.out)
    print("analyzed %d run(s); %d missing-data entries (missing.csv)" % (n, m))
    sys.exit(0)
