"""Retrieval relevance labels v1, derived from benchmark question set v1.

Owner: test-engineer (Phase 16 Part 1, task T2). Read-only on every input.
Status of the output: not human-reviewed; unused, because no retrieval output exists.
The labels are kept as an artifact (Phase 16 Part 2); no metric uses them.

What this script reads, and nothing else:
  1. the human-reviewed benchmark question set v1 (questions-v1.json);
  2. the Phase 16 freeze list (frozen-raw.sha256): every file read below must be listed
     there with the same SHA-256, or the script stops;
  3. the run manifest of Spark run run-ccf619c509611f06 (to check the graph and ER runs);
  4. from that run's own load manifests (neptune.json, s3vectors.json), the JSON-lines
     export of the graph nodes (display names and titles for the review sheet) and of the
     semantic summaries and paper abstracts (to map each label to the stored documents that
     represent it).
It never reads a retrieval result, a vector or semantic search output, a benchmark result
file, anything under target/, or any Phase 15 output. It imports no ScholarChain module and
never calls the workflow. The labels come from the expected answers alone; the stores only
resolve IDs those answers already name.

Usage (from the repository root):
  python3 -I tests/benchmark/relevance_labels_v1.py \
    tests/adversarial/resources/benchmark/questions-v1.json \
    docs/agent-runs/phase-16/frozen-raw.sha256 \
    <spark run dir> <spark run manifest> \
    tests/benchmark/relevance-labels-v1.json tests/benchmark/relevance-labels-v1-review.md

<spark run dir> is .../spark-out/spark/snapshot=2026-11-24/run_id=run-ccf619c509611f06 and
<spark run manifest> is .../spark-out/run-manifests/run-ccf619c509611f06.json.
"""

import hashlib
import json
import os
import sys

RULE_VERSION = "relevance-labels-v1"
BENCHMARK_VERSION = "benchmark-questions-v1"
STATUS = "not human-reviewed; unused, because no retrieval output exists"
GENERATOR = "tests/benchmark/relevance_labels_v1.py"

# Label types, in the order the review sheet lists them.
TYPES = ["researcher", "work", "coauthor-edge", "path", "component", "community", "topic", "institution"]

# The entity fields of semantic-relevance-rule-v1 (the rule the human reviewed in Phase 09,
# BenchmarkWorkflowSuite.entities). Labels of these types carry inSemanticRuleV1 = true.
RULE_V1_TYPES = {"researcher", "work", "component", "community", "topic", "institution"}

# Which stored document type represents a label type; None means no vector document exists
# for that type, so only graph (deterministic) evidence can be relevant for it.
DOC_TYPE = {
    "researcher": "researcher-profile",
    "work": "paper-abstract",
    "coauthor-edge": None,
    "path": "collaboration-path",
    "component": None,
    "community": "collaboration-community",
    "topic": "topic-institution-summary",
    # The export's topic-institution-summary rows are keyed by topic only (entityId
    # openalex:T...); an institution appears there only as one metadata value, so no
    # document represents an institution label.
    "institution": None,
}
NO_DOC_TYPE_NOTE = {
    "coauthor-edge": "no vector document type represents a coauthor edge; only graph evidence can match it",
    "component": "no vector document type represents a component; only graph evidence can match it",
    "institution": ("no document is keyed by an institution (topic-institution-summary rows are keyed by "
                    "topic); only graph evidence can match it"),
}
SUMMARY_DOC_TYPES = ["collaboration-community", "collaboration-path", "researcher-profile",
                     "topic-institution-summary"]


class LabelError(Exception):
    pass


def die(msg):
    sys.stderr.write("relevance_labels_v1: " + msg + "\n")
    sys.exit(2)


# ---------------------------------------------------------------------------------------
# Freeze list: every file read must be listed with the same SHA-256.

