"""Offline tests of the Phase 15 experiment tooling. No AWS call, no network: the `aws`
CLI and the HTTP API are fakes.

ALL DATA HERE IS SYNTHETIC. It is generated into a temporary folder, never under any
experiments/<id>/raw/, and no number in it is a measurement.

Run: python3 -I -B experiments/analysis/test_experiments.py"""

import base64
import csv
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(EXP)
sys.path.insert(0, os.path.join(EXP, "lib"))
sys.path.insert(0, HERE)

import analyze  # noqa: E402
import api as apimod  # noqa: E402
import common  # noqa: E402
import embedding_backlog  # noqa: E402
import failure_poison  # noqa: E402
import import_raw  # noqa: E402
import pin  # noqa: E402
import pipeline_watch  # noqa: E402
import query_load  # noqa: E402
import retrieval_capture  # noqa: E402
import run as runmod  # noqa: E402

IDS = ["a-emr-baseline", "b-emr-burst", "c-embedding-backlog", "d-query-load", "e-retrieval-modes", "f-poison-message", "g-benchmark-capture"]
T0 = "2000-01-01T00:00:00.000Z"  # synthetic


def config_of(ident, **over):
    with open(os.path.join(EXP, ident, "config.json"), encoding="utf-8") as h:
        c = json.load(h)
    c.update(over)
    return c


def jwt(exp):
    body = base64.urlsafe_b64encode(json.dumps({"exp": exp}).encode()).decode().rstrip("=")
    return "synthetic." + body + ".synthetic"


class FakeAws:
    """argv -> reply. `queues` yields successive main-queue depths."""

    def __init__(self):
        self.calls = []
        self.desired = {s: 1 for s in common.SERVICES}
        self.main = [0]
        self.dlq = [0]
        self.poison = None

    def __call__(self, argv, timeout):
        args = argv[4:]
        service, op = args[0], args[1]
        self.calls.append((service, op))
        opt = {args[i]: args[i + 1] for i in range(2, len(args) - 1) if args[i].startswith("--")}
        reply = {}
        if (service, op) == ("ssm", "get-parameter"):
            name = opt["--name"]
            value = "synthetic" + name.replace("/", "-")
            if name.endswith("api/endpoint"):
                value = "https://synthetic.invalid"
            if name.endswith("embedding-queue-url"):
                value = "https://synthetic.invalid/main"
            if name.endswith("embedding-dlq-url"):
                value = "https://synthetic.invalid/dlq"
            reply = {"Parameter": {"Value": value}}
        elif (service, op) == ("ecs", "update-service"):
            self.desired[opt["--service"]] = int(opt["--desired-count"])
        elif (service, op) == ("ecs", "describe-services"):
            reply = {"services": [{"serviceName": s, "desiredCount": n, "runningCount": n, "pendingCount": 0, "events": []} for s, n in self.desired.items()]}
        elif (service, op) == ("sqs", "get-queue-attributes"):
            seq = self.dlq if opt["--queue-url"].endswith("/dlq") else self.main
            n = seq.pop(0) if len(seq) > 1 else seq[0]
            reply = {"Attributes": {"ApproximateNumberOfMessages": str(n)}}
        elif (service, op) == ("sqs", "send-message"):
            self.poison = opt["--message-body"]
            reply = {"MessageId": "synthetic-message"}
        elif (service, op) == ("sqs", "receive-message"):
            reply = {"Messages": [{"Body": "someone-else", "ReceiptHandle": "other", "MessageId": "o"},
                                  {"Body": self.poison, "ReceiptHandle": "mine", "MessageId": "m", "Attributes": {"ApproximateReceiveCount": "6"}}]}
        elif (service, op) == ("cloudwatch", "get-metric-data"):
            queries = json.loads(opt["--metric-data-queries"])
            reply = {"MetricDataResults": [{"Id": q["Id"], "Timestamps": [T0], "Values": [1.0], "StatusCode": "Complete"} for q in queries]}
        return 0, json.dumps(reply), ""


