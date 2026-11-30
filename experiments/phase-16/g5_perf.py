"""Group 5 (performance and elasticity), recomputed from experiment B's frozen raw data.

B is one pipeline execution. It was collected twice: A1 = exp-20261129t161731z (live
watcher, failed) and B1 = exp-20261130t041558z (after-run collection, failed). "A1" is a
collection label, not experiment A. Nothing here is a repetition.

Every input is checked against the freeze list. The numbers of the Phase 15 report and
the cells of experiments/derived/ are only compared with the recomputed values.
Writes results/g5-perf.json and results/g5-tables.md.

Usage: python3 -I -B experiments/phase-16/g5_perf.py
"""

import collections
import csv
import datetime as dt
import json
import pathlib
import sys

sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "lib"))
from frozen import Frozen, write_json, write_text  # noqa: E402

F = Frozen()
F.path("experiments/lib/common.py")
F.path("experiments/lib/pipeline_watch.py")
import common  # noqa: E402  (the committed collector; only parse_ts and window are used)

RAW = "experiments/b-emr-burst/raw/"
A1 = RAW + "exp-20261129t161731z/"
B1 = RAW + "exp-20261130t041558z/"
CL = "emr/j-00958253RGZVH6EVRQG6/"
LOGS = B1 + "emr-step-logs/j-00958253RGZVH6EVRQG6/"
SCALED = "i-0ef580babd641ed0d"
CST = dt.timezone(dt.timedelta(hours=-6))
ts = common.parse_ts