def read_freeze(path):
    entries = {}
    with open(path, encoding="utf-8") as h:
        for n, line in enumerate(h, 1):
            line = line.rstrip("\n")
            if not line.strip():
                continue
            parts = line.split("  ", 1)
            if len(parts) != 2 or len(parts[0]) != 64:
                raise LabelError(f"freeze list line {n} is not '<sha256>  <path>'")
            entries[parts[1]] = parts[0]
    return entries


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Inputs:
    """Checks each file against the freeze list before it is used and records it."""

    def __init__(self, freeze_entries, repo_root):
        self.freeze = freeze_entries
        self.root = repo_root
        self.used = {}

    def key(self, path):
        a = os.path.abspath(path)
        if a in self.freeze:
            return a
        rel = os.path.relpath(a, self.root)
        if rel in self.freeze:
            return rel
        raise LabelError(f"{path} is not in the freeze list")

    def check(self, path, role):
        k = self.key(path)
        got = sha256_file(path)
        if got != self.freeze[k]:
            raise LabelError(f"{path}: sha256 {got} differs from the freeze list {self.freeze[k]}")
        self.used[k] = {"path": k, "sha256": got, "role": role}
        return path


# ---------------------------------------------------------------------------------------
# Derivation from one question's expected answer (pure; unit-tested).

def question_windows(q):
    ws = [q["window"]] + [w for w in q.get("extraWindows", []) if w != q["window"]]
    return ws


def derive_labels(q):
    """Typed labels from the expected answer of one question.

    Returns (labels, reason). labels is a list of {type, id, field}; reason is set when the
    expected answer names no entity, and the question is then excluded.
    """
    e = q["expected"]
    out = []

    def add(t, i, field):
        if not isinstance(i, str) or not i:
            raise LabelError(f"{q['id']}: field {field} is not a non-empty string")
        if not any(x["type"] == t and x["id"] == i for x in out):
            out.append({"type": t, "id": i, "field": field})

    for f in ("researcherId", "researcherA", "researcherB", "top"):
        if f in e:
            add("researcher", e[f], f)
    for i in e.get("path", []):
        add("researcher", i, "path")
    for f in ("maximumTeamWorkIds", "supportingWorkIds"):
        for i in e.get(f, []):
            add("work", i, f)
    for h in e.get("hopEvidence", []):
        for i in h["supportingWorkIds"]:
            add("work", i, "hopEvidence.supportingWorkIds")
    if "edgeId" in e:
        add("coauthor-edge", e["edgeId"], "edgeId")
    for h in e.get("hopEvidence", []):
        add("coauthor-edge", h["edgeId"], "hopEvidence.edgeId")
    if e.get("found") is True and e.get("path"):
        add("path", "|".join(e["path"]), "path")
    for f, t in (("componentId", "component"), ("communityId", "community"),
                 ("topicId", "topic"), ("institutionId", "institution")):
        if f in e:
            add(t, e[f], f)

    if not out:
        keys = ", ".join(sorted(e.keys()))
        return [], (f"the expected answer names no entity ID (its fields: {keys}); the subjects "
                    "appear only as names in the constraints, so no label is determined by this "
                    "question's expected answer")
    order = {t: n for n, t in enumerate(TYPES)}
    out.sort(key=lambda x: (order[x["type"]], x["id"]))
    for x in out:
        x["inSemanticRuleV1"] = x["type"] in RULE_V1_TYPES
    return out, None


def needs_from(labels):
    """Entity IDs to look up in the stores, by kind."""
    need = {"researcher": set(), "work": set(), "topic": set(), "institution": set(),
            "community": set(), "path": set()}
    for x in labels:
        if x["type"] in need:
            need[x["type"]].add(x["id"])
    return need


def match_summary(row, wanted):
    """Labels a semantic-summary row represents. wanted maps (docType, window) to
    {entityId: [label key]} and, for paths, (docType, window, 'path') to {path key: [...]}."""
    dt, w = row["docType"], row["windowLabel"]
    hits = []
    ent = row["values"]["entityId"]
    hits.extend(wanted.get((dt, w), {}).get(ent, []))
    if dt == "collaboration-path" and row.get("graphPath"):
        gp = row["graphPath"]
        by_path = wanted.get((dt, w, "path"), {})
        for k in ("|".join(gp), "|".join(reversed(gp))):
            hits.extend(by_path.get(k, []))
    return hits


# ---------------------------------------------------------------------------------------
# Store access through the run's own load manifests.

def under(path, root):
    a, r = os.path.realpath(path), os.path.realpath(root)
    return os.path.commonpath([a, r]) == r