class FakeApi:
    def __init__(self, *_a, **_k):
        self.seen = []

    def request(self, method, path, body=None, headers=None):
        self.seen.append((method, path))
        if path == "/v1/query":
            self.mode = (body or {}).get("options", {}).get("retrievalMode", "fused")
            return 200, {"idempotent-replayed": "true"} if len(self.seen) > 1 and headers else {}, {
                "queryId": "qry-synthetic", "answer": {"abstained": False, "modelVersion": "synthetic", "claims": [{"evidenceIds": ["e2"]}]}}, 10.0
        if path.startswith("/v1/explain/"):
            mode = getattr(self, "mode", "fused")
            drop = {"graph-only": "TEXT_CHUNK", "vector-only": "METRIC_RECORD"}.get(mode)
            kept = [c for c in ({"evidenceId": "e1", "evidenceType": "METRIC_RECORD", "score": 1.0},
                                {"evidenceId": "e2", "evidenceType": "TEXT_CHUNK", "score": 0.5}) if c["evidenceType"] != drop]
            tokens = {} if mode == "vector-only" else {"inputTokens": 1000, "outputTokens": 100}
            return 200, {}, {"stages": [{"stage": "semantic", "millis": 5}], "graphCalls": [{"millis": 3}],
                             "counters": dict(tokens, latencyMs=9),
                             "evidence": {"ids": [c["evidenceId"] for c in kept], "scoreComponents": kept}}, 4.0
        return 200, {}, {"evidenceId": "synthetic"}, 3.0


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="synthetic-")
        self.addCleanup(shutil.rmtree, self.tmp)
        quiet = mock.patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)

    def ctx(self, ident, fake, cap=3, name="run", **over):
        out = common.Out(os.path.join(self.tmp, "out", name), "exp-synthetic")
        self.addCleanup(out.close)
        aws = common.Aws(out, runner=fake)
        c = runmod.Context(aws, out, common.Env(aws, "dev"), config_of(ident, **over), "0" * 40, cap,
                           time.monotonic() + 60, environ={"SCHOLARCHAIN_SMOKE_TOKEN": jwt(time.time() + 36000),
                                                           "SCHOLARCHAIN_EXPERIMENT_MAX_ECS_TASKS": str(cap)}, root=ROOT)
        env = mock.patch.dict(os.environ, {"SCHOLARCHAIN_EXPERIMENT_MAX_ECS_TASKS": str(cap)})
        env.start()
        self.addCleanup(env.stop)
        return c


class Manifests(unittest.TestCase):
    def test_pins_limits_and_phase_cap(self):
        total = 0.0
        for ident in IDS:
            have, want = pin.pinned(os.path.join(EXP, ident))
            self.assertEqual(have, want, ident + " is stale: run lib/pin.py")
            self.assertEqual(set(have), {"id", "description", "entrypoint", "entrypointSha256", "args", "limits", "metrics"})
            cost = have["limits"]["costEstimateUsd"]
            self.assertEqual(cost, config_of(ident)["costBoundUsd"])
            self.assertLess(config_of(ident)["watchMinutes"], have["limits"]["maxMinutes"])
            total += cost
        deployment_allowance = 2.70
        self.assertLessEqual(round(total + deployment_allowance, 2), 10.0)

    def test_config_pin_is_enforced(self):
        path = os.path.join(EXP, "c-embedding-backlog", "config.json")
        good = "config-sha256=" + pin.sha(path)
        self.assertEqual(runmod.load_config(path, [good])["runner"], "backlog")
        with self.assertRaises(common.Stop):
            runmod.load_config(path, ["config-sha256=" + "0" * 64])

    def test_benchmark_is_pinned_and_mapped_with_a_mode_option(self):
        b = runmod.load_benchmark(ROOT, config_of("g-benchmark-capture")["benchmark"])
        self.assertEqual(len(b["questions"]), 33)
        for q in b["questions"]:
            body = retrieval_capture.request_body(q, "graph-only")
            self.assertLessEqual(set(body), {"question", "constraints", "options"})
            self.assertEqual(body["options"], {"retrievalMode": "graph-only"})
            self.assertEqual("windows" in q["constraints"], "yearFrom" not in body.get("constraints", {}))


