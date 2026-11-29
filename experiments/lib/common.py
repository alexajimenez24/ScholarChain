"""Shared helpers of the Phase 15 experiment runners. Owner: experiment-engineer.

Standard library only. AWS is reached only through the `aws` CLI (credentials: whatever
AWS_PROFILE the human exported; run-experiment.sh requires the deployment role). Every
file written here is create-only ("x" mode): nothing is ever overwritten. Every string
that reaches disk or stdout is redacted of the account ID. No token, header or secret is
ever written.
"""

import base64
import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import time

REGION = os.environ.get("AWS_REGION", "us-east-2")
SERVICES = ("query-service", "graph-service", "embedding-worker")
# Keys that can carry a person's name or login (owner tag, creator ARN): never stored.
DROPPED_KEYS = {"Tags", "tags", "createdBy", "CreatedBy"}
_ACCOUNT = {"id": ""}


class Stop(Exception):
    """A stop condition or a failed precondition: the run ends and is recorded."""


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t=None):
    return (t or now()).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def parse_ts(v):
    """AWS CLI timestamps: ISO 8601 text or epoch seconds."""
    if isinstance(v, (int, float)):
        return dt.datetime.fromtimestamp(v, dt.timezone.utc)
    t = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


# ----- redaction ---------------------------------------------------------------------
_RULES = (
    (re.compile(r"(arn:aws[a-z-]*:[a-z0-9-]*:[a-z0-9-]*:)\d{12}(?=[:/])"), r"\1<account-id>"),
    (re.compile(r"\d{12}(?=\.dkr\.ecr\.)"), "<account-id>"),
    (re.compile(r"(amazonaws\.com/)\d{12}(?=/|$)"), r"\1<account-id>"),
    (re.compile(r"(assumed-role/[A-Za-z0-9+=,.@_-]+/)[A-Za-z0-9+=,.@_-]+"), r"\1<session>"),
    (re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}"), "Bearer <redacted>"),
)


def redact_text(s):
    if _ACCOUNT["id"]:
        s = s.replace(_ACCOUNT["id"], "<account-id>")
    for pattern, repl in _RULES:
        s = pattern.sub(repl, s)
    return s


def redact(v):
    if isinstance(v, str):
        return redact_text(v)
    if isinstance(v, dict):
        return {k: redact(x) for k, x in v.items() if k not in DROPPED_KEYS}
    if isinstance(v, (list, tuple)):
        return [redact(x) for x in v]
    return v


def say(msg):
    print("%s %s" % (iso(), redact_text(str(msg))), flush=True)


# ----- create-only output ------------------------------------------------------------
class Out:
    """One run's output folder. Each file is created once; JSON lines files stay open for
    appends during the run that created them."""

    def __init__(self, root, run_id):
        self.root = root
        self.run_id = run_id
        self._lines = {}
        self._lock = threading.Lock()
        os.makedirs(root, exist_ok=True)

    def path(self, name):
        p = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def write_json(self, name, value):
        with open(self.path(name), "x", encoding="utf-8") as h:
            json.dump(redact(value), h, indent=1, sort_keys=True)
            h.write("\n")

    def write_text(self, name, text):
        with open(self.path(name), "x", encoding="utf-8") as h:
            h.write(redact_text(text))

    def line(self, name, record):
        row = {"ts": iso(), "runId": self.run_id}
        row.update(record)
        with self._lock:
            h = self._lines.get(name)
            if h is None:
                h = self._lines[name] = open(self.path(name), "x", encoding="utf-8")
            h.write(json.dumps(redact(row), sort_keys=True) + "\n")
            h.flush()

    def close(self):
        for h in self._lines.values():
            h.close()
        self._lines = {}


# ----- AWS CLI -----------------------------------------------------------------------
class Aws:
    """`runner(argv, timeout) -> (rc, stdout, stderr)` is replaced by a fake in tests."""

    def __init__(self, out=None, runner=None):
        self.out = out
        self.runner = runner or self._run

    @staticmethod
    def _run(argv, timeout):
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
        return p.returncode, p.stdout, p.stderr

    def call(self, *args, parse=True, timeout=120, soft=False):
        """soft=True: a failed call is recorded in errors.jsonl and returns None, so a
        collector keeps the rest of the data and the gap stays visible."""
        argv = ["aws", "--region", REGION, "--no-cli-pager"] + list(args)
        if parse:
            argv += ["--output", "json"]
        try:
            rc, so, se = self.runner(argv, timeout)
        except subprocess.TimeoutExpired:
            rc, so, se = 124, "", "timed out after %ss" % timeout
        if rc != 0:
            why = "aws %s %s failed rc=%s: %s" % (args[0], args[1], rc, se.strip()[-600:])
            if soft:
                if self.out:
                    self.out.line("errors.jsonl", {"kind": "aws", "error": why})
                say("GAP " + why)
                return None
            raise Stop(redact_text(why))
        if not parse:
            return so
        return json.loads(so) if so.strip() else {}

    def identity(self):
        """Loads the account ID for redaction only; it is never stored or printed."""
        who = self.call("sts", "get-caller-identity")
        _ACCOUNT["id"] = str(who.get("Account", ""))

    def ssm(self, name):
        return self.call("ssm", "get-parameter", "--name", name)["Parameter"]["Value"]