def jsonl_rows(inputs, path, role):
    inputs.check(path, role)
    with open(path, encoding="utf-8") as h:
        for line in h:
            if line.strip():
                yield json.loads(line)


def main(bench_path, freeze_path, run_dir, run_manifest_path, out_json, out_md):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(freeze_path)), "..", "..", ".."))
    inputs = Inputs(read_freeze(freeze_path), repo_root)

    with open(inputs.check(bench_path, "benchmark question set v1 (labels come from its expected answers)"),
              encoding="utf-8") as h:
        bench = json.load(h)
    if bench.get("version") != BENCHMARK_VERSION:
        raise LabelError(f"benchmark version {bench.get('version')!r}, expected {BENCHMARK_VERSION}")
    graph_run, er_run = bench["graphRunId"], bench["erRunId"]

    with open(inputs.check(run_manifest_path, "Spark run manifest (graph and ER run check)"), encoding="utf-8") as h:
        rm = json.load(h)
    if os.path.basename(run_manifest_path) != graph_run + ".json":
        raise LabelError(f"run manifest {run_manifest_path} is not {graph_run}.json")
    if rm["inputs"]["entityResolution"]["runId"] != er_run:
        raise LabelError(f"run manifest names ER run {rm['inputs']['entityResolution']['runId']}, benchmark {er_run}")

    manifests = {}
    for name in ("neptune.json", "s3vectors.json"):
        p = os.path.join(run_dir, "load-manifests", name)
        with open(inputs.check(p, f"load manifest {name} (paths and row counts)"), encoding="utf-8") as h:
            m = json.load(h)
        if m["runId"] != graph_run:
            raise LabelError(f"{name} names run {m['runId']}, expected {graph_run}")
        manifests[name] = m
    snapshot = manifests["s3vectors.json"]["snapshot"]

    # 1. Labels from the expected answers.
    labelled, excluded = [], []
    for q in bench["questions"]:
        labels, reason = derive_labels(q)
        if reason:
            excluded.append({"id": q["id"], "category": q["category"], "question": q["question"],
                             "reason": reason})
        else:
            labelled.append((q, labels))
    all_labels = [x for _, ls in labelled for x in ls]
    need = needs_from(all_labels)
    windows = sorted({w for q, _ in labelled for w in question_windows(q)})

    # 2. Names and titles from the graph nodes (review sheet; also checks every ID exists).
    nodes = manifests["neptune.json"]["nodes"]["jsonLines"]
    names = {"researcher": {}, "work": {}, "topic": {}, "institution": {}}
    for label, kind in (("Researcher", "researcher"), ("Work", "work"), ("Topic", "topic"),
                        ("Institution", "institution")):
        files = [f["file"] for f in nodes["files"] if f["file"].startswith(f"label={label}/")]
        if not files:
            raise LabelError(f"neptune.json lists no JSON-lines file for label={label}")
        rows = 0
        for f in files:
            p = os.path.join(nodes["path"], f)
            if not under(p, run_dir):
                raise LabelError(f"{p} is outside the run directory")
            for r in jsonl_rows(inputs, p, f"graph nodes label={label} (names)"):
                rows += 1
                if r["nodeId"] in need[kind]:
                    pr = r["properties"]
                    if kind == "researcher":
                        names[kind][r["nodeId"]] = pr["displayName"]
                    elif kind == "work":
                        names[kind][r["nodeId"]] = f"{pr.get('title', '')} ({pr.get('year', '?')})"
                    else:
                        names[kind][r["nodeId"]] = pr["name"]
        want = nodes["rowsByPartition"][f"label={label}"]
        if rows != want:
            raise LabelError(f"label={label}: {rows} rows, manifest says {want}")
        missing = sorted(need[kind] - set(names[kind]))
        if missing:
            raise LabelError(f"{kind} IDs named by the benchmark but absent from the graph: {missing}")

    # 3. Documents that represent each label (semantic summaries in the question windows,
    #    paper abstracts for works).
    wanted = {}
    for x in all_labels:
        dt = DOC_TYPE[x["type"]]
        if dt is None or dt == "paper-abstract":
            continue
        for w in windows:
            if x["type"] == "path":
                wanted.setdefault((dt, w, "path"), {}).setdefault(x["id"], []).append((x["type"], x["id"]))
            else:
                wanted.setdefault((dt, w), {}).setdefault(x["id"], []).append((x["type"], x["id"]))
    for d in wanted.values():
        for k in d:
            d[k] = sorted(set(d[k]))

    sv = manifests["s3vectors.json"]["source"]["jsonLines"]
    docs = {}  # (type, id) -> list of document records
    for dt in SUMMARY_DOC_TYPES:
        for w in windows:
            part = f"docType={dt}/windowLabel={w}"
            files = [f["file"] for f in sv["files"] if f["file"].startswith(part + "/")]
            if not files:
                raise LabelError(f"s3vectors.json lists no file for {part}")
            rows = 0
            for f in files:
                p = os.path.join(sv["path"], f)
                if not under(p, run_dir):
                    raise LabelError(f"{p} is outside the run directory")
                for r in jsonl_rows(inputs, p, f"semantic summaries {part} (label to document map)"):
                    rows += 1
                    if r["docType"] != dt or r["windowLabel"] != w:
                        raise LabelError(f"{p}: row of {r['docType']}/{r['windowLabel']} in {part}")
                    for lk in match_summary(r, wanted):
                        docs.setdefault(lk, []).append({
                            "documentType": dt, "window": w, "entityId": r["values"]["entityId"],
                            "documentKey": r["chunkId"], "evidenceId": r["evidenceId"]})
            if rows != sv["rowsByPartition"][part]:
                raise LabelError(f"{part}: {rows} rows, manifest says {sv['rowsByPartition'][part]}")

    ab = manifests["s3vectors.json"]["abstracts"]["source"]["jsonLines"]
    rows = 0
    for f in ab["files"]:
        p = os.path.join(ab["path"], f["file"])
        if not under(p, run_dir):
            raise LabelError(f"{p} is outside the run directory")
        for r in jsonl_rows(inputs, p, "paper abstracts (label to document map)"):
            rows += 1
            if r["workId"] in need["work"]:
                docs.setdefault(("work", r["workId"]), []).append({
                    "documentType": "paper-abstract", "window": None, "entityId": r["workId"],
                    "documentKey": None, "evidenceId": None})
    if rows != ab["rows"]:
        raise LabelError(f"paper abstracts: {rows} rows, manifest says {ab['rows']}")

    # 4. Assemble per question.
    def name_of(x):
        if x["type"] in names:
            return names[x["type"]][x["id"]]
        if x["type"] == "path":
            return " -> ".join(names["researcher"][i] for i in x["id"].split("|"))
        return None

    out_q = []
    for q, labels in labelled:
        qw = question_windows(q)
        e = q["expected"]
        # Consistency checks against the human-reviewed benchmark text.
        if "topName" in e and names["researcher"][e["top"]] != e["topName"]:
            raise LabelError(f"{q['id']}: top {e['top']} is {names['researcher'][e['top']]!r}, not {e['topName']!r}")
        if "pathNames" in e and [names["researcher"][i] for i in e["path"]] != e["pathNames"]:
            raise LabelError(f"{q['id']}: path names differ from the graph")
        for f in ("researcherId", "researcherA", "researcherB"):
            if f in e and names["researcher"][e[f]] not in q["constraints"].get("researcherNames", []):
                raise LabelError(f"{q['id']}: {f} {e[f]} is not one of the question's named researchers")
        rel_docs, ql = [], []
        for x in labels:
            dt = DOC_TYPE[x["type"]]
            ds = [d for d in docs.get((x["type"], x["id"]), []) if d["window"] is None or d["window"] in qw]
            ds.sort(key=lambda d: (d["documentType"], d["window"] or "", d["entityId"]))
            if dt is None:
                note = NO_DOC_TYPE_NOTE[x["type"]]
            elif not ds and dt == "paper-abstract":
                note = "no paper-abstract document for this work (the export has abstracts for 6,292 works)"
            elif not ds:
                note = f"no {dt} document for this label in the window(s) {', '.join(qw)}"
            else:
                note = None
            ql.append(dict(x, name=name_of(x), documentType=dt, documents=ds, documentNote=note))
            rel_docs.extend(ds)
        uniq = {(d["documentType"], d["window"] or "", d["entityId"]): d for d in rel_docs}
        rel_docs = [uniq[k] for k in sorted(uniq)]
        out_q.append({
            "id": q["id"], "category": q["category"], "operation": q["operation"],
            "question": q["question"], "windows": qw, "rule": rule_text(q),
            "negativeAnswer": e.get("found") is False,
            "labels": ql,
            "counts": {"entities": len(ql),
                       "byType": {t: sum(1 for x in ql if x["type"] == t) for t in TYPES
                                  if any(x["type"] == t for x in ql)},
                       "semanticRuleV1Entities": sum(1 for x in ql if x["inSemanticRuleV1"]),
                       "relevantDocuments": len(rel_docs),
                       "labelsWithoutDocument": sum(1 for x in ql if not x["documents"])},
            "relevantDocuments": rel_docs,
        })

    used = [inputs.used[k] for k in sorted(inputs.used)]
    result = {
        "version": RULE_VERSION,
        "status": STATUS,
        "useBeforeHumanReview": False,
        "generator": GENERATOR,
        "provenance": {
            "benchmarkVersion": BENCHMARK_VERSION,
            "graphRunId": graph_run,
            "erRunId": er_run,
            "snapshot": snapshot,
            "ruleVersion": RULE_VERSION,
            # The freeze list grows (Phase 15 inputs are added later), so its own hash is not
            # recorded; every input's hash below was checked against it.
            "freezeList": {"path": os.path.relpath(os.path.abspath(freeze_path), repo_root),
                           "rule": "every input below is listed there with the same sha256"},
            "inputs": used,
            "notRead": ["any retrieval result or vector/semantic search output",
                        "benchmark or test result files (phase-08b and phase-09 output-benchmark.md, test reports)",
                        "target/", "Phase 15 experiment outputs",
                        "retrieval.json (a dataset fetch record, not a retrieval output; not needed)"],
        },
        "semantics": SEMANTICS,
        "summary": {
            "questions": len(bench["questions"]),
            "labelled": len(out_q),
            "excluded": len(excluded),
            "labelsByType": {t: sum(1 for q in out_q for x in q["labels"] if x["type"] == t) for t in TYPES},
            "relevantDocumentsByType": count_docs(out_q),
            "questionsWithNoRelevantDocument": [q["id"] for q in out_q if not q["relevantDocuments"]],
        },
        "questions": out_q,
        "excluded": excluded,
    }
    with open(out_json, "w", encoding="utf-8") as h:
        json.dump(result, h, indent=2, sort_keys=True, ensure_ascii=False)
        h.write("\n")
    with open(out_md, "w", encoding="utf-8") as h:
        h.write(review_sheet(result))
    print(f"{RULE_VERSION}: {len(out_q)} questions labelled, {len(excluded)} excluded "
          f"({', '.join(x['id'] for x in excluded) or 'none'}); {len(used)} inputs checked against the freeze list")
    return result