class Safety(Tmp):
    def test_outputs_are_create_only(self):
        out = common.Out(self.tmp, "r")
        out.write_json("a.json", {})
        out.write_text("b.txt", "x")
        with self.assertRaises(FileExistsError):
            out.write_json("a.json", {})
        with self.assertRaises(FileExistsError):
            common.Out(self.tmp, "r").line("b.txt", {})

    def test_redaction(self):
        account = "9" * 12  # synthetic digits built at run time
        text = "arn:aws:sqs:us-east-2:%s:q https://sqs.us-east-2.amazonaws.com/%s/q arn:aws:sts::%s:assumed-role/r/person@example.invalid" % ((account,) * 3)
        got = common.redact({"a": text, "Tags": [{"Value": "person"}], "createdBy": "person", "h": "Bearer abcdefghijklmnop"})
        flat = json.dumps(got)
        for bad in (account, "person", "abcdefghijklmnop"):
            self.assertNotIn(bad, flat)

    def test_token_is_checked_and_never_shown(self):
        with self.assertRaises(common.Stop):
            common.api_token({}, 10)
        with self.assertRaises(common.Stop):
            common.api_token({"SCHOLARCHAIN_SMOKE_TOKEN": jwt(100)}, 60, clock=lambda: 90)
        token = jwt(10000)
        self.assertEqual(common.api_token({"SCHOLARCHAIN_SMOKE_TOKEN": token}, 60, clock=lambda: 90), token)
        self.assertNotIn(token, repr(apimod.Api("https://synthetic.invalid", token)))

    def test_ecs_cap_is_enforced_before_any_call(self):
        fake = FakeAws()
        ctx = self.ctx("c-embedding-backlog", fake, cap=1)
        with self.assertRaises(common.Stop):
            common.set_service(ctx.aws, ctx.out, "c", "embedding-worker", 1, 3, 1)
        self.assertEqual(fake.calls, [])

    def test_failed_aws_call_is_recorded_not_dropped(self):
        ctx = self.ctx("c-embedding-backlog", lambda a, t: (255, "", "AccessDenied synthetic"))
        self.assertIsNone(ctx.aws.call("sqs", "get-queue-attributes", soft=True))
        with self.assertRaises(common.Stop):
            ctx.aws.call("sqs", "get-queue-attributes")
        ctx.out.close()
        with open(os.path.join(ctx.out.root, "errors.jsonl"), encoding="utf-8") as h:
            self.assertIn("AccessDenied", h.read())

    def test_metric_batches_cover_all_and_bound_search(self):
        specs = [{"label": "p%d" % i} for i in range(205)] + [{"label": "s%d" % i, "search": "x"} for i in range(12)]
        batches = common.metric_batches(specs)
        self.assertEqual(sorted(i for b in batches for i in b), list(range(len(specs))))
        for b in batches:
            self.assertLessEqual(len(b), 100)
            self.assertLessEqual(sum(1 for i in b if "search" in specs[i]), 5)


class StopConditions(unittest.TestCase):
    def obs(self, **over):
        base = {"elapsedMinutes": 10, "neptuneStepMinutes": None, "recentNcu": [], "costUsd": 1.0, "activeInstances": 4, "loadReached": False}
        base.update(over)
        return base

    def test_b_advisories(self):
        stop = config_of("b-emr-burst")["stop"]
        self.assertEqual(pipeline_watch.advisories(self.obs(), stop), [])
        pinned = self.obs(neptuneStepMinutes=101, recentNcu=[8.0] * 10, loadReached=True)
        self.assertIn("pinned", " ".join(pipeline_watch.advisories(pinned, stop)))
        self.assertEqual(pipeline_watch.advisories(dict(pinned, recentNcu=[8.0] * 9 + [4.0]), stop), [])
        self.assertTrue(pipeline_watch.advisories(self.obs(costUsd=3.9), stop)[0].startswith("WARN"))
        self.assertTrue(pipeline_watch.advisories(self.obs(costUsd=4.6), stop)[0].startswith("ABORT"))
        self.assertIn("not started", " ".join(pipeline_watch.advisories(self.obs(elapsedMinutes=171), stop)))
        self.assertIn("instances", " ".join(pipeline_watch.advisories(self.obs(activeInstances=5), stop)))

    def test_cost_arithmetic_on_synthetic_instances(self):
        inst = [{"Status": {"Timeline": {"CreationDateTime": "2000-01-01T00:00:00Z", "EndDateTime": "2000-01-01T01:00:00Z"}}}] * 4
        emr, nep = pipeline_watch.running_cost(inst, [8.0] * 60, common.parse_ts("2000-01-01T02:00:00Z"), {"emrNodeHourUsd": 0.1925, "neptuneNcuHourUsd": 0.1608})
        self.assertAlmostEqual(emr, 0.77, places=3)
        self.assertAlmostEqual(nep, 1.2864, places=3)

    def test_backlog_stop(self):
        stop = {"maxDlqMessages": 100, "noProgressMinutes": 15}
        self.assertIsNone(embedding_backlog.stop_reason([(0, 50, 0), (901, 40, 0)], stop))
        self.assertIn("no progress", embedding_backlog.stop_reason([(0, 50, 0), (901, 50, 0)], stop))
        self.assertIn("dead-letter", embedding_backlog.stop_reason([(0, 50, 100)], stop))

    def test_llm_budget_bounds_queries(self):
        b = query_load.Budget({"llmInputPerMTokUsd": 1.0, "llmOutputPerMTokUsd": 1.0}, 0.02, 0.50, 150)
        self.assertEqual(sum(1 for _ in range(200) if b.take()), 25)
        cheap = query_load.Budget({"llmInputPerMTokUsd": 1.0, "llmOutputPerMTokUsd": 1.0}, 0.02, 0.50, 150)
        cheap.sample(100, 100)
        self.assertEqual(sum(1 for _ in range(200) if cheap.take()), 150)


