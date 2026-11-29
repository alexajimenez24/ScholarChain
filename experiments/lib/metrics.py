"""CloudWatch metric catalog (60 s period). `verified` says where the name and dimensions
were checked offline: "code" (service source), "terraform" (an alarm or dashboard in
infra/stacks/observability/main.tf), or "no" (AWS's published name as remembered, NOT
verified offline; an empty series then means "check the name", not "zero")."""

EMF = "ScholarChain/Services"


def m(label, namespace, metric, dims, stat, verified):
    return {"label": label, "namespace": namespace, "metric": metric, "dimensions": dims, "stat": stat, "verified": verified}


def ecs(cluster, services):
    out = []
    for s in services:
        d = {"ClusterName": cluster, "ServiceName": s}
        for name, v in (("CPUUtilization", "terraform"), ("MemoryUtilization", "terraform")):
            for stat in ("Average", "Maximum"):
                out.append(m("ecs.%s.%s.%s" % (s, name, stat), "AWS/ECS", name, d, stat, v))
    return out


def api(api_id):
    d = {"ApiId": api_id}
    out = [m("apigw.%s.Sum" % n, "AWS/ApiGateway", n, d, "Sum", v) for n, v in (("Count", "terraform"), ("4xx", "terraform"), ("5xx", "terraform"))]
    for n, v in (("Latency", "terraform"), ("IntegrationLatency", "no")):
        out += [m("apigw.%s.%s" % (n, s), "AWS/ApiGateway", n, d, s, v) for s in ("p50", "p95", "p99")]
    return out


def services_http():
    """HTTP services' EMF metrics; dimensions {Service, Operation} (ServiceKit.scala)."""
    out = []
    for name, stat in (("Requests", "Sum"), ("ClientErrors", "Sum"), ("ServerErrors", "Sum"), ("LatencyMs", "p50"), ("LatencyMs", "p95"), ("LatencyMs", "p99")):
        out.append({"label": "emf.%s.%s" % (name, stat), "stat": stat, "verified": "code",
                    "search": '{%s,Operation,Service} MetricName="%s"' % (EMF, name)})
    return out


def worker():
    """Worker EMF metrics; dimension {Service} (EmbeddingWorker.scala emit)."""
    return [m("emf.worker.%s" % n, EMF, n, {"Service": "embedding-worker"}, "Sum", "code")
            for n in ("Received", "Acknowledged", "Malformed", "Rejected", "FailedBatches", "VectorsWritten")]


def sqs(queue, dlq):
    out = []
    for q, tag in ((queue, "queue"), (dlq, "dlq")):
        d = {"QueueName": q}
        for n, s, v in (
            ("ApproximateNumberOfMessagesVisible", "Maximum", "terraform"),
            ("ApproximateAgeOfOldestMessage", "Maximum", "terraform"),
            ("ApproximateNumberOfMessagesNotVisible", "Maximum", "no"),
            ("NumberOfMessagesSent", "Sum", "no"),
            ("NumberOfMessagesReceived", "Sum", "no"),
            ("NumberOfMessagesDeleted", "Sum", "no"),
        ):
            out.append(m("sqs.%s.%s" % (tag, n), "AWS/SQS", n, d, s, v))
    return out


def dynamodb(tables):
    out = []
    for t in tables:
        d = {"TableName": t}
        for n, v in (("ConsumedReadCapacityUnits", "terraform"), ("ConsumedWriteCapacityUnits", "terraform"),
                     ("ReadThrottleEvents", "no"), ("WriteThrottleEvents", "no")):
            out.append(m("ddb.%s.%s" % (t, n), "AWS/DynamoDB", n, d, "Sum", v))
    out.append({"label": "ddb.ThrottledRequests.Sum", "stat": "Sum", "verified": "terraform",
                "search": '{AWS/DynamoDB,Operation,TableName} MetricName="ThrottledRequests"'})
    return out


def neptune(cluster):
    d = {"DBClusterIdentifier": cluster}
    return [m("neptune.%s.%s" % (n, s), "AWS/Neptune", n, d, s, v) for n, s, v in (
        ("ServerlessDatabaseCapacity", "Average", "terraform"), ("ServerlessDatabaseCapacity", "Maximum", "terraform"),
        ("CPUUtilization", "Average", "terraform"), ("OpenCypherRequestsPerSec", "Average", "no"))]


def bedrock():
    """By ModelId (SEARCH, because the ModelId value of an inference-profile call is not
    verified offline)."""
    out = []
    for n, s, v in (("Invocations", "Sum", "terraform"), ("InputTokenCount", "Sum", "terraform"),
                    ("OutputTokenCount", "Sum", "terraform"), ("InvocationThrottles", "Sum", "terraform"),
                    ("InvocationClientErrors", "Sum", "terraform"), ("InvocationServerErrors", "Sum", "terraform"),
                    ("InvocationLatency", "p50", "no"), ("InvocationLatency", "p95", "no")):
        out.append({"label": "bedrock.%s.%s" % (n, s), "stat": s, "verified": v,
                    "search": '{AWS/Bedrock,ModelId} MetricName="%s"' % n})
    return out


def emr(cluster_id):
    """Names NOT verified offline. EMR publishes some of these every 5 minutes, so a 60 s
    pull can be sparse; the instance timeline (list-instances) is the exact record."""
    d = {"JobFlowId": cluster_id}
    names = ("TotalNodesRequested", "TotalNodesRunning", "CoreNodesRequested", "CoreNodesRunning",
             "TaskNodesRequested", "TaskNodesRunning", "ContainerPending", "ContainerPendingRatio",
             "AppsPending", "AppsRunning", "AppsFailed", "YARNMemoryAvailablePercentage", "IsIdle")
    return [m("emr.%s" % n, "AWS/ElasticMapReduce", n, d, "Average",
              "terraform" if n in ("YARNMemoryAvailablePercentage", "AppsFailed") else "no") for n in names]


def pipeline_states(state_machine_arn):
    d = {"StateMachineArn": state_machine_arn}
    return [m("states.%s" % n, "AWS/States", n, d, "Sum", "terraform") for n in
            ("ExecutionsSucceeded", "ExecutionsFailed", "ExecutionsTimedOut", "ExecutionsAborted")]


def vectors_note():
    return ("S3 Vectors: no CloudWatch metric is used. Query latency is the 'semantic' stage of "
            "GET /v1/explain (embedding call plus vector queries); writes are emf.worker.VectorsWritten.")
