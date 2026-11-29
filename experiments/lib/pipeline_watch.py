"""Experiments A and B: watch ONE pipeline execution the human started with
scripts/run-bounded-pipeline.sh, sample capacity and running cost every 60 s, print
ABORT-ADVISORY lines for the human, and collect the raw evidence after it ends.

This runner never starts, stops or terminates anything. It can be run again (a new run
ID, a new folder) if it times out while the pipeline is still running, and after the
pipeline ended it just collects.
"""

import datetime as dt
import glob
import gzip
import json
import os
import re
import tempfile
import time

import common
import metrics
from common import Stop, iso, parse_ts, say


def read_run_start(path):
    kv = {}
    with open(path, encoding="utf-8") as h:
        for line in h:
            line = line.rstrip("\n")
            if line.startswith("config "):
                for word in line.split()[1:]:
                    k, _, v = word.partition("=")
                    kv["config." + k] = v
            elif "=" in line and not line.startswith(("input ", "jar ", "output ")):
                k, _, v = line.partition("=")
                kv[k] = v
    return kv


def find_pipeline_run(root, commit, pipeline):
    """The newest run-start record of this commit with the expected snapshot and flags."""
    hits = []
    for path in glob.glob(os.path.join(root, "target", "pipeline-evidence", "run-*", "run-start.txt")):
        kv = read_run_start(path)
        if (kv.get("commit") == commit and kv.get("snapshot-label") == pipeline["snapshotLabel"]
                and kv.get("config.neptune-load") == pipeline["neptuneLoad"]
                and kv.get("config.embed-units") == pipeline["embedUnits"]):
            hits.append((kv["run"], path))
    if not hits:
        raise Stop("no pipeline run of this commit with snapshot=%s neptune-load=%s embed-units=%s under "
                   "target/pipeline-evidence/: start it first (experiments/README.md)"
                   % (pipeline["snapshotLabel"], pipeline["neptuneLoad"], pipeline["embedUnits"]))
    return sorted(hits)[-1]


def state_times(history):
    """{state name: (entered, exited or None)} from get-execution-history events."""
    states = {}
    for e in history.get("events", []):
        for key, entered in (("stateEnteredEventDetails", True), ("stateExitedEventDetails", False)):
            if key in e:
                name = e[key]["name"]
                a, b = states.get(name, (None, None))
                states[name] = (parse_ts(e["timestamp"]), b) if entered else (a, parse_ts(e["timestamp"]))
    return states


def instance_hours(instances, at):
    total = 0.0
    for i in instances:
        tl = i.get("Status", {}).get("Timeline", {})
        if "CreationDateTime" in tl:
            end = parse_ts(tl["EndDateTime"]) if tl.get("EndDateTime") else at
            total += max(0.0, (end - parse_ts(tl["CreationDateTime"])).total_seconds()) / 3600.0
    return total


def running_cost(instances, ncu_by_minute, at, prices):
    """EMR instance time plus Neptune NCU time during the execution. NAT, endpoints,
    Fargate, S3 and logs belong to the deployment allowance, not to this figure."""
    emr = instance_hours(instances, at) * prices["emrNodeHourUsd"]
    nep = sum(ncu_by_minute) / 60.0 * prices["neptuneNcuHourUsd"]
    return round(emr, 4), round(nep, 4)


def advisories(obs, stop):
    """Pure: the human-watched stop conditions of config 'stop'. obs: elapsedMinutes,
    neptuneStepMinutes (None before the load), recentNcu (last 10 one-minute maxima),
    costUsd, activeInstances, loadReached (bool)."""
    out = []
    if obs["costUsd"] >= stop["abortCostUsd"]:
        out.append("ABORT cost %.2f USD reached the abort bound %.2f" % (obs["costUsd"], stop["abortCostUsd"]))
    elif obs["costUsd"] >= stop["warnCostUsd"]:
        out.append("WARN cost %.2f USD passed the checkpoint %.2f" % (obs["costUsd"], stop["warnCostUsd"]))
    if obs["activeInstances"] > stop["maxInstances"]:
        out.append("ABORT %d EMR instances active, the limit is %d" % (obs["activeInstances"], stop["maxInstances"]))
    lm = stop.get("pinnedLoadMinutes")
    if lm and obs["neptuneStepMinutes"] is not None and obs["neptuneStepMinutes"] >= lm:
        recent = obs["recentNcu"]
        if len(recent) >= 5 and min(recent) >= stop["pinnedNcu"]:
            out.append("ABORT Neptune load running %.0f min and still pinned at >= %s NCU" % (obs["neptuneStepMinutes"], stop["pinnedNcu"]))
    by = stop.get("loadMustStartByMinutes")
    if by and not obs["loadReached"] and obs["elapsedMinutes"] >= by:
        out.append("ABORT the Neptune load has not started after %d min: it cannot finish inside the cost bound" % by)
    if obs["elapsedMinutes"] >= stop["maxElapsedMinutes"]:
        out.append("ABORT execution older than %d min" % stop["maxElapsedMinutes"])
    return out