def count_docs(out_q):
    c = {}
    for q in out_q:
        for d in q["relevantDocuments"]:
            c[d["documentType"]] = c.get(d["documentType"], 0) + 1
    return dict(sorted(c.items()))


def rule_text(q):
    op = q["operation"]
    e = q["expected"]
    if "top" in e:
        return ("R-top: the ranked answer `top` is relevant; the runner-up and the other candidates are "
                "not (the question asks for one researcher)" +
                ("; plus the filter entity (topicId or institutionId)" if ("topicId" in e or "institutionId" in e) else ""))
    if op == "SHORTEST_PATH":
        return ("R-path: every researcher on the unique shortest path, every hop's supporting work and "
                "coauthor edge, and the path itself")
    if op == "DIRECT_COAUTHORS":
        if e.get("found"):
            return "R-pair: both researchers, the coauthor edge and its supporting works"
        return "R-pair-negative: both researchers (the expected answer is that no edge exists)"
    if op == "MAX_TEAM_SIZE":
        return "R-row: the named researcher and the maximum-team work IDs"
    if op == "COMPONENT_LOOKUP":
        return "R-row: the named researcher and the component ID"
    if op == "COMMUNITY_COMPARISON":
        return "R-row: the named researcher and the community ID"
    if op == "TEMPORAL_COMPARISON":
        return "R-row, both windows: the named researcher in each window"
    return "R-row: the named researcher"


