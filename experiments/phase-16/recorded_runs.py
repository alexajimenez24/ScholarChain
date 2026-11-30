"""Group 2: recorded (not recomputed) status of the earlier Spark graph runs.

Reads only the frozen run summaries. These runs are not re-verified from their stores:
run-4903 and run-769e hold Parquet tables only, and no Parquet reader is installed.
Usage: python3 -I recorded_runs.py
"""

import json
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from frozen import MAIN, Frozen, write_json  # noqa: E402

frozen = Frozen()
LARGE = MAIN / "datasets/samples/local/2026-11-24-25k/spark-out/run-manifests"
SMALL = MAIN / "target/spark-local-run/run-manifests"
RUNS = [
    (SMALL, "run-4903a4f9eabba786"),
    (SMALL, "run-769e0d672ecd3c19"),
    (LARGE, "run-c73766e8001fce5a"),
    (LARGE, "run-ccf619c509611f06"),
]
WINDOW_KEYS = [
    "window", "researchers", "edges", "components", "largestComponentSize", "singletonResearchers",
    "componentIterations", "communities", "communitiesOfTwoOrMore", "crossCommunityEdges",
    "communitiesConverged", "betweennessSources", "betweennessSourcePopulation", "maxCoreness",
    "corenessAtCap", "pathPairsRequested", "pathPairsFound",
]


def rejects(report):
    return {
        k: v["rejected"]
        for k, v in report["inputs"].items()
        if isinstance(v, dict) and "rejected" in v
    }


def main():
    out = {"note": "recorded values copied from frozen run summaries; not recomputed here",
           "runs": {}}
    for directory, run_id in RUNS:
        s = frozen.json(directory / f"{run_id}-summary.json")
        job1 = s["report"].get("job1", {})
        out["runs"][run_id] = {
            "status": s["status"],
            "invariantsChecked": s["invariantsChecked"],
            "invariantFailures": s["invariantFailures"],
            "invariantsNonZero": s["invariantsNonZero"],
            "inputRejects": rejects(s["report"]),
            "identity": {
                k: job1[k]
                for k in (
                    "mentions", "researchers", "researchersMerged", "researcherClustersCut",
                    "researcherDecisionLinksRefusedByCut", "researchersUnresolved",
                    "researchersIdentityConflict", "sourceWorks", "canonicalWorks", "authored",
                    "affiliationRefsMissing", "worksWithTeamAboveEverySourceList",
                )
                if k in job1
            },
            "windows": [
                {k: w[k] for k in WINDOW_KEYS if k in w} for w in s["report"]["windows"]
            ],
        }
    out["inputs"] = frozen.manifest()
    write_json("graph-recorded-runs.json", out)
    for run_id, r in out["runs"].items():
        print(run_id, r["status"], r["invariantsChecked"], r["invariantFailures"],
              r["invariantsNonZero"], sum(r["inputRejects"].values()), r["identity"])
        for w in r["windows"]:
            print("  ", w)


if __name__ == "__main__":
    main()
