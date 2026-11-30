"""Group 2: per-test results of the Spark module tests rerun in this worktree.

Reads the JUnit XML that `sbt sparkAnalytics/test` writes under
modules/spark/target/test-reports (git-ignored, produced by the run logged in
results/sbt-sparkAnalytics-test.log; not a frozen input) and keeps names and outcomes.
Usage: python3 -I spark_test_summary.py
"""

import pathlib
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from frozen import ROOT, write_json  # noqa: E402

# Which tests cover each known small-graph property of the specification (chosen by name).
TOPICS = {
    "degree": [("CollaborationSuite", "P_r, C_r"), ("CollaborationSuite", "pair weights")],
    "component": [("GraphAlgorithmsSuite", "connected components"),
                  ("WindowAnalyticsSuite", "components:")],
    "path": [("GraphAlgorithmsSuite", "path queries"), ("WindowAnalyticsSuite", "path queries"),
             ("PathSelectionSuite", "")],
    "community": [("GraphAlgorithmsSuite", "community assignment"),
                  ("WindowAnalyticsSuite", "communities:")],
    "bridge": [("GraphAlgorithmsSuite", "bridge measure"),
               ("WindowAnalyticsSuite", "bridge, k-core")],
    "k-core": [("GraphAlgorithmsSuite", "k-core"), ("WindowAnalyticsSuite", "bridge, k-core")],
}


def main():
    tests = []
    for report in sorted((ROOT / "modules/spark/target/test-reports").glob("TEST-*.xml")):
        suite = report.stem.removeprefix("TEST-").rsplit(".", 1)[-1]
        for case in ET.parse(report).getroot().iter("testcase"):
            status = "passed"
            for tag in ("failure", "error", "skipped"):
                if case.find(tag) is not None:
                    status = tag
            name = case.get("name").removeprefix(case.get("classname", "") + ".")
            tests.append({"suite": suite, "test": name, "status": status})
    by_topic = {}
    for topic, selectors in TOPICS.items():
        chosen = [
            t for t in tests
            if any(t["suite"] == s and prefix in t["test"] for s, prefix in selectors)
        ]
        by_topic[topic] = {
            "tests": chosen,
            "passed": sum(t["status"] == "passed" for t in chosen),
            "total": len(chosen),
        }
    out = {
        "total": len(tests),
        "passed": sum(t["status"] == "passed" for t in tests),
        "byTopic": by_topic,
        "all": tests,
    }
    write_json("spark-known-graph-tests.json", out)
    print(out["passed"], "of", out["total"], "passed")
    for topic, block in by_topic.items():
        print(topic, f"{block['passed']}/{block['total']}")
        for t in block["tests"]:
            print("   ", t["suite"], "|", t["test"], "|", t["status"])


if __name__ == "__main__":
    main()