class Env:
    """The deployed names, read from SSM (no name is typed or guessed)."""

    def __init__(self, aws, env):
        self.aws = aws
        self.prefix = "/scholarchain/%s/" % env
        self.name = "scholarchain-%s" % env
        self._cache = {}

    def __call__(self, suffix):
        if suffix not in self._cache:
            self._cache[suffix] = self.aws.ssm(self.prefix + suffix)
        return self._cache[suffix]


# ----- CloudWatch --------------------------------------------------------------------
def window(start, end):
    """The run window widened to whole minutes."""
    s = start.replace(second=0, microsecond=0)
    e = end.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
    return s, e


def metric_query(i, spec):
    if "search" in spec:
        expr = "SEARCH('%s', '%s', 60)" % (spec["search"], spec["stat"])
        return {"Id": "m%d" % i, "Expression": expr, "ReturnData": True}
    return {
        "Id": "m%d" % i,
        "Label": spec["label"],
        "ReturnData": True,
        "MetricStat": {
            "Metric": {
                "Namespace": spec["namespace"],
                "MetricName": spec["metric"],
                "Dimensions": [{"Name": k, "Value": v} for k, v in sorted(spec["dimensions"].items())],
            },
            "Period": 60,
            "Stat": spec["stat"],
        },
    }


def metric_batches(specs):
    """Index batches for get-metric-data: at most 100 plain queries, and SEARCH
    expressions apart in batches of 5 (limit as remembered, not verified offline)."""
    plain = [i for i, sp in enumerate(specs) if "search" not in sp]
    search = [i for i, sp in enumerate(specs) if "search" in sp]
    return ([plain[i : i + 100] for i in range(0, len(plain), 100)]
            + [search[i : i + 5] for i in range(0, len(search), 5)])


def collect_cloudwatch(aws, out, specs, start, end, name="cloudwatch.json"):
    """Pulls every spec at 60 s for the run window. An empty series is kept as empty."""
    s, e = window(start, end)
    series = []
    gaps = []
    for batch in metric_batches(specs):
        chunk = [specs[i] for i in batch]
        queries = [metric_query(i, specs[i]) for i in batch]
        reply = aws.call(
            "cloudwatch", "get-metric-data",
            "--start-time", s.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "--end-time", e.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "--scan-by", "TimestampAscending",
            "--metric-data-queries", json.dumps(queries),
            soft=True, timeout=180,
        )
        if reply is None:
            gaps.extend(sp["label"] for sp in chunk)
            continue
        for r in reply.get("MetricDataResults", []):
            sp = specs[int(r["Id"][1:])]
            series.append(
                {
                    "key": sp["label"],
                    "label": r.get("Label", sp["label"]),
                    "stat": sp["stat"],
                    "nameVerified": sp.get("verified", "no"),
                    "status": r.get("StatusCode"),
                    "timestamps": [iso(parse_ts(t)) for t in r.get("Timestamps", [])],
                    "values": r.get("Values", []),
                }
            )
    out.write_json(
        name,
        {
            "runId": out.run_id,
            "region": REGION,
            "periodSeconds": 60,
            "startTime": iso(s),
            "endTime": iso(e),
            "pulledAt": iso(),
            "requested": [sp["label"] for sp in specs],
            "failedToPull": gaps,
            "series": series,
        },
    )


# ----- ECS ---------------------------------------------------------------------------
def ecs_sample(aws, out, cluster, phase):
    reply = aws.call("ecs", "describe-services", "--cluster", cluster, "--services", *SERVICES, soft=True)
    if reply is None:
        return {}
    seen = {}
    for s in reply.get("services", []):
        row = {
            "phase": phase,
            "service": s["serviceName"],
            "desired": s.get("desiredCount"),
            "running": s.get("runningCount"),
            "pending": s.get("pendingCount"),
        }
        seen[s["serviceName"]] = row
        out.line("ecs-samples.jsonl", row)
    return seen


