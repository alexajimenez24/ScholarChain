"""The one dispatcher behind every experiments/<id>/run.sh.

run-experiment.sh pins the manifest (signed in the human gate) which pins the entrypoint
SHA-256 and, through the argument config-sha256=<hex>, this experiment's config.json.
The library code is pinned by the approved commit (clean tree).

Output: SCHOLARCHAIN_EXPERIMENT_OUT (target/experiments/<id>/<run>/), create-only.
lib/import_raw.py copies it into experiments/<id>/raw/<run>/ after all runs, because new
files under experiments/ would make the tree dirty and block the next run."""

import hashlib
import json
import os
import signal
import subprocess
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import common  # noqa: E402
import embedding_backlog  # noqa: E402
import failure_poison  # noqa: E402
import pipeline_watch  # noqa: E402
import query_load  # noqa: E402
import retrieval_capture  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNNERS = {"pipeline": pipeline_watch.run, "backlog": embedding_backlog.run, "load": query_load.run,
           "poison": failure_poison.run, "capture": retrieval_capture.run}


def load_config(path, args):
    with open(path, "rb") as h:
        raw = h.read()
    pinned = [a.split("=", 1)[1] for a in args if a.startswith("config-sha256=")]
    if len(pinned) != 1 or hashlib.sha256(raw).hexdigest() != pinned[0]:
        raise common.Stop("config.json does not match the manifest's config-sha256 argument")
    return json.loads(raw)


def load_benchmark(root, spec):
    with open(os.path.join(root, spec["path"]), "rb") as h:
        raw = h.read()
    if hashlib.sha256(raw).hexdigest() != spec["sha256"]:
        raise common.Stop("the benchmark question file does not match the pinned SHA-256")
    d = json.loads(raw)
    nodes = []
    for q in d["questions"]:
        for k in ("researcherId", "top", "runnerUp"):
            v = q.get("expected", {}).get(k) if isinstance(q.get("expected"), dict) else None
            if isinstance(v, str) and v.startswith(("orcid:", "sc:r:")) and v not in nodes:
                nodes.append(v)
    return {"version": d["version"], "sha256": spec["sha256"], "questions": d["questions"], "nodeIds": nodes}


class Context:
    def __init__(self, aws, out, env, config, commit, max_ecs, deadline, environ=None, root=ROOT):
        self.aws, self.out, self.env, self.config = aws, out, env, config
        self.commit, self.max_ecs, self.deadline, self.root = commit, max_ecs, deadline, root
        self.environ = os.environ if environ is None else environ
        self.summary = {}

    def benchmark(self):
        return load_benchmark(self.root, self.config["benchmark"])


def main(argv):
    config_path, args = argv[0], argv[1:]
    need = ("SCHOLARCHAIN_ENV", "SCHOLARCHAIN_EXPERIMENT_ID", "SCHOLARCHAIN_EXPERIMENT_RUN",
            "SCHOLARCHAIN_EXPERIMENT_OUT", "SCHOLARCHAIN_EXPERIMENT_MAX_ECS_TASKS")
    missing = [n for n in need if not os.environ.get(n)]
    if missing:
        common.fail("run this only through scripts/run-experiment.sh (missing %s)" % ", ".join(missing))
    try:
        config = load_config(config_path, args)
    except common.Stop as e:
        common.fail(str(e))
    env_name, run_id = os.environ["SCHOLARCHAIN_ENV"], os.environ["SCHOLARCHAIN_EXPERIMENT_RUN"]
    out = common.Out(os.environ["SCHOLARCHAIN_EXPERIMENT_OUT"], run_id)
    commit = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    meta = {"experimentId": os.environ["SCHOLARCHAIN_EXPERIMENT_ID"], "runId": run_id, "commitSha": commit,
            "environment": env_name, "region": common.REGION, "snapshot": config["snapshot"], "configuration": config,
            "limits": {"maxEcsTasks": int(os.environ["SCHOLARCHAIN_EXPERIMENT_MAX_ECS_TASKS"]),
                       "maxEmrInstances": int(os.environ.get("SCHOLARCHAIN_EXPERIMENT_MAX_EMR_INSTANCES", "0"))},
            "startTime": common.iso()}
    out.write_json("meta.json", meta)
    status, error, summary = "failed", None, {}
    ctx = None

    def on_term(signum, _frame):
        raise common.Stop("interrupted by signal %d" % signum)

    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(s, on_term)
    try:
        if config["runner"] == "derived":
            say = config["note"]
            common.say(say)
            summary = {"note": say}
        else:
            aws = common.Aws(out)
            aws.identity()
            ctx = Context(aws, out, common.Env(aws, env_name), config, commit, meta["limits"]["maxEcsTasks"],
                          time.monotonic() + config["watchMinutes"] * 60)
            summary = RUNNERS[config["runner"]](ctx)
        status = "succeeded"
    except common.Stop as e:
        error = str(e)
    except Exception as e:  # noqa: BLE001 - a crashed run is still a recorded run
        error = "%s: %s" % (type(e).__name__, e)
        out.write_text("traceback.txt", traceback.format_exc())
    finally:
        if ctx is not None:
            summary = dict(ctx.summary, **(summary or {}))
        out.write_json("run-end.json", {"runId": run_id, "commitSha": commit, "region": common.REGION,
                                        "status": status, "error": error, "endTime": common.iso(), "summary": summary})
        out.close()
    common.say("run %s %s%s" % (run_id, status, "" if error is None else ": " + error))
    return 0 if status == "succeeded" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
