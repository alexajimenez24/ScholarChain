"""Group 1: entity resolution, recomputed from the frozen gold CSV and er-v1 decisions.

Does not call the Scala evaluator; counts are rebuilt here and then compared with the
frozen Phase 05 outputs. No label is changed. Usage: python3 -I er_eval.py
"""

import collections
import csv
import gzip
import json
import pathlib
import random
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from frozen import MAIN, Frozen, rate, wilson, write_json, write_text  # noqa: E402

GOLD = "datasets/gold/er-gold-v1.csv"
RUNS = {
    "gold-run (v1 sample)": (
        "run-02cecabcf3e68312",
        MAIN / "target/er-match-run/match-decisions/policy=er-v1/snapshot=2026-11-22/run_id=run-02cecabcf3e68312",
    ),
    "v1b (no gold labels)": (
        "run-b1098fbaba96c360",
        MAIN / "target/er-match-run-v1b/match-decisions/policy=er-v1/snapshot=2026-11-22/run_id=run-b1098fbaba96c360",
    ),
    "25k (no gold labels; graph run input)": (
        "run-cb5a0421c406737d",
        MAIN / "datasets/samples/local/2026-11-24-25k/er-out/match-decisions/policy=er-v1/snapshot=2026-11-24/run_id=run-cb5a0421c406737d",
    ),
    "100k (no gold labels)": (
        "run-85fd79957d197ffc",
        MAIN / "datasets/samples/local/2026-11-24/er-out/match-decisions/policy=er-v1/snapshot=2026-11-24/run_id=run-85fd79957d197ffc",
    ),
}
PATHS = ["EXACT_ID", "DETERMINISTIC_BIBLIOGRAPHIC", "PROBABILISTIC", "LLM_ADJUDICATED"]
OUTCOMES = ["ACCEPTED", "REJECTED", "UNRESOLVED", "CONFLICT"]
BOOTSTRAP_SEED = 20261129
BOOTSTRAP_N = 10000
SPECIAL_PAIR = "mc:researcher:10c07413d756444b3991"

frozen = Frozen()


def counts(rows):
    c = collections.Counter((r["label"], r["decision"]) for r in rows)
    return {
        f"{label}->{outcome}": c[(label, outcome)]
        for label in ("MATCH", "NON_MATCH")
        for outcome in OUTCOMES
    }


def f1_of(tp, fp, matches):
    if tp == 0:
        return None
    p, r = tp / (tp + fp), tp / matches
    return 2 * p * r / (p + r)


def bootstrap_f1(rows):
    """Percentile 95% interval of F1 over pair resamples (assumes independent pairs)."""
    n = len(rows)
    if n == 0:
        return None
    # 0 = TP, 1 = FP, 2 = MATCH not accepted, 3 = NON_MATCH not accepted
    kinds = []
    for r in rows:
        acc = r["decision"] == "ACCEPTED"
        kinds.append((0 if acc else 2) if r["label"] == "MATCH" else (1 if acc else 3))
    rng = random.Random(BOOTSTRAP_SEED)
    values = []
    for _ in range(BOOTSTRAP_N):
        c = collections.Counter(rng.choices(kinds, k=n))
        v = f1_of(c[0], c[1], c[0] + c[2])
        if v is not None:
            values.append(v)
    values.sort()
    return [values[int(0.025 * (len(values) - 1))], values[int(0.975 * (len(values) - 1))]]


def metrics(rows):
    c = counts(rows)
    labeled = len(rows)
    tp, fp = c["MATCH->ACCEPTED"], c["NON_MATCH->ACCEPTED"]
    fn, tn = c["MATCH->REJECTED"], c["NON_MATCH->REJECTED"]
    unresolved = c["MATCH->UNRESOLVED"] + c["NON_MATCH->UNRESOLVED"]
    conflict = c["MATCH->CONFLICT"] + c["NON_MATCH->CONFLICT"]
    matches = sum(1 for r in rows if r["label"] == "MATCH")
    decided = tp + fp + fn + tn
    out = {
        "labeled": labeled,
        "matches": matches,
        "nonMatches": labeled - matches,
        "confusion": c,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "unresolved": unresolved,
        "conflict": conflict,
    }
    for key, k, n in [
        ("precision", tp, tp + fp),
        ("recall", tp, matches),
        ("recallDecided", tp, tp + fn),
        ("coverage", decided, labeled),
        ("unresolvedRate", unresolved, labeled),
        ("conflictRate", conflict, labeled),
    ]:
        out[key] = dict(rate(k, n), wilson95=wilson(k, n))
    out["f1"] = {"value": f1_of(tp, fp, matches), "bootstrap95": bootstrap_f1(rows)}
    return out