SEMANTICS = {
    "labelUnit": ("Labels are typed entity IDs taken only from a question's expected answer. A retrieved "
                  "item is mapped to a label through its own fields; for vector documents that is the "
                  "metadata (documentType, entityId, window), which every chunk of a document carries."),
    "relevant": {
        "researcher": ("the researcher is the answer (ranking top) or a named subject or a node on the "
                       "expected path; vector document: researcher-profile with that entityId in a question window"),
        "work": ("the work is a supporting, hop-supporting or maximum-team publication in the expected answer; "
                 "vector document: paper-abstract with that workId (abstracts have no window)"),
        "coauthor-edge": "the expected edge or a hop edge; no vector document type exists, graph evidence only",
        "path": ("the unique expected shortest path; vector document: collaboration-path whose graphPath equals "
                 "the path in either direction, in the question window"),
        "component": "the expected component ID; no vector document type exists, graph evidence only",
        "community": "the expected community ID; vector document: collaboration-community with that entityId in the window",
        "topic": "the topic filter of the question; vector document: topic-institution-summary with that entityId in the window",
        "institution": ("the institution filter of the question; no document is keyed by an institution "
                        "(topic-institution-summary rows are keyed by topic, with institutionId only as metadata), "
                        "graph evidence only"),
    },
    "grading": ("Binary. The benchmark has no graded judgements and none are invented. nDCG needs graded "
                "relevance (spec Phase 16: 'nDCG when graded relevance labels exist'), so nDCG is not "
                "supported by these labels; a binary-gain nDCG would only restate rank position and should not "
                "be reported as nDCG under the spec."),
    "exhaustive": ("Exhaustive only with respect to this rule: every entity the expected answer names is labelled "
                   "and every stored document of those entities in the question windows is listed. Not exhaustive "
                   "with respect to usefulness: unnamed items (a coauthor's profile, other members of a component "
                   "or community, the topic's works, the runner-up) are unlabelled, not judged irrelevant."),
    "metrics": {
        "recallAtK": ("supported: share of a question's relevant documents (vector modes) or label entities "
                      "(graph or fused mode) found in the top K; the denominator is complete under the rule"),
        "mrr": "supported: rank of the first item that matches a label",
        "precisionAtK": ("supported only as a lower bound, because unlabelled items are unjudged; the ceiling is "
                         "min(K, relevant documents)/K, often below 1 when a question has one or two relevant documents"),
        "ndcg": "not supported (binary labels)",
    },
    "windowMatching": ("Strict: a summary document counts only in a question window. A profile of the same "
                       "researcher in another window (1950-2026, 2000-2009) is not listed. semantic-relevance-rule-v1 "
                       "matched on entityId alone, in any window, and also on researcherIds membership; that lenient "
                       "variant has no exhaustive document list here."),
    "documentKeys": ("documentKey is the Spark export's chunkId. Per docs/embeddings.md it is the vector key only "
                     "when the rendered document has one chunk; multi-chunk keys and every abstract key are made by "
                     "the loader and are not determined from the stores, so match chunks by "
                     "(documentType, entityId, window), not by key."),
    "graphModeMatching": ("Graph-only and fused results also return deterministic evidence items (core EvidenceItem: "
                          "workId, researcherIds, graphPath, values). They are matched to the same entity labels "
                          "through the ID the item states; which field holds a component, community or edge ID is "
                          "the evaluator's to read from the core contract and must be fixed before any result is "
                          "scored. These labels do not list graph evidence IDs."),
    "ingestionSubset": ("The documents listed are those of the full export. A local run that ingests a subset "
                        "(LocalRuntimeSettings.vectorRowsPerType, default 8000 per type) may hold only some of them; "
                        "which ones depends on the loader's row key and is not computed here. Recall should be "
                        "reported against this full list, with the subset stated."),
}