class Runners(Tmp):
    """Each runner end to end against fakes: it must finish and write what the analysis
    expects."""

    def finish(self, ctx):
        ctx.out.close()
        return set(os.listdir(ctx.out.root))

    def test_backlog(self):
        fake = FakeAws()
        fake.main = [500, 500, 500, 200, 0, 0]
        ctx = self.ctx("c-embedding-backlog", fake, baselineSamples=1, sampleSeconds=0, emptySamples=2, settleSeconds=0, scaleInTailMinutes=0)
        summary = embedding_backlog.run(ctx)
        self.assertEqual(summary["backlogHeld"], 500)
        self.assertIsNotNone(summary["drainSeconds"])
        self.assertLessEqual({"queue-samples.jsonl", "ecs-samples.jsonl", "scaling-activities.json", "cloudwatch.json"}, self.finish(ctx))

    def test_backlog_refuses_empty_and_oversize(self):
        for depth in (0, 31342):
            fake = FakeAws()
            fake.main = [depth]
            ctx = self.ctx("c-embedding-backlog", fake, name="r%d" % depth)
            with self.assertRaises(common.Stop):
                embedding_backlog.run(ctx)

    def test_poison_deletes_only_its_own_message(self):
        fake = FakeAws()
        fake.dlq = [0, 1, 0]
        deleted = []

        def spy(argv, timeout):
            if "delete-message" in argv:
                deleted.append(argv[argv.index("--receipt-handle") + 1])
            return fake(argv, timeout)

        ctx = self.ctx("f-poison-message", spy, cap=1, sampleSeconds=0, baselineSeconds=0, recoverySeconds=0, settleSeconds=0, readySeconds=0)
        with mock.patch.object(apimod, "Api", FakeApi):
            summary = failure_poison.run(ctx)
        self.assertEqual(deleted, ["mine"])
        self.assertEqual(summary["approximateReceiveCount"], 6)
        self.assertEqual(summary["apiIdempotency"]["status"], "replayed")
        self.assertLessEqual({"poison.json", "queue-samples.jsonl", "dlq-messages.jsonl", "cloudwatch.json"}, self.finish(ctx))

    def test_load(self):
        load = dict(config_of("d-query-load")["load"], levels=[1, 2], levelSeconds=5, gapSeconds=1, maxPerLevel={"query": 3, "graph": 6})
        ctx = self.ctx("d-query-load", FakeAws(), load=load, sampleSeconds=1, scaleInTailMinutes=0, settleSeconds=0)
        with mock.patch.object(apimod, "Api", FakeApi), mock.patch.object(query_load.time, "sleep", lambda s: None):
            summary = query_load.run(ctx)
        self.assertEqual([x["sent"] for x in summary["levels"]], [{"query": 3, "graph": 6}] * 2)
        self.assertLessEqual({"requests.jsonl", "levels.jsonl", "explain-samples.jsonl", "ecs-samples.jsonl", "scaling-activities.json", "cloudwatch.json"}, self.finish(ctx))

    def test_capture_and_analysis_of_it(self):
        ctx = self.ctx("g-benchmark-capture", FakeAws(), cap=1, pauseSeconds=0, settleSeconds=0)
        with mock.patch.object(apimod, "Api", FakeApi):
            summary = retrieval_capture.run(ctx)
        self.assertEqual(summary["failed"], [])
        self.assertEqual(summary["answered200ByMode"], {"fused": 33, "graph-only": 33, "vector-only": 33})
        self.assertAlmostEqual(summary["llmCostEstimateUsd"], 66 * 0.00165, places=4)
        names = self.finish(ctx)
        self.assertLessEqual(set(analyze.EXPECTED["g-benchmark-capture"]) - {"meta.json", "run-end.json"}, names)
        dest = os.path.join(self.tmp, "raw-root", "g-benchmark-capture", "raw", "exp-synthetic")
        shutil.copytree(ctx.out.root, dest)
        out = os.path.join(self.tmp, "derived")
        analyze.analyze(os.path.join(self.tmp, "raw-root"), out)
        rows = {r["mode"]: r for r in read_csv(out, "e-retrieval-modes.csv")}
        got = {m: (r["availability"], r["queries"], r["retrievedItems"], r["descriptiveItems"], r["modeCheckViolations"]) for m, r in rows.items()}
        self.assertEqual(got, {"fused": ("CAPTURED", "33", "66", "33", "0"), "graph-only": ("CAPTURED", "33", "33", "0", "0"),
                               "vector-only": ("CAPTURED", "33", "33", "33", "0")})
        ranks = {r["rankByBundleOrder"] for r in read_csv(out, "g-retrieved-items.csv") if r["mode"] == "fused"}
        self.assertEqual(ranks, {"1", "2"})
        self.assertIn("structural", analyze.mode_violation("vector-only", {}, [{"evidenceType": "GRAPH_PATH"}]))
        self.assertIn("descriptive", analyze.mode_violation("graph-only", {}, [{"evidenceType": "TEXT_CHUNK"}]))
        self.assertIn("skipped", analyze.mode_violation("fused", {"stages": [{"stage": "semantic", "status": "skipped"}]}, []))

    def test_capture_stops_at_the_budget_with_paired_modes(self):
        ctx = self.ctx("g-benchmark-capture", FakeAws(), cap=1, pauseSeconds=0, settleSeconds=0, llmBudgetUsd=0.003)
        with mock.patch.object(apimod, "Api", FakeApi), self.assertRaises(common.Stop):
            retrieval_capture.run(ctx)
        self.assertEqual(ctx.summary["answered200ByMode"], {"fused": 1, "graph-only": 1, "vector-only": 0})

    def test_pipeline_watch_collects_an_ended_execution(self):
        label = "run-20000101t000000z-0000000"
        root = os.path.join(self.tmp, "repo")
        record = os.path.join(root, "target", "pipeline-evidence", label, "run-start.txt")
        os.makedirs(os.path.dirname(record))
        with open(record, "w", encoding="utf-8") as h:
            h.write("run=%s\ncommit=%s\nsnapshot-label=2026-11-24\nconfig neptune-load=true embed-units=8000 max-input-mb=1024\n" % (label, "0" * 40))
        fake = FakeAws()

        def pipeline(argv, timeout):
            service, op = argv[4], argv[5]
            if (service, op) == ("stepfunctions", "describe-execution"):
                return 0, json.dumps({"status": "FAILED", "startDate": "2000-01-01T00:00:00Z", "stopDate": "2000-01-01T00:10:00Z"}), ""
            if (service, op) == ("s3", "cp"):
                return 0, "", ""
            return fake(argv, timeout)

        ctx = self.ctx("b-emr-burst", pipeline, settleSeconds=0)
        ctx.root = root
        with self.assertRaises(common.Stop):  # a FAILED execution is a failed run, collected
            pipeline_watch.run(ctx)
        self.assertEqual(ctx.summary["executionStatus"], "FAILED")
        self.assertLessEqual({"pipeline-run-start.txt", "describe-execution.json", "execution-history.json", "cloudwatch.json", "errors.jsonl"}, self.finish(ctx))
        with self.assertRaises(common.Stop):
            pipeline_watch.find_pipeline_run(root, "1" * 40, ctx.config["pipeline"])