def abort_text(env, label, neptune):
    lines = [
        "ABORT PROCEDURE (the human, in this order; experiments/README.md 'Abort'):",
        "  1) stop: aws stepfunctions stop-execution --region us-east-2 --execution-arn <execution= line of run-start.txt with the account ID restored>",
        "  2) terminate and park: AWS_PROFILE=sc2-admin scripts/run-bounded-pipeline.sh --env %s --finish %s" % (env, label),
    ]
    if neptune:
        lines.append("  3) the Neptune loader job outlives the cluster: AWS_PROFILE=sc2-admin aws neptune stop-db-cluster "
                     "--region us-east-2 --db-cluster-identifier scholarchain-%s-graph" % env)
    return "\n".join(lines)


def pipeline_clusters(aws, name, since):
    reply = aws.call("emr", "list-clusters", "--created-after", (since - dt.timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ"), soft=True)
    if reply is None:
        return []
    return [c for c in reply.get("Clusters", []) if c.get("Name") == name]


def list_instances(aws, cluster_id):
    reply = aws.call("emr", "list-instances", "--cluster-id", cluster_id, soft=True)
    return (reply or {}).get("Instances", [])


def neptune_recent(aws, out, db, start, at):
    """(per-minute averages, per-minute maxima) of ServerlessDatabaseCapacity."""
    specs = metrics.neptune(db)[:2]
    s, e = common.window(start, at)
    reply = aws.call("cloudwatch", "get-metric-data", "--start-time", s.strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "--end-time", e.strftime("%Y-%m-%dT%H:%M:%SZ"), "--scan-by", "TimestampAscending",
                     "--metric-data-queries", json.dumps([common.metric_query(i, sp) for i, sp in enumerate(specs)]), soft=True)
    got = {r["Id"]: r.get("Values", []) for r in (reply or {}).get("MetricDataResults", [])}
    return got.get("m0", []), got.get("m1", [])


def collect_s3(aws, out, env, label, cluster_ids):
    """Run manifests and summaries of the three stages, and the EMR step logs (Hadoop
    counters, task counts, shuffle bytes). Text is redacted before it is stored."""
    curated, graph, logs = env("data/buckets/curated"), env("data/buckets/graph"), env("data/buckets/logs")
    wanted = [(curated, "runs/%s/hadoop/run-manifests/" % label, "manifests/hadoop"),
              (curated, "runs/%s/er/run-manifests/" % label, "manifests/er"),
              (graph, "runs/%s/spark/run-manifests/" % label, "manifests/spark")]
    wanted += [(logs, "emr/%s/steps/" % c, "emr-step-logs/%s" % c) for c in cluster_ids]
    with tempfile.TemporaryDirectory() as tmp:
        for i, (bucket, prefix, dest) in enumerate(wanted):
            local = os.path.join(tmp, str(i))
            ok = aws.call("s3", "cp", "s3://%s/%s" % (bucket, prefix), local, "--recursive", "--only-show-errors", parse=False, soft=True, timeout=600)
            count = 0
            if ok is not None:
                for folder, _, files in os.walk(local):
                    for f in sorted(files):
                        p = os.path.join(folder, f)
                        if os.path.getsize(p) > 20 * 1024 * 1024:
                            out.line("errors.jsonl", {"kind": "skipped", "error": "object above 20 MB: %s%s" % (prefix, f)})
                            continue
                        rel = os.path.relpath(p, local)
                        opener = gzip.open if f.endswith(".gz") else open
                        with opener(p, "rt", encoding="utf-8", errors="replace") as h:
                            text = h.read()
                        out.write_text("%s/%s" % (dest, re.sub(r"\.gz$", ".txt", rel)), text)
                        count += 1
            if count == 0:
                out.line("errors.jsonl", {"kind": "missing", "error": "no object under %s (prefix %s)" % (dest, prefix)})


def collect_after(aws, out, env, config, label, arn, clusters):
    desc = aws.call("stepfunctions", "describe-execution", "--execution-arn", arn)
    out.write_json("describe-execution.json", desc)
    hist = aws.call("stepfunctions", "get-execution-history", "--execution-arn", arn, soft=True, timeout=300)
    if hist is not None:
        out.write_json("execution-history.json", hist)
    ids = [c["Id"] for c in clusters]
    for cid in ids:
        for op, fname in (("describe-cluster", "describe-cluster"), ("list-instance-groups", "instance-groups"),
                          ("list-instances", "instances"), ("list-steps", "steps"),
                          ("get-managed-scaling-policy", "managed-scaling-policy")):
            reply = aws.call("emr", op, "--cluster-id", cid, soft=True)
            if reply is not None:
                out.write_json("emr/%s/%s.json" % (cid, fname), reply)
    start = parse_ts(desc["startDate"])
    end = parse_ts(desc["stopDate"]) if desc.get("stopDate") else common.now()
    specs = metrics.pipeline_states(env("compute/pipeline/state-machine-arn"))
    for cid in ids:
        specs += metrics.emr(cid)
    if config["pipeline"]["neptuneLoad"] == "true":
        specs += metrics.neptune(env.name + "-graph")
    tables = [env("data/dynamodb/%s" % t) for t in ("run-ledger", "researcher-metric")]
    specs += metrics.dynamodb(tables)
    common.collect_cloudwatch(aws, out, specs, start, end)
    collect_s3(aws, out, env, label, ids)


def run(ctx):
    aws, out, env, config = ctx.aws, ctx.out, ctx.env, ctx.config
    label, record = find_pipeline_run(ctx.root, ctx.commit, config["pipeline"])
    with open(record, encoding="utf-8") as h:
        out.write_text("pipeline-run-start.txt", h.read())
    sm = env("compute/pipeline/state-machine-arn")
    arn = sm.replace(":stateMachine:", ":execution:") + ":" + label
    name = "%s-%s" % (env.name, label)
    neptune_on = config["pipeline"]["neptuneLoad"] == "true"
    say("watching pipeline run %s" % label)
    say(abort_text(env.name.split("-", 1)[1], label, neptune_on))
    while True:
        desc = aws.call("stepfunctions", "describe-execution", "--execution-arn", arn)
        start = parse_ts(desc["startDate"])
        at = common.now()
        clusters = pipeline_clusters(aws, name, start)
        instances = []
        groups = []
        for c in clusters:
            instances += list_instances(aws, c["Id"])
            reply = aws.call("emr", "list-instance-groups", "--cluster-id", c["Id"], soft=True)
            groups += [{"cluster": c["Id"], "type": g.get("InstanceGroupType"), "requested": g.get("RequestedInstanceCount"),
                        "running": g.get("RunningInstanceCount"), "state": g.get("Status", {}).get("State")}
                       for g in (reply or {}).get("InstanceGroups", [])]
        hist = aws.call("stepfunctions", "get-execution-history", "--execution-arn", arn, soft=True, timeout=300)
        states = state_times(hist or {})
        avg, mx = neptune_recent(aws, out, env.name + "-graph", start, at) if neptune_on else ([], [])
        stop_at = parse_ts(desc["stopDate"]) if desc.get("stopDate") else at
        emr_cost, nep_cost = running_cost(instances, avg, stop_at, config["prices"])
        load = states.get("NeptuneBulkLoad", (None, None))
        obs = {
            "elapsedMinutes": (stop_at - start).total_seconds() / 60.0,
            "neptuneStepMinutes": (at - load[0]).total_seconds() / 60.0 if load[0] and not load[1] else None,
            "recentNcu": mx[-10:],
            "costUsd": emr_cost + nep_cost,
            "activeInstances": sum(1 for i in instances if i.get("Status", {}).get("State") in ("PROVISIONING", "BOOTSTRAPPING", "RUNNING", "AWAITING_FULFILLMENT")),
            "loadReached": load[0] is not None,
        }
        current = [n for n, (a, b) in states.items() if a and not b]
        out.line("capacity-samples.jsonl", {"status": desc["status"], "state": current, "groups": groups,
                                            "activeInstances": obs["activeInstances"], "emrCostUsd": emr_cost,
                                            "neptuneCostUsd": nep_cost, "ncuMax": mx[-1] if mx else None})
        say("status=%s state=%s minutes=%.0f instances=%d groups=%s ncu=%s cost-emr=%.2f cost-neptune=%.2f"
            % (desc["status"], ",".join(current) or "-", obs["elapsedMinutes"], obs["activeInstances"],
               "/".join("%s:%s>%s" % (g["type"], g["requested"], g["running"]) for g in groups) or "-",
               mx[-1] if mx else "-", emr_cost, nep_cost))
        if desc["status"] != "RUNNING":
            break
        for line in advisories(obs, config["stop"]):
            out.line("advisories.jsonl", {"advisory": line})
            say("==> %s-ADVISORY: %s" % (line.split()[0], line.split(" ", 1)[1]))
        if time.monotonic() >= ctx.deadline:
            raise Stop("the watch reached its time limit with the execution still RUNNING: run this manifest again to keep watching")
        time.sleep(config["sampleSeconds"])
    say("execution ended %s; waiting %ss for metrics and EMR logs" % (desc["status"], config["settleSeconds"]))
    time.sleep(config["settleSeconds"])
    collect_after(aws, out, env, config, label, arn, pipeline_clusters(aws, name, start))
    say("==> next: scripts/run-bounded-pipeline.sh --env %s --finish %s" % (env.name.split("-", 1)[1], label))
    summary = {"pipelineRun": label, "executionStatus": desc["status"], "startDate": iso(parse_ts(desc["startDate"])),
               "stopDate": iso(parse_ts(desc["stopDate"]))}
    if desc["status"] != "SUCCEEDED":
        ctx.summary.update(summary)
        raise Stop("pipeline execution %s ended %s (collected; this is a failed run and stays in the results)" % (label, desc["status"]))
    return summary