def collect_ecs_events(aws, out, cluster, start):
    """Scale-out and scale-in evidence: Application Auto Scaling activities, ECS service
    events and stopped tasks."""
    activities = aws.call(
        "application-autoscaling", "describe-scaling-activities",
        "--service-namespace", "ecs", soft=True,
    )
    if activities is not None:
        mine = [
            a for a in activities.get("ScalingActivities", [])
            if a.get("ResourceId", "").startswith("service/%s/" % cluster)
            and parse_ts(a["StartTime"]) >= start - dt.timedelta(minutes=5)
        ]
        out.write_json("scaling-activities.json", mine)
    reply = aws.call("ecs", "describe-services", "--cluster", cluster, "--services", *SERVICES, soft=True)
    if reply is not None:
        out.write_json(
            "ecs-service-events.json",
            [
                {"service": s["serviceName"], "createdAt": e.get("createdAt"), "message": e.get("message")}
                for s in reply.get("services", [])
                for e in s.get("events", [])
                if parse_ts(e["createdAt"]) >= start - dt.timedelta(minutes=5)
            ],
        )
    listed = aws.call("ecs", "list-tasks", "--cluster", cluster, "--desired-status", "STOPPED", soft=True)
    if listed and listed.get("taskArns"):
        tasks = aws.call("ecs", "describe-tasks", "--cluster", cluster, "--tasks", *listed["taskArns"][:100], soft=True)
        if tasks is not None:
            keep = ("taskArn", "group", "createdAt", "startedAt", "stoppedAt", "stopCode", "stoppedReason", "lastStatus")
            out.write_json(
                "ecs-stopped-tasks.json",
                [
                    dict({k: t.get(k) for k in keep}, containers=[
                        {k: c.get(k) for k in ("name", "exitCode", "reason")} for c in t.get("containers", [])
                    ])
                    for t in tasks.get("tasks", [])
                ],
            )


def set_service(aws, out, cluster, service, minimum, maximum, desired):
    """The only ECS writes of the runners: the scalable-target bounds and the desired
    count of one service, never above the manifest's maxEcsTasks."""
    cap = int(os.environ.get("SCHOLARCHAIN_EXPERIMENT_MAX_ECS_TASKS", "0"))
    if maximum > cap or desired > cap or minimum > cap:
        raise Stop("refused: %s min=%s max=%s desired=%s exceeds maxEcsTasks=%s" % (service, minimum, maximum, desired, cap))
    aws.call(
        "application-autoscaling", "register-scalable-target",
        "--service-namespace", "ecs", "--scalable-dimension", "ecs:service:DesiredCount",
        "--resource-id", "service/%s/%s" % (cluster, service),
        "--min-capacity", str(minimum), "--max-capacity", str(maximum),
    )
    aws.call("ecs", "update-service", "--cluster", cluster, "--service", service, "--desired-count", str(desired))
    out.line("actions.jsonl", {"action": "set-service", "service": service, "min": minimum, "max": maximum, "desired": desired})


def wait_running(aws, out, cluster, service, count, seconds, sleep=time.sleep):
    end = time.monotonic() + seconds
    while True:
        s = ecs_sample(aws, out, cluster, "wait").get(service, {})
        if s.get("running") == count and s.get("pending") == 0:
            return
        if time.monotonic() >= end:
            raise Stop("%s did not reach running=%s within %ss (last %s)" % (service, count, seconds, s))
        sleep(15)


# ----- Queue -------------------------------------------------------------------------
QUEUE_ATTRS = ("ApproximateNumberOfMessages", "ApproximateNumberOfMessagesNotVisible", "ApproximateNumberOfMessagesDelayed")


def queue_depth(aws, url, soft=False):
    reply = aws.call("sqs", "get-queue-attributes", "--queue-url", url, "--attribute-names", *QUEUE_ATTRS, soft=soft)
    if reply is None:
        return None
    a = reply.get("Attributes", {})
    return {
        "visible": int(a.get(QUEUE_ATTRS[0], 0)),
        "inFlight": int(a.get(QUEUE_ATTRS[1], 0)),
        "delayed": int(a.get(QUEUE_ATTRS[2], 0)),
    }


# ----- API client token --------------------------------------------------------------
def api_token(environ, need_seconds, clock=time.time):
    """The Cognito access token the human exported (SCHOLARCHAIN_SMOKE_TOKEN, the same
    variable scripts/smoke-test.sh uses). It stays in memory: never logged or stored."""
    token = environ.get("SCHOLARCHAIN_SMOKE_TOKEN", "")
    if not token:
        raise Stop("SCHOLARCHAIN_SMOKE_TOKEN is not set (experiments/README.md, 'API token')")
    try:
        body = token.split(".")[1]
        exp = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))["exp"]
    except (IndexError, KeyError, ValueError):
        raise Stop("SCHOLARCHAIN_SMOKE_TOKEN is not a JWT with an exp claim") from None
    left = int(exp - clock())
    if left < need_seconds:
        raise Stop("the token expires in %ss, the run needs %ss: get a new one" % (left, need_seconds))
    return token


def fail(msg):
    sys.stderr.write("==> [experiment] FAILED: %s\n" % redact_text(msg))
    sys.exit(1)