def read_csv(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def write(folder, name, value):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, name), "x", encoding="utf-8") as h:
        if name.endswith(".jsonl"):
            h.writelines(json.dumps(v) + "\n" for v in value)
        else:
            json.dump(value, h)


def tree_digest(folder):
    h = hashlib.sha256()
    for name in sorted(os.listdir(folder)):
        with open(os.path.join(folder, name), "rb") as f:
            h.update(name.encode() + b"\0" + f.read())
    return h.hexdigest()


class Analysis(Tmp):
    def synthetic_raw(self):
        raw = os.path.join(self.tmp, "SYNTHETIC-raw-root")
        d = os.path.join(raw, "d-query-load", "raw", "synthetic-ok")
        write(d, "meta.json", {"commitSha": "synthetic", "startTime": T0})
        write(d, "run-end.json", {"status": "succeeded", "summary": {}})
        reqs = [{"ts": T0, "level": 1, "kind": "query", "status": 200, "latencyMs": float(i)} for i in range(1, 101)]
        reqs += [{"ts": T0, "level": 1, "kind": "query", "status": s, "latencyMs": 1.0} for s in (429, 503, 0)]
        write(d, "requests.jsonl", reqs)
        write(d, "levels.jsonl", [{"clients": 1, "startTime": "2000-01-01T00:00:00Z", "endTime": "2000-01-01T00:00:50Z"}])
        write(d, "ecs-samples.jsonl", [{"ts": "2000-01-01T00:0%d:00Z" % i, "service": "query-service", "desired": n, "running": n, "phase": "synthetic"} for i, n in enumerate((1, 2, 1))])
        bad = os.path.join(raw, "d-query-load", "raw", "synthetic-failed")
        write(bad, "meta.json", {"commitSha": "synthetic"})
        write(bad, "run-end.json", {"status": "failed", "error": "synthetic failure", "summary": {}})
        with open(os.path.join(bad, "requests.jsonl"), "x", encoding="utf-8") as h:
            h.write('{"truncated')
        return raw

    def test_numbers_failed_runs_missing_data_and_reproducibility(self):
        raw = self.synthetic_raw()
        a, b = os.path.join(self.tmp, "a"), os.path.join(self.tmp, "b")
        analyze.analyze(raw, a)
        analyze.analyze(raw, b)
        self.assertEqual(tree_digest(a), tree_digest(b))
        level = read_csv(a, "d-levels.csv")[0]
        self.assertEqual((level["p50Ms"], level["p95Ms"], level["p99Ms"]), ("50.0", "95.0", "99.0"))
        self.assertEqual((level["requests"], level["ok"], level["throttled429"], level["errors"], level["okPerSecond"]), ("103", "100", "1", "2", "2.0"))
        runs = {r["runId"]: r["status"] for r in read_csv(a, "runs.csv")}
        self.assertEqual(runs, {"synthetic-ok": "succeeded", "synthetic-failed": "failed"})
        gaps = read_csv(a, "missing.csv")
        self.assertTrue(any(g["experiment"] == "b-emr-burst" and g["why"] == "no raw run exists" for g in gaps))
        self.assertTrue(any(g["runId"] == "synthetic-ok" and g["what"] == "cloudwatch.json" for g in gaps))
        self.assertTrue(any("not JSON" in g["why"] for g in gaps))
        self.assertEqual([e["change"] for e in read_csv(a, "scaling-events.csv")], ["1 -> 2", "2 -> 1"])
        self.assertIn("tasks-d-synthetic-ok-query-service.svg", os.listdir(a))
        self.assertEqual(len(read_csv(a, "scaling-rules.csv")), 7)

    def test_empty_root_reports_everything_missing(self):
        n, m = analyze.analyze(os.path.join(self.tmp, "empty"), os.path.join(self.tmp, "o"))
        self.assertEqual((n, m), (0, 6))
        self.assertIsNone(analyze.percentile([], 95))

    def test_import_is_write_once(self):
        root = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(root, "experiments", "d-query-load"))
        src = os.path.join(root, "target", "experiments", "d-query-load", "exp-synthetic")
        write(src, "meta.json", {"synthetic": True})
        self.assertTrue(import_raw.import_all(root)[0][2].startswith("IMPORTED"))
        self.assertEqual(import_raw.import_all(root)[0][2], "ALREADY-IMPORTED")
        with open(os.path.join(src, "meta.json"), "w", encoding="utf-8") as h:
            h.write("changed")
        self.assertTrue(import_raw.import_all(root)[0][2].startswith("CONFLICT"))
        with open(os.path.join(root, "experiments", "d-query-load", "raw", "exp-synthetic", "meta.json"), encoding="utf-8") as h:
            self.assertEqual(json.load(h), {"synthetic": True})


if __name__ == "__main__":
    unittest.main()