def lines(path):
    return [json.loads(x) for x in F.path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def text_lines(path):
    return F.path(path).read_text(encoding="utf-8", errors="replace").splitlines()


def secs(a, b):
    return round((b - a).total_seconds(), 3)


def both(t):
    def f(z):
        return t.astimezone(z).strftime("%Y-%m-%dT%H:%M:%S.") + "%03d" % (t.microsecond // 1000)

    return {"utc": f(dt.timezone.utc) + "Z", "cst": f(CST) + "-06:00"}


def main():
    meta = F.json(B1 + "meta.json")
    prices = meta["configuration"]["prices"]
    limits = meta["configuration"]["resourceLimits"]
    out = {"runCollections": {}}
    for label, base in (("A1", A1), ("B1", B1)):
        end = F.json(base + "run-end.json")
        out["runCollections"][label] = {"runId": end["runId"], "status": end["status"], "error": end["error"]}

    # Execution and states.
    desc = F.json(B1 + "describe-execution.json")
    start, stop = ts(desc["startDate"]), ts(desc["stopDate"])
    out["execution"] = {"status": desc["status"], "start": both(start), "stop": both(stop),
                        "seconds": secs(start, stop), "capSeconds": limits["executionTimeoutSeconds"],
                        "pipelineExecutions": 1}
    hist = F.json(B1 + "execution-history.json")
    hist = hist["events"]
    entered, exited, order = {}, {}, []
    for e in hist:
        if "stateEnteredEventDetails" in e:
            n = e["stateEnteredEventDetails"]["name"]
            entered[n] = ts(e["timestamp"])
            order.append(n)
        if "stateExitedEventDetails" in e:
            exited[e["stateExitedEventDetails"]["name"]] = ts(e["timestamp"])
    out["states"] = [
        {"state": n, "entered": both(entered[n]), "exited": both(exited[n]) if n in exited else None,
         "seconds": secs(entered[n], exited[n]) if n in exited else None,
         "secondsToExecutionStop": None if n in exited else secs(entered[n], stop)}
        for n in order]
    out["lastHistoryEvent"] = hist[-1]["type"]

    # EMR steps.
    steps = {}
    for s in F.json(B1 + CL + "steps.json")["Steps"]:
        tl = s["Status"]["Timeline"]
        a, b = ts(tl["StartDateTime"]), ts(tl["EndDateTime"])
        steps[s["Name"]] = {"id": s["Id"], "state": s["Status"]["State"], "start": both(a), "end": both(b),
                            "seconds": secs(a, b),
                            "stateChangeReason": s["Status"].get("StateChangeReason", {}).get("Message"),
                            "_a": a, "_b": b}
    out["steps"] = steps

    # Instances.
    inst = {}
    for i in F.json(B1 + CL + "instances.json")["Instances"]:
        tl = i["Status"]["Timeline"]
        c, r, e = ts(tl["CreationDateTime"]), ts(tl["ReadyDateTime"]), ts(tl["EndDateTime"])
        inst[i["Ec2InstanceId"]] = {
            "group": i["InstanceGroupId"], "created": both(c), "ready": both(r), "ended": both(e),
            "creationToReadySeconds": secs(c, r), "creationToEndSeconds": secs(c, e),
            "stateChangeReason": i["Status"]["StateChangeReason"], "_c": c, "_r": r, "_e": e}
    out["instances"] = inst
    policy = F.json(B1 + CL + "managed-scaling-policy.json")
    out["managedScalingPolicy"] = policy["ManagedScalingPolicy"]["ComputeLimits"]

    # Live samples (A1). A sample with an empty state list and no NCU is a failed read.
    samples = lines(A1 + "capacity-samples.jsonl")
    good = [(n, s) for n, s in enumerate(samples, 1) if s["ncuMax"] is not None]
    bad = [n for n, s in enumerate(samples, 1) if s["ncuMax"] is None]
    transitions = []
    for (n0, a), (n1, b) in zip(good, good[1:]):
        if a["activeInstances"] != b["activeInstances"]:
            transitions.append({"from": a["activeInstances"], "to": b["activeInstances"],
                                "lastBefore": {"line": n0, "ts": a["ts"], "state": a["state"]},
                                "firstAfter": {"line": n1, "ts": b["ts"], "state": b["state"]},
                                "bracketSeconds": secs(ts(a["ts"]), ts(b["ts"]))})
    gaps = [secs(ts(a["ts"]), ts(b["ts"])) for (_, a), (_, b) in zip(good, good[1:])]
    out["liveSamples"] = {
        "lines": len(samples), "goodSamples": len(good), "failedReadLines": bad,
        "firstGood": good[0][1]["ts"], "lastGood": good[-1][1]["ts"],
        "minGapSeconds": min(gaps), "maxGapSeconds": max(gaps), "transitions": transitions,
        "samplesWithInstanceGroupData": sum(1 for s in samples if s["groups"]),
        "countedStates": "PROVISIONING, BOOTSTRAPPING, RUNNING, AWAITING_FULFILLMENT"}
    b1_samples = lines(B1 + "capacity-samples.jsonl")
    out["collectionSamples"] = {"lines": len(b1_samples), "sample": b1_samples[-1]}

    # Intervals between recorded events. None of them is a scaling delay: the
    # managed-scaling decision and the removal request are not recorded.
    x = inst[SCALED]
    out["intervalsSeconds"] = {
        "scaledInstanceCreationToReady": secs(x["_c"], x["_r"]),
        "scaledInstanceReadyToHadoopStepEnd": secs(x["_r"], steps["hadoop-ingest"]["_b"]),
        "hadoopStepStartToScaledInstanceCreation": secs(steps["hadoop-ingest"]["_a"], x["_c"]),
        "sparkStepEndToScaledInstanceEnd": secs(steps["spark-analytics"]["_b"], x["_e"]),
        "sparkStateExitToScaledInstanceEnd": secs(exited["SparkAnalytics"], x["_e"]),
        "executionStopToNeptuneStepEnd": secs(stop, steps["neptune-load"]["_b"]),
        "executionStopToOtherInstancesEnd": sorted(secs(stop, v["_e"]) for k, v in inst.items() if k != SCALED),
        "stateExitMinusStepEnd": {
            "HadoopIngest": secs(steps["hadoop-ingest"]["_b"], exited["HadoopIngest"]),
            "EntityResolution": secs(steps["entity-resolution"]["_b"], exited["EntityResolution"]),
            "SparkAnalytics": secs(steps["spark-analytics"]["_b"], exited["SparkAnalytics"])}}

    # Errors.
    counters = collections.defaultdict(int)
    failed_shuffles, jobs_ok, jobs_failed = [], 0, 0
    wanted = ("Launched map tasks", "Launched reduce tasks", "Failed map tasks", "Failed reduce tasks",
              "Killed map tasks", "Killed reduce tasks")
    for name in ("hadoop-ingest", "entity-resolution"):
        for line in text_lines(LOGS + steps[name]["id"] + "/syslog.txt"):
            k, sep, v = line.strip().partition("=")
            if sep and v.isdigit():
                if k in wanted:
                    counters[(name, k)] += int(v)
                if k == "Failed Shuffles":
                    failed_shuffles.append(int(v))
            jobs_ok += "completed successfully" in line and "mapreduce.Job" in line
            jobs_failed += "failed with state" in line
    nl = LOGS + steps["neptune-load"]["id"] + "/"
    stdout, stderr = text_lines(nl + "stdout.txt"), text_lines(nl + "stderr.txt")
    controller = text_lines(nl + "controller.txt")
    oom = "java.lang.OutOfMemoryError"
    err_counts = {}
    for label, base in (("A1", A1), ("B1", B1)):
        c = collections.Counter()
        for e in lines(base + "errors.jsonl"):
            c[e["error"].split(" failed rc=")[0]] += 1
        err_counts[label] = {"total": sum(c.values()), "byCall": dict(c)}
    hs = F.json(B1 + "manifests/hadoop/run-8f46260ecd2efb18-summary.json")["stages"]
    spark = F.json(B1 + "manifests/spark/run-72330a1a8e651ef2-summary.json")
    er = F.json(B1 + "manifests/er/run-5c802b508ee56a63-summary.json")
    out["errors"] = {
        "emrStepsByState": dict(collections.Counter(s["state"] for s in steps.values())),
        "mapReduceJobsCompletedLines": jobs_ok, "mapReduceJobsFailedLines": jobs_failed,
        "taskCounters": {"%s: %s" % k: v for k, v in sorted(counters.items())},
        "failedShufflesLines": len(failed_shuffles), "failedShufflesSum": sum(failed_shuffles),
        "loaderStdoutOomLines": sum(oom in s for s in stdout),
        "loaderStdoutFirstOomLine": next(n for n, s in enumerate(stdout, 1) if oom in s),
        "loaderStderrOomLines": sum("OutOfMemoryError" in s for s in stderr),
        "loaderStderrSigtermWarnings": sum("dispatching signal SIGTERM" in s for s in stderr),
        "loaderStdoutBoundLines": [s for s in stdout if "bounded by" in s and "PipelineCli" in s],
        "loaderLogLinesNamingLoadIdOrRecordCount": sum(
            any(w in s.lower() for w in ("loadid", "load id", "load_id", "totalrecords"))
            for s in stdout + stderr),
        "controllerTail": [s for s in controller if "exit code" in s or "total process run time" in s],
        "openAlexRejectedRecords": hs["J02-OPENALEX"]["counters"].get("REJECTED_RECORDS"),
        "sparkStatus": spark["status"], "sparkInvariantsChecked": spark["invariantsChecked"],
        "sparkInvariantFailures": spark["invariantFailures"],
        "sparkStageSecondsSum": round(sum(spark["stageSeconds"].values()), 3),
        "erDecisions": er["total"],
        "collectorErrorLines": err_counts}

    # CloudWatch, and the time window the committed collector would have sent.
    cw = F.json(B1 + "cloudwatch.json")
    returned = {s["key"] for s in cw["series"]}
    unverified = [s["key"] for s in cw["series"] if s["nameVerified"] == "no"]
    sent_s, sent_e = common.window(start, stop)
    fmt = "%Y-%m-%dT%H:%M:%SZ"  # the format string at the call site in common.py
    first = good[0][1]
    s_ok, e_ok = common.window(start.astimezone(dt.timezone.utc), ts(first["ts"]))
    max_minutes = int((e_ok - s_ok).total_seconds() // 60) + 1
    observed = first["neptuneCostUsd"] / prices["neptuneNcuHourUsd"] * 60
    ceiling = max_minutes * limits["neptuneMaxNcu"]
    out["cloudwatch"] = {
        "requested": len(cw["requested"]), "returnedSeries": len(cw["series"]),
        "returnedWithDatapoints": sum(1 for s in cw["series"] if s["values"]),
        "requestedWithoutSeries": sorted(set(cw["requested"]) - returned),
        "returnedWithUnverifiedName": len(unverified), "failedToPull": cw["failedToPull"],
        "recordedWindow": [cw["startTime"], cw["endTime"]]}
    out["collectorWindowDefect"] = {
        "startDateAsRecorded": desc["startDate"],
        "argumentsBuiltByCommittedCode": [sent_s.strftime(fmt), sent_e.strftime(fmt)],
        "executionInUtc": [both(start)["utc"], both(stop)["utc"]],
        "argumentWindowEndsBeforeExecutionStarts":
            dt.datetime.strptime(sent_e.strftime(fmt), fmt).replace(tzinfo=dt.timezone.utc) < start,
        "firstLiveSample": {"ts": first["ts"], "neptuneCostUsd": first["neptuneCostUsd"],
                            "impliedNcuMinutes": round(observed, 1),
                            "ceilingNcuMinutesIfWindowStartedAtExecutionStart": ceiling,
                            "minutesCounted": max_minutes, "maxNcu": limits["neptuneMaxNcu"],
                            "atLeastNcuMinutesFromOutsideThatWindow": round(observed - ceiling, 1)},
        "note": "The request actually sent to AWS is not stored in raw."}

    # Cost.
    hours = sum(v["creationToEndSeconds"] for v in inst.values()) / 3600
    emr = hours * prices["emrNodeHourUsd"]
    nep = out["collectionSamples"]["sample"]["neptuneCostUsd"]
    ep_old, ep_fix = 2 * 0.01 * 12.5, 2 * 0.01 * 12.1
    out["cost"] = {
        "emrInstanceHours": round(hours, 4), "emrNodeHourUsd": prices["emrNodeHourUsd"],
        "emrUsd": round(emr, 4),
        "scaledInstanceUsd": round(inst[SCALED]["creationToEndSeconds"] / 3600 * prices["emrNodeHourUsd"], 4),
        "neptuneSampleUsd": nep, "neptuneNcuHourUsd": prices["neptuneNcuHourUsd"],
        "neptuneSampleNcuHours": round(nep / prices["neptuneNcuHourUsd"], 3),
        "endpointUsdAt12_1h": round(ep_fix, 3), "endpointUsdAt12_5h": round(ep_old, 3),
        "endpointBasisNotRaw": "2 endpoints, 0.01 USD per hour, hours from the Phase 15 report and review",
        "sumUsdWith12_1h": round(emr + nep + ep_fix, 3),
        "sumUsdWith12_5h": round(emr + nep + ep_old, 3),
        "manifestCostBoundUsd": meta["configuration"]["costBoundUsd"],
        "priceSource": prices["source"],
        "lastGoodLiveSample": {k: good[-1][1][k] for k in ("ts", "emrCostUsd", "neptuneCostUsd")}}

    # Comparison with the Phase 15 report and with experiments/derived/.
    stage_csv = {}
    with open(F.path("experiments/derived/pipeline-stages.csv"), encoding="utf-8") as h:
        for row in csv.DictReader(h):
            stage_csv[row["state"]] = float(row["seconds"])
    with open(F.path("experiments/derived/pipeline-cost.csv"), encoding="utf-8") as h:
        cost_csv = list(csv.DictReader(h))
    report = text_lines("docs/agent-runs/phase-15/agent-report.md")
    checks = []

    def check(what, claimed, got, tolerance):
        checks.append({"what": what, "phase15": claimed, "recomputed": got,
                       "match": abs(claimed - got) <= tolerance})

    for row, key, step, stated in (
            (52, "HadoopIngest", "hadoop-ingest", 626), (53, "EntityResolution", "entity-resolution", 828),
            (54, "SparkAnalytics", "spark-analytics", 4108)):
        assert str(stated) in report[row - 1], row
        check("agent-report.md line %d, %s EMR step seconds" % (row, key), stated, steps[step]["seconds"], 1)
    for key, v in stage_csv.items():
        got = next(s["seconds"] for s in out["states"] if s["state"] == key)
        check("derived/pipeline-stages.csv %s" % key, v, got, 0.001)
    check("neptune-load step seconds ('about 8275')", 8275, steps["neptune-load"]["seconds"], 1)
    check("NeptuneBulkLoad seconds to the stop ('about 8266')", 8266,
          next(s["secondsToExecutionStop"] for s in out["states"] if s["state"] == "NeptuneBulkLoad"), 1)
    check("fourth node ready time in the hadoop step ('about 77 s')", 77,
          out["intervalsSeconds"]["scaledInstanceReadyToHadoopStepEnd"], 1)
    check("EMR cost USD", 2.674, round(emr, 4), 0.001)
    check("CloudWatch series 'all 30 came back empty'", 30, len(cw["series"]), 0)
    check("CloudWatch names never verified offline", 17, len(unverified), 0)
    out["comparisons"] = checks
    out["derivedCellsNotToQuote"] = {"pipeline-cost.csv": cost_csv}
    for group in (steps, inst):
        for v in group.values():
            for k in [k for k in v if k.startswith("_")]:
                del v[k]
    out["inputs"] = F.manifest()
    write_json("g5-perf.json", out)

    md = ["# Group 5 tables (generated by experiments/phase-16/g5_perf.py)", "",
          "One pipeline execution, status %s, %s s." % (desc["status"], out["execution"]["seconds"]), "",
          "## States and EMR steps (seconds)", "",
          "| State | State seconds | EMR step | Step seconds | Step state |", "|---|---|---|---|---|"]
    names = {"HadoopIngest": "hadoop-ingest", "EntityResolution": "entity-resolution",
             "SparkAnalytics": "spark-analytics", "NeptuneBulkLoad": "neptune-load"}
    for s in out["states"]:
        step = steps.get(names.get(s["state"], ""), {})
        shown = s["seconds"] if s["seconds"] is not None else "no exit; %s to the stop" % s["secondsToExecutionStop"]
        md.append("| %s | %s | %s | %s | %s |" % (s["state"], shown, names.get(s["state"], "-"),
                                                step.get("seconds", "-"), step.get("state", "-")))
    md += ["", "## Instance timeline (CST)", "",
           "| Instance | Created | Ready | Ended | Creation to ready s | Creation to end s | Reason message |",
           "|---|---|---|---|---|---|---|"]
    for k, v in sorted(inst.items(), key=lambda kv: kv[1]["created"]["utc"]):
        md.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            k, v["created"]["cst"], v["ready"]["cst"], v["ended"]["cst"], v["creationToReadySeconds"],
            v["creationToEndSeconds"], v["stateChangeReason"].get("Message")))
    md += ["", "## Live sample transitions (A1)", "",
           "| Change | Last sample before (line) | First sample after (line) | Bracket s |", "|---|---|---|---|"]
    for t in transitions:
        md.append("| %d to %d | %s (%d) | %s (%d) | %s |" % (
            t["from"], t["to"], t["lastBefore"]["ts"], t["lastBefore"]["line"],
            t["firstAfter"]["ts"], t["firstAfter"]["line"], t["bracketSeconds"]))
    md += ["", "## Comparisons with Phase 15 values", "",
           "| Item | Phase 15 | Recomputed | Match |", "|---|---|---|---|"]
    md += ["| %s | %s | %s | %s |" % (c["what"], c["phase15"], c["recomputed"], "yes" if c["match"] else "NO")
           for c in checks]
    write_text("g5-tables.md", "\n".join(md) + "\n")
    for key in ("execution", "intervalsSeconds", "liveSamples", "collectionSamples", "errors", "cloudwatch",
                "collectorWindowDefect", "cost"):
        print(key, json.dumps(out[key]))
    print("\n".join(md))
    print("inputs read: %d" % len(out["inputs"]))


main()
