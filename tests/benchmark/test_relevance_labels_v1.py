"""Unit tests of the relevance-labels-v1 derivation (test-engineer, Phase 16 T2).

Synthetic inputs only; no store, benchmark result or retrieval output is read. The Status
class also reads the two committed outputs (relevance-labels-v1.json and its sheet) to
check the Phase 16 Part 2 status mark.
Run from the repository root:
  python3 -I -B -m unittest discover -s tests/benchmark -p 'test_relevance_labels_v1.py'
Not part of sbt check.
"""

import hashlib
import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("relevance_labels_v1", os.path.join(HERE, "relevance_labels_v1.py"))
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)


def q(expected, op="RESEARCHER_RANKING", window="2010-2014", extra=()):
    return {"id": "t-1", "category": "c", "operation": op, "question": "?", "window": window,
            "extraWindows": list(extra), "constraints": {}, "expected": expected}


def ids(labels, t=None):
    return sorted(x["id"] for x in labels if t is None or x["type"] == t)


class DeriveLabels(unittest.TestCase):
    def test_ranking_labels_the_top_only_never_the_runner_up(self):
        labels, reason = rl.derive_labels(q({"top": "r:a", "topName": "A", "runnerUp": "r:b",
                                             "topValue": 3, "runnerUpValue": 2, "candidates": 9}))
        self.assertIsNone(reason)
        self.assertEqual(ids(labels), ["r:a"])

    def test_filter_ranking_adds_the_topic_or_institution(self):
        labels, _ = rl.derive_labels(q({"top": "r:a", "runnerUp": "r:b", "topicId": "openalex:T1"}, "TOPIC_FILTER"))
        self.assertEqual(ids(labels, "topic"), ["openalex:T1"])
        labels, _ = rl.derive_labels(q({"top": "r:a", "institutionId": "openalex:I1"}, "INSTITUTION_FILTER"))
        self.assertEqual(ids(labels, "institution"), ["openalex:I1"])

    def test_path_labels_every_node_hop_work_and_edge_and_the_path(self):
        e = {"found": True, "path": ["r:a", "r:m", "r:b"], "hops": 2,
             "hopEvidence": [{"from": "r:a", "to": "r:m", "edgeId": "e:1", "supportingWorkIds": ["w:1", "w:2"]},
                             {"from": "r:m", "to": "r:b", "edgeId": "e:2", "supportingWorkIds": ["w:2"]}]}
        labels, _ = rl.derive_labels(q(e, "SHORTEST_PATH"))
        self.assertEqual(ids(labels, "researcher"), ["r:a", "r:b", "r:m"])
        self.assertEqual(ids(labels, "work"), ["w:1", "w:2"])  # a shared work is labelled once
        self.assertEqual(ids(labels, "coauthor-edge"), ["e:1", "e:2"])
        self.assertEqual(ids(labels, "path"), ["r:a|r:m|r:b"])

    def test_no_path_with_no_ids_is_excluded_not_guessed(self):
        labels, reason = rl.derive_labels(q({"found": False, "reachableFromSource": 40}, "SHORTEST_PATH"))
        self.assertEqual(labels, [])
        self.assertIn("names no entity ID", reason)

    def test_negative_pair_keeps_both_researchers_and_no_edge(self):
        labels, _ = rl.derive_labels(q({"found": False, "researcherA": "r:a", "researcherB": "r:b"},
                                       "DIRECT_COAUTHORS"))
        self.assertEqual(ids(labels), ["r:a", "r:b"])

    def test_rule_v1_flag_marks_edges_and_paths_as_additions(self):
        e = {"found": True, "edgeId": "e:1", "researcherA": "r:a", "researcherB": "r:b",
             "supportingWorkIds": ["w:1"], "componentId": "cc:1", "communityId": "cm:1"}
        labels, _ = rl.derive_labels(q(e, "DIRECT_COAUTHORS"))
        flags = {x["type"]: x["inSemanticRuleV1"] for x in labels}
        self.assertEqual(flags, {"researcher": True, "work": True, "coauthor-edge": False,
                                 "component": True, "community": True})

    def test_counts_and_names_never_become_labels(self):
        labels, _ = rl.derive_labels(q({"researcherId": "r:a", "distinctCoauthorCount": 5,
                                        "communitySize": "MISSING_EVIDENCE",
                                        "oracleMemberCountNotExpectedFromWorkflow": 7}))
        self.assertEqual(ids(labels), ["r:a"])

    def test_empty_or_non_string_id_is_refused(self):
        with self.assertRaises(rl.LabelError):
            rl.derive_labels(q({"researcherId": ""}))
        with self.assertRaises(rl.LabelError):
            rl.derive_labels(q({"top": 7}))

    def test_temporal_question_spans_both_windows_without_duplicates(self):
        self.assertEqual(rl.question_windows(q({}, extra=["2015-2026"])), ["2010-2014", "2015-2026"])
        self.assertEqual(rl.question_windows(q({}, extra=["2010-2014"])), ["2010-2014"])

    def test_derivation_is_deterministic_and_sorted(self):
        e = {"researcherB": "r:z", "researcherA": "r:a", "supportingWorkIds": ["w:2", "w:1"], "edgeId": "e:1",
             "found": True}
        a, _ = rl.derive_labels(q(e, "DIRECT_COAUTHORS"))
        b, _ = rl.derive_labels(q(dict(reversed(list(e.items()))), "DIRECT_COAUTHORS"))
        self.assertEqual(a, b)
        self.assertEqual([x["type"] for x in a], ["researcher", "researcher", "work", "work", "coauthor-edge"])