def review_sheet(r):
    p = r["provenance"]
    L = []
    L.append("# Retrieval relevance labels v1: human review sheet")
    L.append("")
    L.append(f"Status: **{r['status']}**. The labels are kept as an artifact; no metric uses them.")
    L.append(f"Generated by `{r['generator']}` into `tests/benchmark/relevance-labels-v1.json`; "
             "this sheet is regenerated with it, so edit neither by hand.")
    L.append("")
    L.append(f"- Rule version: `{p['ruleVersion']}`; benchmark `{p['benchmarkVersion']}`.")
    L.append(f"- Graph run `{p['graphRunId']}`, ER run `{p['erRunId']}`, snapshot {p['snapshot']}.")
    L.append(f"- Inputs: {len(p['inputs'])} files, each checked against `{p['freezeList']['path']}`; "
             "their sha256 values are in the JSON provenance.")
    s = r["summary"]
    L.append(f"- Questions: {s['questions']}; labelled {s['labelled']}; excluded {s['excluded']}.")
    L.append("- Labels by type: " + ", ".join(f"{t} {n}" for t, n in s["labelsByType"].items() if n) + ".")
    L.append("- Relevant documents by type: " + ", ".join(f"{t} {n}" for t, n in s["relevantDocumentsByType"].items()) + ".")
    if s["questionsWithNoRelevantDocument"]:
        L.append("- Labelled questions with no vector document: " + ", ".join(s["questionsWithNoRelevantDocument"]) + ".")
    L.append("")
    L.append("## Decision points, if the labels are ever reviewed")
    L.append("")
    L.append("1. Whether each rule below gives the right relevant set (tick or strike per question).")
    L.append("2. Whether the runner-up of a ranking should stay unlabelled (it is, under R-top).")
    L.append("3. Whether bq-v1-12 stays excluded (its expected answer names no ID).")
    L.append("4. Whether strict window matching is right (the Phase 09 rule matched any window).")
    L.append("5. Whether coauthor-edge and path labels, which semantic-relevance-rule-v1 did not have, are kept.")
    L.append("")
    L.append("## Meaning of the labels")
    L.append("")
    sem = r["semantics"]
    for k in ("labelUnit", "grading", "exhaustive", "windowMatching", "documentKeys", "graphModeMatching",
              "ingestionSubset"):
        L.append(f"- {k}: {sem[k]}")
    for k, v in sem["metrics"].items():
        L.append(f"- {k}: {v}")
    L.append("")
    L.append("Rules: R-top (ranking answer), R-row (named researcher and the row's IDs), R-pair and "
             "R-pair-negative (direct collaboration), R-path (shortest path). A label marked v1 is also "
             "an entity under semantic-relevance-rule-v1.")
    L.append("")
    L.append("## Labelled questions")
    for q in r["questions"]:
        L.append("")
        L.append(f"### {q['id']} ({q['category']}, {', '.join(q['windows'])})")
        L.append("")
        L.append(f"Question: {q['question']}")
        L.append("")
        L.append(f"Rule: {q['rule']}." + (" The expected answer is negative." if q["negativeAnswer"] else ""))
        L.append("")
        L.append("| Type | ID | Name | v1 | Documents |")
        L.append("|---|---|---|---|---|")
        for x in q["labels"]:
            if x["documents"]:
                d = "; ".join(f"{d['documentType']}" + (f" {d['window']}" if d["window"] else "") for d in x["documents"])
            else:
                d = "none: " + x["documentNote"]
            idt = x["id"].replace("|", " / ")
            nm = (x["name"] or "-").replace("|", "/")
            L.append(f"| {x['type']} | `{idt}` | {nm} | {'yes' if x['inSemanticRuleV1'] else 'no'} | {d} |")
        L.append("")
        L.append(f"Relevant documents: {q['counts']['relevantDocuments']}. Review: [ ] accept  [ ] change: ")
    L.append("")
    L.append("## Excluded questions")
    L.append("")
    if not r["excluded"]:
        L.append("None.")
    for x in r["excluded"]:
        L.append(f"- {x['id']} ({x['category']}): {x['question']}")
        L.append(f"  Reason: {x['reason']}. Review: [ ] keep excluded  [ ] label as: ")
    L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    if len(sys.argv) != 7:
        die("usage: relevance_labels_v1.py <questions-v1.json> <frozen-raw.sha256> <spark run dir> "
            "<spark run manifest> <out json> <out review md>")
    try:
        main(*sys.argv[1:])
    except LabelError as err:
        die(str(err))
