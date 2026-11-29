"""A small HTTPS client for the deployed API (one persistent connection per thread). The
bearer token lives only in memory; no header is ever logged."""

import http.client
import json
import threading
import time
import urllib.parse

import common
import metrics
from common import Stop, say


class Api:
    def __init__(self, endpoint, token, timeout=35.0, connect=None):
        u = urllib.parse.urlsplit(endpoint)
        if u.scheme != "https" or not u.hostname:
            raise Stop("the API endpoint from SSM is not an https URL")
        self.host = u.hostname
        self.timeout = timeout
        self._token = token
        self._local = threading.local()
        self._connect = connect or (lambda: http.client.HTTPSConnection(self.host, timeout=self.timeout))

    def __repr__(self):
        return "Api(<endpoint>, <token redacted>)"

    def request(self, method, path, body=None, headers=None):
        """(status, headers, parsed body or text, latency ms). status 0 = no response."""
        h = {"Authorization": "Bearer " + self._token, "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        h.update(headers or {})
        conn = getattr(self._local, "conn", None) or self._connect()
        self._local.conn = conn
        t0 = time.monotonic()
        try:
            conn.request(method, path, body=data, headers=h)
            r = conn.getresponse()
            raw = r.read().decode("utf-8", errors="replace")
            ms = (time.monotonic() - t0) * 1000.0
        except (OSError, http.client.HTTPException) as e:
            ms = (time.monotonic() - t0) * 1000.0
            conn.close()
            self._local.conn = None
            return 0, {}, {"clientError": type(e).__name__}, ms
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = {"nonJson": raw[:2000]}
        kept = {k.lower(): v for k, v in r.getheaders() if k.lower() in ("x-request-id", "x-trace-id", "idempotent-replayed", "retry-after")}
        return r.status, kept, parsed, ms


def wait_ready(api, out, probe_question, seconds, services=("query",), sleep=time.sleep):
    """query-service is ready when POST /v1/query answers 200 (503 until the served run is
    loaded). The probe names an unknown researcher, so it abstains and calls no model."""
    t0 = time.monotonic()
    pending = set(services)
    while pending:
        if "query" in pending:
            status, _, _, ms = api.request("POST", "/v1/query", {"question": probe_question})
            out.line("readiness.jsonl", {"probe": "query", "status": status, "latencyMs": round(ms, 1)})
            if status == 200:
                pending.discard("query")
        if "graph" in pending:
            status, _, _, ms = api.request("GET", "/v1/graph/nodes/readiness-probe")
            out.line("readiness.jsonl", {"probe": "graph", "status": status, "latencyMs": round(ms, 1)})
            if status in (200, 404):
                pending.discard("graph")
        if status in (401, 403):
            raise Stop("the API refused the token (%s)" % status)
        if pending and time.monotonic() - t0 >= seconds:
            raise Stop("not ready after %ss: %s" % (seconds, sorted(pending)))
        if pending:
            sleep(10)
    took = round(time.monotonic() - t0, 1)
    say("ready after %ss" % took)
    return took


def service_metrics(env, services):
    cluster = env("app/ecs/cluster-name")
    tables = [env("data/dynamodb/%s" % t) for t in ("run-ledger", "entity-link-cache", "query-session", "evidence-bundle", "artifact-registry", "researcher-metric")]
    return (metrics.ecs(cluster, services) + metrics.api(env("app/api/id")) + metrics.services_http()
            + metrics.dynamodb(tables) + metrics.neptune(env.name + "-graph") + metrics.bedrock())


def settle(seconds):
    say("waiting %ss for CloudWatch" % seconds)
    time.sleep(seconds)


__all__ = ["Api", "wait_ready", "service_metrics", "settle", "common"]