def read_decisions(directory):
    """Streams outcome folders only (the audit folder repeats decisions)."""
    present = []
    for outcome in OUTCOMES:
        folder = pathlib.Path(directory) / outcome.lower()
        prefix = str(folder) + "/"
        if any(n.startswith(prefix) and n.endswith(".gz") for n in frozen.hashes):
            present.append(outcome)
    for outcome in present:
        for _, d in frozen.json_lines(pathlib.Path(directory) / outcome.lower(), ".gz"):
            if d["decision"] != outcome:
                raise SystemExit(f"decision {d['decisionId']} in the wrong folder {outcome}")
            yield d


def run_profile(run_id, directory):
    table = collections.Counter()
    ids = 0
    reasons = collections.Counter()
    policies = collections.Counter()
    for d in read_decisions(directory):
        ids += 1
        table[(d["kind"], d["path"], d["decision"])] += 1
        policies[(d["policyVersion"], d["provenance"]["runId"])] += 1
        if d["decision"] in ("UNRESOLVED", "CONFLICT"):
            reasons[(d["kind"], d["decision"], " ".join(d["reasonCodes"]))] += 1
    profile = {"runId": run_id, "decisions": ids, "byKind": {}}
    for kind in ("RESEARCHER", "WORK"):
        total = sum(v for (k, _, _), v in table.items() if k == kind)
        by_outcome = {
            o: sum(v for (k, _, x), v in table.items() if k == kind and x == o) for o in OUTCOMES
        }
        profile["byKind"][kind] = {
            "total": total,
            "byOutcome": by_outcome,
            "byPath": {
                p: {o: table[(kind, p, o)] for o in OUTCOMES} for p in PATHS
            },
            "unresolvedRate": rate(by_outcome["UNRESOLVED"], total),
            "conflictRate": rate(by_outcome["CONFLICT"], total),
            "definiteRate": rate(by_outcome["ACCEPTED"] + by_outcome["REJECTED"], total),
        }
    profile["unresolvedAll"] = rate(
        sum(v for (_, _, o), v in table.items() if o == "UNRESOLVED"), ids
    )
    profile["unresolvedAndConflictReasons"] = {"|".join(k): v for k, v in sorted(reasons.items())}
    profile["policyAndRunIds"] = {"|".join(k): v for k, v in sorted(policies.items())}
    return profile