class MatchSummary(unittest.TestCase):
    def row(self, dt, w, ent, gp=None):
        return {"docType": dt, "windowLabel": w, "values": {"entityId": ent}, "graphPath": gp}

    def test_window_is_strict(self):
        wanted = {("researcher-profile", "2010-2014"): {"r:a": [("researcher", "r:a")]}}
        self.assertEqual(rl.match_summary(self.row("researcher-profile", "2010-2014", "r:a"), wanted),
                         [("researcher", "r:a")])
        self.assertEqual(rl.match_summary(self.row("researcher-profile", "1950-2026", "r:a"), wanted), [])
        self.assertEqual(rl.match_summary(self.row("collaboration-community", "2010-2014", "r:a"), wanted), [])

    def test_path_matches_in_either_direction_only_on_the_exact_sequence(self):
        wanted = {("collaboration-path", "2010-2014", "path"): {"r:a|r:m|r:b": [("path", "r:a|r:m|r:b")]}}
        f = lambda gp: rl.match_summary(self.row("collaboration-path", "2010-2014", "ev:graph_path:x", gp), wanted)
        self.assertEqual(f(["r:a", "r:m", "r:b"]), [("path", "r:a|r:m|r:b")])
        self.assertEqual(f(["r:b", "r:m", "r:a"]), [("path", "r:a|r:m|r:b")])
        self.assertEqual(f(["r:a", "r:x", "r:b"]), [])
        self.assertEqual(f(["r:a", "r:b"]), [])

    def test_no_document_type_for_edges_components_institutions(self):
        for t in ("coauthor-edge", "component", "institution"):
            self.assertIsNone(rl.DOC_TYPE[t])
            self.assertIn("graph evidence", rl.NO_DOC_TYPE_NOTE[t])


class Freeze(unittest.TestCase):
    def test_unlisted_and_changed_files_are_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.json")
            with open(p, "w") as h:
                h.write("{}\n")
            good = hashlib.sha256(b"{}\n").hexdigest()
            fz = os.path.join(d, "freeze")
            with open(fz, "w") as h:
                h.write(f"{good}  {p}\n")
            inp = rl.Inputs(rl.read_freeze(fz), d)
            inp.check(p, "test")
            self.assertEqual(inp.used[p]["sha256"], good)
            with open(p, "w") as h:
                h.write("{ }\n")
            with self.assertRaises(rl.LabelError):
                inp.check(p, "test")
            with self.assertRaises(rl.LabelError):
                inp.check(os.path.join(d, "other.json"), "test")

    def test_malformed_freeze_line_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            fz = os.path.join(d, "freeze")
            with open(fz, "w") as h:
                h.write("abc path\n")
            with self.assertRaises(rl.LabelError):
                rl.read_freeze(fz)


EXPECTED_STATUS = "not human-reviewed; unused, because no retrieval output exists"
OLD_STATUS_MARKS = ("ready-for-human-review", "awaiting review", "awaiting human review")


class Status(unittest.TestCase):
    """Phase 16 Part 2: the labels are kept as an artifact, marked unused and not reviewed."""

    def read(self, name):
        with open(os.path.join(HERE, name), encoding="utf-8") as h:
            return h.read()

    def assert_no_old_mark(self, text, where):
        low = text.lower()
        for m in OLD_STATUS_MARKS:
            self.assertNotIn(m, low, f"{where} still carries the status text {m!r}")

    def test_generator_status_is_exact(self):
        self.assertEqual(rl.STATUS, EXPECTED_STATUS)
        self.assert_no_old_mark(self.read("relevance_labels_v1.py"), "relevance_labels_v1.py")

    def test_json_artifact_carries_the_status_and_is_not_for_use(self):
        import json
        doc = json.loads(self.read("relevance-labels-v1.json"))
        self.assertEqual(doc["status"], EXPECTED_STATUS)
        self.assertIs(doc["useBeforeHumanReview"], False)
        self.assertEqual(doc["version"], "relevance-labels-v1")
        self.assert_no_old_mark(self.read("relevance-labels-v1.json"), "relevance-labels-v1.json")

    def test_review_sheet_carries_the_status(self):
        sheet = self.read("relevance-labels-v1-review.md")
        self.assertIn(f"Status: **{EXPECTED_STATUS}**.", sheet.splitlines()[2])
        self.assert_no_old_mark(sheet, "relevance-labels-v1-review.md")

    def test_sheet_renderer_writes_the_status_from_the_result(self):
        r = {"status": rl.STATUS, "generator": rl.GENERATOR,
             "provenance": {"ruleVersion": "v", "benchmarkVersion": "b", "graphRunId": "g", "erRunId": "e",
                            "snapshot": "s", "inputs": [], "freezeList": {"path": "f"}},
             "summary": {"questions": 0, "labelled": 0, "excluded": 0, "labelsByType": {},
                         "relevantDocumentsByType": {}, "questionsWithNoRelevantDocument": []},
             "semantics": rl.SEMANTICS, "questions": [], "excluded": []}
        sheet = rl.review_sheet(r)
        self.assertIn(f"Status: **{EXPECTED_STATUS}**.", sheet)
        self.assert_no_old_mark(sheet, "review_sheet()")


if __name__ == "__main__":
    unittest.main()