def main():
    with open(frozen.path(GOLD), encoding="utf-8", newline="") as f:
        gold = list(csv.DictReader(f))
    queue_path = MAIN / "target/er-review/er-review-v1.csv"
    with open(frozen.path(queue_path), encoding="utf-8", newline="") as f:
        queue = list(csv.DictReader(f))
    queue_provenance = frozen.json(str(queue_path) + ".provenance.json")

    run_id, directory = RUNS["gold-run (v1 sample)"]
    by_pair = collections.defaultdict(list)
    for d in read_decisions(directory):
        by_pair[d["provenance"]["sourceRecordId"]].append(d)

    rows = []
    problems = collections.Counter()
    for g in gold:
        found = by_pair.get(g["pair_id"], [])
        if len(found) != 1:
            problems["pairWithoutExactlyOneDecision"] += 1
            continue
        d = found[0]
        ends = {d["sourceId"], d["targetId"]}
        if ends != {g["left_record_id"], g["right_record_id"]}:
            problems["endpointMismatch"] += 1
        if d["kind"].lower() != g["kind"]:
            problems["kindMismatch"] += 1
        rows.append(
            {
                "pair_id": g["pair_id"],
                "kind": g["kind"],
                "label": g["label"],
                "name": g["left_name_or_title"],
                "decision": d["decision"],
                "path": d["path"],
                "rule": d["rulesFired"][0],
                "leftTitles": g["left_titles"],
                "rightTitles": g["right_titles"],
                "leftId": g["left_orcid_or_doi"],
                "rightId": g["right_orcid_or_doi"],
            }
        )

    label_column = {"label", "note"}
    queue_check = {
        "samePairIdsSameOrder": [r["pair_id"] for r in gold] == [r["pair_id"] for r in queue],
        "differingNonLabelCells": sum(
            1 for a, b in zip(gold, queue) for k in a if k not in label_column and a[k] != b[k]
        ),
        "goldRows": len(gold),
        "duplicatePairIds": len(gold) - len({r["pair_id"] for r in gold}),
        "notesNonEmpty": sum(1 for r in gold if r["note"]),
        "queueProvenance": {
            k: queue_provenance[k]
            for k in ("queueVersion", "strataVersion", "seed", "runId", "candidateLines",
                      "distinctCandidates", "rows", "rowsByKind", "csvSha256")
        },
        "queueCsvHashMatchesProvenance": frozen.used[str(queue_path)] == queue_provenance["csvSha256"],
    }

    counted = [r for r in rows if r["label"] in ("MATCH", "NON_MATCH")]
    unsure = [r for r in rows if r["label"] == "UNSURE"]
    result = {
        "goldRun": run_id,
        "joinProblems": dict(problems),
        "queueCheck": queue_check,
        "labelCounts": {
            k: dict(collections.Counter(r["label"] for r in rows if r["kind"] == k))
            for k in ("researcher", "work")
        },
        "bootstrap": {"seed": BOOTSTRAP_SEED, "resamples": BOOTSTRAP_N, "appliesTo": "f1 only"},
        "measured": {},
    }
    for scope, pick in [
        ("researcher", lambda r: r["kind"] == "researcher"),
        ("work", lambda r: r["kind"] == "work"),
        ("combined", lambda r: True),
    ]:
        subset = [r for r in counted if pick(r)]
        result["measured"][scope] = {
            "all paths": metrics(subset),
            "byPath": {p: metrics([r for r in subset if r["path"] == p]) for p in PATHS},
        }

    negatives = [r for r in counted if r["label"] == "NON_MATCH"]
    special = next(r for r in rows if r["pair_id"] == SPECIAL_PAIR)
    result["knownLabelErrors"] = {
        "source": "docs/agent-runs/phase-05/human-decision-04.md",
        "statement": "the 13 researcher NON_MATCH labels were judged by 'different chapter', "
        "not 'different person'; labels kept, evaluation not re-run",
        "count": len(negatives),
        "kinds": dict(collections.Counter(r["kind"] for r in negatives)),
        "decisions": dict(collections.Counter(r["decision"] for r in negatives)),
        "decisionsByPath": {
            f"{p}|{o}": v
            for (p, o), v in sorted(
                collections.Counter((r["path"], r["decision"]) for r in negatives).items()
            )
        },
        "names": dict(collections.Counter(r["name"] for r in negatives)),
        "rowsWithEqualNonEmptyIdentifier": sum(
            1 for r in negatives if r["leftId"] and r["leftId"] == r["rightId"]
        ),
        "rowsWithIdenticalTitles": sum(1 for r in negatives if r["leftTitles"] == r["rightTitles"]),
        "equalOrcidPair": {
            "pair_id": SPECIAL_PAIR,
            "label": special["label"],
            "equalIdentifier": special["leftId"] == special["rightId"],
            "decision": special["decision"],
            "path": special["path"],
        },
        "pairs": sorted(
            [{k: r[k] for k in ("pair_id", "name", "decision", "path", "rule")} for r in negatives],
            key=lambda r: r["pair_id"],
        ),
    }
    result["unsure"] = {
        "count": len(unsure),
        "kinds": dict(collections.Counter(r["kind"] for r in unsure)),
        "decisions": dict(collections.Counter(r["decision"] for r in unsure)),
        "byPath": dict(collections.Counter(r["path"] for r in unsure)),
        "names": dict(collections.Counter(r["name"] for r in unsure)),
    }

    researcher = [r for r in counted if r["kind"] == "researcher"]
    without = [r for r in researcher if r["label"] == "MATCH"]
    tp = sum(1 for r in researcher if r["label"] == "MATCH" and r["decision"] == "ACCEPTED")
    fp = sum(1 for r in researcher if r["label"] == "NON_MATCH" and r["decision"] == "ACCEPTED")
    ua = sum(1 for r in unsure if r["decision"] == "ACCEPTED")
    result["sensitivity_NOT_A_MEASUREMENT"] = {
        "warning": "NOT A MEASUREMENT. Hypothetical views; no label was changed.",
        "dropThe13KnownErrors": {
            "researcherAcceptedMatch": tp,
            "researcherAcceptedNonMatch": 0,
            "negativesLeft": 0,
            "meaning": "precision would be %d/%d by construction because no negative is left; "
            "it carries no information on false merges" % (tp, tp),
            "researcherRecallUnchanged": "%d/%d" % (tp, len(without)),
        },
        "unsureAllCountedAsNonMatch": rate(tp, tp + fp + ua),
        "unsureAllCountedAsMatch": rate(tp + ua, tp + ua + fp),
    }

    result["runs"] = {name: run_profile(rid, d) for name, (rid, d) in RUNS.items()}
    counters = {}
    for name, (rid, directory) in RUNS.items():
        recorded = frozen.json(pathlib.Path(directory) / "_counters.json")
        profile = result["runs"][name]
        mismatches = []
        if recorded.get("DECISIONS") != profile["decisions"]:
            mismatches.append(["DECISIONS", recorded.get("DECISIONS"), profile["decisions"]])
        for kind in ("RESEARCHER", "WORK"):
            for o in OUTCOMES:
                a = recorded.get(f"{kind}_{o}", 0)
                b = profile["byKind"][kind]["byOutcome"][o]
                if a != b:
                    mismatches.append([f"{kind}_{o}", a, b])
        for p in PATHS:
            a = recorded.get(f"PATH_{p}", 0)
            b = sum(sum(profile["byKind"][k]["byPath"][p].values()) for k in profile["byKind"])
            if a != b:
                mismatches.append([f"PATH_{p}", a, b])
        counters[name] = {"recordedCounters": recorded, "mismatchesWithRecount": mismatches}
    result["runCounters"] = counters

    # Comparison with the frozen Phase 05 machine output.
    old = frozen.json(MAIN / "target/er-eval/er-evaluation.json")
    compared = []

    def compare(label, recorded, now, tol=1e-12):
        same = (
            abs(recorded - now) <= tol
            if isinstance(recorded, float) or isinstance(now, float)
            else recorded == now
        )
        compared.append({"item": label, "phase05": recorded, "recomputed": now, "match": same})

    for kind in ("researcher", "work"):
        new = result["measured"][kind]["all paths"]
        block = old[kind]["overall"]
        for key in ("labeled", "matches", "nonMatches", "tp", "fp", "fn", "tn", "unresolved", "conflict"):
            compare(f"{kind}.{key}", block[key], new[key])
        for key in ("precision", "recall", "recallDecided", "coverage", "unresolvedRate"):
            if block.get(key) is not None:
                compare(f"{kind}.{key}", block[key], new[key]["value"])
        compare(f"{kind}.f1", block["f1"], new["f1"]["value"])
        for key, ours in (("precisionWilson95", "precision"), ("recallWilson95", "recall")):
            if block.get(key):
                for i, end in enumerate(("low", "high")):
                    compare(f"{kind}.{key}.{end}", block[key][end], new[ours]["wilson95"][i], 1e-6)

    # Figures as printed in docs/agent-runs/phase-05/output-er-evaluation.md (transcribed).
    frozen.path("docs/agent-runs/phase-05/output-er-evaluation.md")
    printed = {
        ("researcher", "all paths"): (166, 151, 10, 0, 0, 5, 0, "0.938", "0.987", "1.000", "0.962", "0.970"),
        ("researcher", "EXACT_ID"): (33, 32, 1, 0, 0, 0, 0, "0.970", "1.000", "1.000", "0.985", "1.000"),
        ("researcher", "DETERMINISTIC_BIBLIOGRAPHIC"): (11, 7, 4, 0, 0, 0, 0, "0.636", "1.000", "1.000", "0.778", "1.000"),
        ("researcher", "PROBABILISTIC"): (122, 112, 5, 0, 0, 5, 0, "0.957", "0.982", "1.000", "0.970", "0.959"),
        ("work", "all paths"): (75, 71, 0, 0, 0, 0, 4, "1.000", "0.947", "1.000", "0.973", "0.947"),
        ("work", "EXACT_ID"): (75, 71, 0, 0, 0, 0, 4, "1.000", "0.947", "1.000", "0.973", "0.947"),
        ("combined", "all paths"): (241, 222, 10, 0, 0, 5, 4, "0.957", "0.974", None, "0.965", "0.963"),
    }
    for (kind, scope), values in printed.items():
        block = result["measured"][kind]
        new = block["all paths"] if scope == "all paths" else block["byPath"][scope]
        for key, v in zip(("labeled", "tp", "fp", "tn", "fn", "unresolved", "conflict"), values):
            compare(f"md {kind} {scope} {key}", v, new[key])
        for key, v in zip(("precision", "recall", "recallDecided", "f1", "coverage"), values[7:]):
            if v is not None:
                compare(f"md {kind} {scope} {key}", v, f"{new[key]['value']:.3f}")
    intervals = {
        ("researcher", "all paths"): ("[0.889, 0.966]", "[0.954, 0.996]"),
        ("researcher", "EXACT_ID"): ("[0.847, 0.995]", "[0.893, 1.000]"),
        ("researcher", "DETERMINISTIC_BIBLIOGRAPHIC"): ("[0.354, 0.848]", "[0.646, 1.000]"),
        ("researcher", "PROBABILISTIC"): ("[0.904, 0.982]", "[0.938, 0.995]"),
        ("work", "all paths"): ("[0.949, 1.000]", "[0.871, 0.979]"),
        ("combined", "all paths"): ("[0.922, 0.976]", "[0.944, 0.988]"),
    }
    for (kind, scope), values in intervals.items():
        block = result["measured"][kind]
        new = block["all paths"] if scope == "all paths" else block["byPath"][scope]
        for key, v in zip(("precision", "recall"), values):
            low, high = new[key]["wilson95"]
            compare(f"md {kind} {scope} {key} CI", v, f"[{low:.3f}, {high:.3f}]")
    compare("md run total decisions", 347, result["runs"]["gold-run (v1 sample)"]["decisions"])

    result["phase05Comparison"] = {
        "compared": len(compared),
        "mismatches": [c for c in compared if not c["match"]],
    }
    result["inputs"] = frozen.manifest()
    write_json("er-metrics.json", result)

    lines = [
        "# Entity resolution tables (generated by experiments/phase-16/er_eval.py)",
        "",
        "Gold labels as written by the human, including the 13 known NON_MATCH labelling errors",
        "(Phase 05 human decision 04): researcher precision is understated and the reject side",
        "is effectively unmeasured.",
        "",
        "| kind | path | labeled | TP | FP | TN | FN | unres | confl | precision [95%] | recall [95%] | F1 [boot 95%] | coverage [95%] | unresolved rate [95%] |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]

    def cell(m, ci):
        if m["value"] is None:
            return "n/a"
        return f"{m['value']:.3f} ({m['numerator']}/{m['denominator']}) [{ci[0]:.3f}, {ci[1]:.3f}]"

    for kind in ("researcher", "work", "combined"):
        block = result["measured"][kind]
        for scope, m in [("all paths", block["all paths"])] + list(block["byPath"].items()):
            f1 = m["f1"]
            f1s = (
                "n/a"
                if f1["value"] is None
                else f"{f1['value']:.3f} [{f1['bootstrap95'][0]:.3f}, {f1['bootstrap95'][1]:.3f}]"
            )
            lines.append(
                f"| {kind} | {scope} | {m['labeled']} | {m['tp']} | {m['fp']} | {m['tn']} | {m['fn']} | "
                f"{m['unresolved']} | {m['conflict']} | "
                + " | ".join(
                    [
                        cell(m["precision"], m["precision"]["wilson95"]),
                        cell(m["recall"], m["recall"]["wilson95"]),
                        f1s,
                        cell(m["coverage"], m["coverage"]["wilson95"]),
                        cell(m["unresolvedRate"], m["unresolvedRate"]["wilson95"]),
                    ]
                )
                + " |"
            )
    lines += ["", "## Decision runs by path (no precision or recall without gold labels)", "",
              "| run | kind | path | ACCEPTED | REJECTED | UNRESOLVED | CONFLICT |", "|---|---|---|---|---|---|---|"]
    for name, p in result["runs"].items():
        for kind, block in p["byKind"].items():
            for path, o in block["byPath"].items():
                lines.append(
                    f"| {p['runId']} {name} | {kind} | {path} | "
                    + " | ".join(str(o[x]) for x in OUTCOMES)
                    + " |"
                )
    write_text("er-tables.md", "\n".join(lines) + "\n")

    summary = {
        "joinProblems": result["joinProblems"],
        "queueCheck": {k: v for k, v in queue_check.items() if k != "queueProvenance"},
        "labelCounts": result["labelCounts"],
        "compared": len(compared),
        "mismatches": result["phase05Comparison"]["mismatches"],
        "counterMismatches": {k: v["mismatchesWithRecount"] for k, v in counters.items()},
        "inputsVerified": len(result["inputs"]),
    }
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
