"""Group 2: graph correctness census and sampled provenance audit of run-ccf619c509611f06.

Independent of the Spark code: standard-library Python over the frozen JSON-lines graph
export (the Phase 08 JSON-lines copy of the Parquet tables), the frozen Hadoop export,
the frozen entity-resolution decisions and the frozen source sample files.
Usage: python3 -I graph_check.py
"""

import collections
import gzip
import hashlib
import html
import itertools
import json
import pathlib
import random
import re
import sys
import unicodedata

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from frozen import MAIN, Frozen, rate, wilson, write_json, write_text  # noqa: E402

BASE = MAIN / "datasets/samples/local/2026-11-24-25k"
SPARK_RUN = "run-ccf619c509611f06"
HADOOP_RUN = "run-03a81f6f54f3fc3c"
ER_RUN = "run-cb5a0421c406737d"
SNAP = "snapshot=2026-11-24"
GRAPH = BASE / f"spark-out/spark/{SNAP}/run_id={SPARK_RUN}"
JSONL = GRAPH / "jsonl"
EXPORT = BASE / f"hadoop-out/export/{SNAP}/run_id={HADOOP_RUN}"
DECISIONS = BASE / f"er-out/match-decisions/policy=er-v1/{SNAP}/run_id={ER_RUN}"
WINDOWS = {
    "1950-2026": (1950, 2026),
    "2000-2009": (2000, 2009),
    "2010-2014": (2010, 2014),
    "2015-2026": (2015, 2026),
}
LABELS = ["Researcher", "Work", "Topic", "Institution", "Venue"]
EDGE_TYPES = {
    "AUTHORED": ("Researcher", "Work"),
    "COAUTHORED_WITH": ("Researcher", "Researcher"),
    "AFFILIATED_WITH": ("Researcher", "Institution"),
    "HAS_TOPIC": ("Work", "Topic"),
    "PUBLISHED_IN": ("Work", "Venue"),
}
TEAM_CAP = 300
CORE_CAP = 64
SEED = 20261129
SAMPLE_MAIN = 200
SAMPLE_MULTI = 50

frozen = Frozen()


def dup(keys_seen, total):
    return rate(total - keys_seen, total)


def census():
    nodes = {}  # nodeId -> label
    node_rows = collections.Counter()
    duplicate_node_rows = 0
    works = {}  # workId -> (year, memberWorkIds)
    researcher_mentions = {}
    bad_run_id = collections.Counter()
    for label in LABELS:
        for _, n in frozen.json_lines(JSONL / f"graph-nodes/label={label}", ".json"):
            node_rows[label] += 1
            if n["nodeId"] in nodes:
                duplicate_node_rows += 1
            nodes[n["nodeId"]] = label
            if n["provenance"]["runId"] != SPARK_RUN:
                bad_run_id["graph-nodes"] += 1
            p = n["properties"]
            if label == "Work":
                year = int(p["year"]) if p.get("year") else None
                works[n["nodeId"]] = (year, p["memberWorkIds"].split("|"))
            elif label == "Researcher":
                researcher_mentions[n["nodeId"]] = p["mentionIds"]

    edge_stats = {}
    edge_ids = set()
    logical = set()
    incident = collections.defaultdict(set)  # edge type -> node ids with an edge
    authored = {}  # (researcher, work) -> (mentionIds, teamSize, year)
    authors_of = collections.defaultdict(set)
    year_disagree = 0
    coauthored_graph = {}
    duplicate_edge_ids = 0
    for edge_type, (from_label, to_label) in EDGE_TYPES.items():
        s = collections.Counter()
        for _, e in frozen.json_lines(JSONL / f"graph-edges/edgeType={edge_type}", ".json"):
            s["rows"] += 1
            a, b = e["fromId"], e["toId"]
            from_ok = nodes.get(a) == from_label
            to_ok = nodes.get(b) == to_label
            s["endpointRefsResolved"] += from_ok + to_ok
            s["edgesBothResolved"] += from_ok and to_ok
            if e["edgeId"] in edge_ids:
                duplicate_edge_ids += 1
            edge_ids.add(e["edgeId"])
            if e["provenance"]["runId"] != SPARK_RUN:
                bad_run_id["graph-edges"] += 1
            p = e["properties"]
            window = p.get("window", "")
            if edge_type == "COAUTHORED_WITH":
                key = (edge_type, *sorted((a, b)), window)
                if a == b:
                    s["selfLoops"] += 1
                coauthored_graph[(p["coauthorEdgeId"], window)] = (
                    a, b, int(p["jointPublicationCount"]),
                    int(p["firstCollaborationYear"]), int(p["lastCollaborationYear"]),
                )
            else:
                key = (edge_type, a, b, window)
            if key in logical:
                s["duplicateLogicalRows"] += 1
            logical.add(key)
            incident[edge_type].add(a)
            incident[edge_type].add(b)
            if edge_type == "AUTHORED":
                year = int(p["year"]) if p.get("year") else None
                authored[(a, b)] = (p["mentionIds"], int(p["teamSize"]), year)
                authors_of[b].add(a)
                if b in works and works[b][0] != year:
                    year_disagree += 1
        edge_stats[edge_type] = {
            "rows": s["rows"],
            "referentialIntegrity_edges": rate(s["edgesBothResolved"], s["rows"]),
            "referentialIntegrity_endpointRefs": rate(s["endpointRefsResolved"], 2 * s["rows"]),
            "duplicateLogicalEdgeRate": rate(s["duplicateLogicalRows"], s["rows"]),
            "selfLoops": s["selfLoops"],
        }
    total_edges = sum(v["rows"] for v in edge_stats.values())
    total_nodes = sum(node_rows.values())

    by_label = collections.defaultdict(list)
    for node_id, label in nodes.items():
        by_label[label].append(node_id)
    need = {
        "Researcher": ["AUTHORED"],
        "Work": ["AUTHORED"],
        "Topic": ["HAS_TOPIC"],
        "Institution": ["AFFILIATED_WITH"],
        "Venue": ["PUBLISHED_IN"],
    }
    orphans = {}
    isolated_total = 0
    for label in LABELS:
        ids = by_label[label]
        any_edge = sum(1 for i in ids if not any(i in incident[t] for t in EDGE_TYPES))
        isolated_total += any_edge
        orphans[label] = {
            "noEdgeOfAnyType": rate(any_edge, len(ids)),
            "missingDefiningEdge": {
                t: rate(sum(1 for i in ids if i not in incident[t]), len(ids)) for t in need[label]
            },
        }
    orphans["Researcher"]["noCoauthorEdgeInAnyWindow"] = rate(
        sum(1 for i in by_label["Researcher"] if i not in incident["COAUTHORED_WITH"]),
        len(by_label["Researcher"]),
    )
    orphans["Work"]["noVenueEdge_optionalLink"] = rate(
        sum(1 for i in by_label["Work"] if i not in incident["PUBLISHED_IN"]), len(by_label["Work"])
    )
    orphans["Work"]["noTopicEdge_optionalLink"] = rate(
        sum(1 for i in by_label["Work"] if i not in incident["HAS_TOPIC"]), len(by_label["Work"])
    )
    orphans["allNodes_noEdgeOfAnyType"] = rate(isolated_total, total_nodes)

    mention_owner = {}
    mention_shared = 0
    mention_total = 0
    for r, joined in researcher_mentions.items():
        for m in joined.split("|"):
            mention_total += 1
            if m in mention_owner:
                mention_shared += 1
            mention_owner[m] = r

    # Independent expectation of coauthor pairs from AUTHORED edges and work years.
    pair_works = collections.defaultdict(list)
    above_cap = 0
    for work, authors in authors_of.items():
        if len(authors) > TEAM_CAP:
            above_cap += 1
            continue
        for pair in itertools.combinations(sorted(authors), 2):
            pair_works[pair].append(work)
    pair_work_incidences = sum(len(v) for v in pair_works.values())

    # Second expectation, added after the first run showed pairs with AUTHORED edges to one
    # work but no coauthor edge: a pair counts only when at least one source work record
    # lists a mention of each researcher.
    mention_source = collections.defaultdict(set)
    for _, ap in frozen.json_lines(EXPORT / "authorpapers", ".gz"):
        mention_source[ap["mentionId"]].add(ap["workId"])
    sources_of = {
        key: set().union(*(mention_source[m] for m in value[0].split("|")))
        for key, value in authored.items()
    }
    names = {}
    for _, n in frozen.json_lines(JSONL / "graph-nodes/label=Researcher", ".json"):
        names[n["nodeId"]] = " ".join(n["properties"]["displayName"].casefold().split())
    colisted_works = collections.defaultdict(list)
    not_colisted = collections.Counter()
    for (a, b), ws in pair_works.items():
        for w in ws:
            if sources_of[(a, w)] & sources_of[(b, w)]:
                colisted_works[(a, b)].append(w)
            else:
                not_colisted["incidences"] += 1
                not_colisted["identicalDisplayNames"] += names[a] == names[b]
    colisted_incidences = sum(len(v) for v in colisted_works.values())

    team_size = {}
    for _, t in frozen.json_lines(EXPORT / "teams", ".gz"):
        team_size[t["workId"]] = max(t["teamSize"], team_size.get(t["workId"], 0))
    teams_above_lists = sum(
        1
        for w, authors in authors_of.items()
        if len(authors) > max((team_size.get(x, 0) for x in works[w][1]), default=0)
    )
    del mention_source, sources_of, names, team_size

    windows = {}
    table_ids = set()
    table_dup_ids = 0
    table_logical = set()
    table_dup_logical = 0
    table_rows = 0
    all_edges = []  # (window, edgeId, record) population for the audit
    graph_matched = 0
    for window, (low, high) in WINDOWS.items():
        expected = {}
        for pair, ws in pair_works.items():
            inside = [w for w in ws if works[w][0] is not None and low <= works[w][0] <= high]
            if inside:
                expected[pair] = inside
        expected_colisted = {}
        for pair, ws in colisted_works.items():
            inside = [w for w in ws if works[w][0] is not None and low <= works[w][0] <= high]
            if inside:
                expected_colisted[pair] = set(inside)
        c = collections.Counter()
        seen_pairs = set()
        degree = collections.Counter()
        weight = collections.Counter()
        adjacency = collections.defaultdict(list)
        folder = JSONL / f"coauthor-edges/windowLabel={window}"
        for _, e in frozen.json_lines(folder, ".json"):
            table_rows += 1
            c["rows"] += 1
            a, b = e["researcherA"], e["researcherB"]
            support = e["supportingWorkIds"]
            if (window, e["edgeId"]) in table_ids:
                table_dup_ids += 1
            table_ids.add((window, e["edgeId"]))
            key = (window, *sorted((a, b)))
            if key in table_logical:
                table_dup_logical += 1
            table_logical.add(key)
            pair = tuple(sorted((a, b)))
            seen_pairs.add(pair)
            resolved = [w for w in support if w in works]
            c["supportRefs"] += len(support)
            c["supportRefsResolved"] += len(resolved)
            both = [w for w in support if (a, w) in authored and (b, w) in authored]
            c["supportRefsBothAuthored"] += len(both)
            in_window = [
                w for w in resolved if works[w][0] is not None and low <= works[w][0] <= high
            ]
            c["supportRefsInWindow"] += len(in_window)
            good = set(both) & set(in_window)
            c["edgesWithAtLeastOneSupport"] += bool(good)
            years = [works[w][0] for w in resolved if works[w][0] is not None]
            checks = {
                "allSupportValid": bool(support) and set(support) == good,
                "weightEqualsDistinctSupport": e["jointPublicationCount"] == len(set(support))
                and len(set(support)) == len(support),
                "firstLastYear": bool(years)
                and e["firstCollaborationYear"] == min(years)
                and e["lastCollaborationYear"] == max(years),
                "representativeSubsetOfSupport": set(e["representativeWorkIds"]) <= set(support)
                and 0 < len(e["representativeWorkIds"]) <= 5,
                "supportCompleteVersusAuthored": set(support) == set(expected.get(pair, [])),
                "windowFields": (e["window"]["startYear"], e["window"]["endYear"]) == (low, high),
                "runId": e["provenance"]["runId"] == SPARK_RUN,
                "canonicalOrder": a < b,
            }
            for name, ok in checks.items():
                c["check_" + name] += ok
            c["edgesAllChecks"] += all(checks.values())
            c["supportEqualsCoListed"] += set(support) == expected_colisted.get(pair, set())
            g = coauthored_graph.get((e["edgeId"], window))
            graph_matched += g is not None and set(g[:2]) == {a, b} and g[2:] == (
                e["jointPublicationCount"], e["firstCollaborationYear"], e["lastCollaborationYear"]
            )
            degree[a] += 1
            degree[b] += 1
            weight[a] += e["jointPublicationCount"]
            weight[b] += e["jointPublicationCount"]
            adjacency[a].append(b)
            adjacency[b].append(a)
            all_edges.append((window, e["edgeId"], e))

        works_in_window = collections.Counter()
        for (r, w) in authored:
            year = works[w][0] if w in works else None
            if year is not None and low <= year <= high:
                works_in_window[r] += 1

        metrics = {}
        for _, m in frozen.json_lines(JSONL / f"researcher-metrics/windowLabel={window}", ".json"):
            if m["researcherId"] in metrics:
                c["metricsDuplicateRows"] += 1
            metrics[m["researcherId"]] = (
                m["distinctCoauthorCount"], m["publicationCount"], m["weightedDegree"],
                m["componentId"], m["componentSize"], m["coreness"],
            )
        # Components by union-find, coreness by peeling: both written here from scratch.
        parent = {r: r for r in metrics}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for a, neighbours in adjacency.items():
            for b in neighbours:
                if a in parent and b in parent:
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[ra] = rb
        root_of = {r: find(r) for r in metrics}
        size_of_root = collections.Counter(root_of.values())
        ids_by_root = collections.defaultdict(set)
        roots_by_id = collections.defaultdict(set)
        for r, root in root_of.items():
            ids_by_root[root].add(metrics[r][3])
            roots_by_id[metrics[r][3]].add(root)
        partition_equal = all(len(v) == 1 for v in ids_by_root.values()) and all(
            len(v) == 1 for v in roots_by_id.values()
        )
        remaining = {r: degree[r] for r in metrics}
        buckets = collections.defaultdict(set)
        for r, d in remaining.items():
            buckets[d].add(r)
        core = {}
        k = 0
        level = 0
        while len(core) < len(metrics):
            while not buckets.get(level):
                level += 1
            r = buckets[level].pop()
            k = max(k, level)
            core[r] = k
            for n in adjacency.get(r, []):
                if n not in core and n in remaining:
                    d = remaining[n]
                    buckets[d].discard(n)
                    remaining[n] = d - 1
                    buckets[d - 1].add(n)
            level = max(0, level - 1)

        n_metrics = len(metrics)
        edges_n = c["rows"]
        windows[window] = {
            "tableRows": edges_n,
            "expectedPairsFromAuthored": len(expected),
            "expectedPairsMissingFromTable": len(set(expected) - seen_pairs),
            "tablePairsNotExpected": len(seen_pairs - set(expected)),
            "coListedDefinition": {
                "expectedPairs": len(expected_colisted),
                "expectedPairsMissingFromTable": len(set(expected_colisted) - seen_pairs),
                "tablePairsNotExpected": len(seen_pairs - set(expected_colisted)),
                "edgeSupportSetEqualsExpected": rate(c["supportEqualsCoListed"], edges_n),
            },
            "coauthorEdgeSupportRate": rate(c["edgesWithAtLeastOneSupport"], edges_n),
            "coauthorEdgeAllChecksRate": rate(c["edgesAllChecks"], edges_n),
            "supportReferenceIntegrity": rate(c["supportRefsResolved"], c["supportRefs"]),
            "supportReferenceBothAuthorsRate": rate(c["supportRefsBothAuthored"], c["supportRefs"]),
            "supportReferenceInWindowRate": rate(c["supportRefsInWindow"], c["supportRefs"]),
            "checks": {
                k[len("check_"):]: rate(v, edges_n) for k, v in c.items() if k.startswith("check_")
            },
            "metricsRows": n_metrics,
            "metricsDuplicateRows": c["metricsDuplicateRows"],
            "metricsIdsNotResearcherNodes": sum(
                1 for r in metrics if nodes.get(r) != "Researcher"
            ),
            "metricsSetEqualsAuthorsInWindow": set(metrics) == set(works_in_window),
            "edgeEndpointsWithoutMetricsRow": len(set(degree) - set(metrics)),
            "recomputed": {
                "distinctCoauthorCount_equals_degree": rate(
                    sum(1 for r, m in metrics.items() if m[0] == degree[r]), n_metrics
                ),
                "publicationCount_equals_authoredWorksInWindow": rate(
                    sum(1 for r, m in metrics.items() if m[1] == works_in_window[r]), n_metrics
                ),
                "weightedDegree_equals_sumOfJointPublicationCounts": rate(
                    sum(1 for r, m in metrics.items() if m[2] == weight[r]), n_metrics
                ),
                "componentPartitionEqualsUnionFind": partition_equal,
                "components": len(size_of_root),
                "largestComponent": max(size_of_root.values()),
                "componentSize_matches": rate(
                    sum(1 for r, m in metrics.items() if m[4] == size_of_root[root_of[r]]),
                    n_metrics,
                ),
                "coreness_equals_peeling_capped": rate(
                    sum(1 for r, m in metrics.items() if m[5] == min(core[r], CORE_CAP)), n_metrics
                ),
                "maxCorenessUncapped": max(core.values()),
                "researchersAtOrAboveCoreCap": sum(1 for v in core.values() if v >= CORE_CAP),
            },
        }

    result = {
        "runId": SPARK_RUN,
        "nodes": {
            "rows": total_nodes,
            "rowsByLabel": dict(node_rows),
            "duplicateNodeIdRate": dup(len(nodes), total_nodes),
            "duplicateNodeIdRows": duplicate_node_rows,
        },
        "edges": {
            "rows": total_edges,
            "byType": edge_stats,
            "duplicateEdgeIdRate": rate(duplicate_edge_ids, total_edges),
            "referentialIntegrityAll_edges": rate(
                sum(v["referentialIntegrity_edges"]["numerator"] for v in edge_stats.values()),
                total_edges,
            ),
        },
        "orphans": orphans,
        "authored": {
            "edges": len(authored),
            "yearDiffersFromWorkNode": year_disagree,
            "worksWithMoreResearchersThanTeamCap": above_cap,
            "pairWorkIncidencesRecomputed": pair_work_incidences,
            "pairWorkIncidencesCoListedInASourceRecord": colisted_incidences,
            "pairWorkIncidencesNotCoListed": not_colisted["incidences"],
            "notCoListedWithIdenticalDisplayNames": not_colisted["identicalDisplayNames"],
            "worksWithMoreResearchersThanEverySourceTeam": teams_above_lists,
        },
        "researcherMentions": {
            "mentionReferences": mention_total,
            "distinctMentions": len(mention_owner),
            "mentionInTwoResearchersRate": rate(mention_shared, mention_total),
        },
        "coauthorTable": {
            "rows": table_rows,
            "duplicateEdgeIdWithinWindowRate": rate(table_dup_ids, table_rows),
            "duplicatePairWithinWindowRate": rate(table_dup_logical, table_rows),
            "matchingCoauthoredWithGraphEdge": rate(graph_matched, table_rows),
            "coauthoredWithGraphEdgeRows": edge_stats["COAUTHORED_WITH"]["rows"],
        },
        "windows": windows,
        "provenanceRunIdMismatches": dict(bad_run_id),
    }
    return result, nodes, works, researcher_mentions, authored, pair_works, all_edges


# ---------------------------------------------------------------- audit


def norm_space(s):
    return " ".join(unicodedata.normalize("NFC", s or "").split())


def norm_doi(s):
    if not s:
        return None
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", s.strip().lower())


def openalex_key(s):
    return (s or "").rstrip("/").rsplit("/", 1)[-1]


def load_dblp(wanted):
    """Raw DBLP records by key, read line by line from the sample XML."""
    found = collections.defaultdict(list)
    if not wanted:
        return found
    open_tag = re.compile(r'^<(article|inproceedings|incollection|book|phdthesis|mastersthesis|proceedings)\b[^>]*\bkey="([^"]+)"')
    with open(frozen.path(BASE / "dblp-sample.xml"), encoding="iso-8859-1") as f:
        key = None
        tag = None
        lines = []
        for line in f:
            if key is None:
                m = open_tag.match(line)
                if m:
                    tag, key = m.group(1), html.unescape(m.group(2))
                    lines = []
            if key is not None:
                lines.append(line)
                if f"</{tag}>" in line:
                    if key in wanted:
                        text = "".join(lines)
                        authors = [
                            html.unescape(re.sub(r"<[^>]+>", "", a))
                            for a in re.findall(r"<author\b[^>]*>(.*?)</author>", text, re.S)
                        ]
                        year = re.search(r"<year>(\d+)</year>", text)
                        dois = [
                            norm_doi(html.unescape(u))
                            for u in re.findall(r"<ee\b[^>]*>(.*?)</ee>", text)
                            if "doi.org/" in u
                        ]
                        found[key].append(
                            {
                                "authors": [[a] for a in authors],
                                "year": int(year.group(1)) if year else None,
                                "dois": dois,
                            }
                        )
                    key = None
    return found


def load_openalex(wanted):
    found = collections.defaultdict(list)
    with open(frozen.path(BASE / "openalex-works.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            key = openalex_key(r.get("id"))
            if key in wanted:
                authors = []
                for a in r.get("authorships") or []:
                    names = [a.get("raw_author_name"), (a.get("author") or {}).get("display_name")]
                    authors.append([n for n in names if n])
                found[key].append(
                    {"authors": authors, "year": r.get("publication_year"),
                     "dois": [norm_doi(r.get("doi"))]}
                )
    return found


def load_crossref(wanted):
    found = collections.defaultdict(list)
    with open(frozen.path(BASE / "crossref-works.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            key = norm_doi(r.get("DOI"))
            if key in wanted:
                authors = []
                for a in r.get("author") or []:
                    full = " ".join(x for x in (a.get("given"), a.get("family")) if x)
                    authors.append([n for n in (full, a.get("name")) if n])
                parts = (r.get("issued") or {}).get("date-parts") or [[None]]
                found[key].append({"authors": authors, "year": parts[0][0], "dois": [key]})
    return found


def connected(members, links):
    if len(members) <= 1:
        return True
    adjacency = collections.defaultdict(set)
    for a, b in links:
        adjacency[a].add(b)
        adjacency[b].add(a)
    start = next(iter(members))
    seen, stack = {start}, [start]
    while stack:
        x = stack.pop()
        for y in adjacency[x]:
            if y in members and y not in seen:
                seen.add(y)
                stack.append(y)
    return seen == set(members)


def audit(nodes, works, researcher_mentions, authored, pair_works, all_edges):
    population = sorted(all_edges, key=lambda t: (t[0], t[1]))
    rng = random.Random(SEED)
    main_sample = rng.sample(population, SAMPLE_MAIN)
    main_keys = {(w, i) for w, i, _ in main_sample}
    multi_population = [
        t for t in population if t[2]["jointPublicationCount"] >= 2 and (t[0], t[1]) not in main_keys
    ]
    multi_sample = rng.sample(multi_population, min(SAMPLE_MULTI, len(multi_population)))
    sample = [("simple-random", t) for t in main_sample] + [
        ("multi-publication supplement", t) for t in multi_sample
    ]

    need_mentions, need_members, need_work_nodes, need_researchers = set(), set(), set(), set()
    for _, (_, _, e) in sample:
        for r in (e["researcherA"], e["researcherB"]):
            need_researchers.add(r)
            need_mentions.update(researcher_mentions.get(r, "").split("|"))
        for w in e["supportingWorkIds"]:
            need_work_nodes.add(w)
            need_members.update(works.get(w, (None, []))[1])
    need_mentions.discard("")

    def pick(table, field, wanted):
        out = collections.defaultdict(list)
        for _, r in frozen.json_lines(EXPORT / table, ".gz"):
            if r[field] in wanted:
                out[r[field]].append(r)
        return out

    author_papers = pick("authorpapers", "mentionId", need_mentions)
    mentions = pick("mentions", "mentionId", need_mentions)
    source_works = pick("works", "workId", need_members)
    teams = pick("teams", "workId", need_members)

    mention_links, work_links = [], []
    for _, d in frozen.json_lines(DECISIONS / "accepted", ".gz"):
        if d["provenance"]["runId"] != ER_RUN:
            raise SystemExit("accepted decision of another run: " + d["decisionId"])
        if d["kind"] == "RESEARCHER":
            if d["sourceId"] in need_mentions and d["targetId"] in need_mentions:
                mention_links.append((d["sourceId"], d["targetId"]))
        elif d["sourceId"] in need_members and d["targetId"] in need_members:
            work_links.append((d["sourceId"], d["targetId"]))

    wanted = {"DBLP": set(), "OPENALEX": set(), "CROSSREF": set()}
    for records in source_works.values():
        for s in records:
            key = s["sourceRecordId"]
            if s["source"] == "OPENALEX":
                key = openalex_key(key)
            elif s["source"] == "CROSSREF":
                key = norm_doi(key)
            wanted[s["source"]].add(key)
    raw = {
        "DBLP": load_dblp(wanted["DBLP"]),
        "OPENALEX": load_openalex(wanted["OPENALEX"]),
        "CROSSREF": load_crossref(wanted["CROSSREF"]),
    }

    def raw_records(source_work):
        key = source_work["sourceRecordId"]
        if source_work["source"] == "OPENALEX":
            key = openalex_key(key)
        elif source_work["source"] == "CROSSREF":
            key = norm_doi(key)
        return raw[source_work["source"]].get(key, [])

    results = []
    for stratum, (window, edge_id, e) in sample:
        low, high = WINDOWS[window]
        a, b = e["researcherA"], e["researcherB"]
        support = e["supportingWorkIds"]
        checks = collections.OrderedDict(
            (name, True)
            for name in [
                "endpointsAreResearcherNodes",
                "supportingWorksAreWorkNodes",
                "bothAuthoredEverySupport",
                "mentionsBelongToResearcherNode",
                "authorPaperRowForEveryMention",
                "mentionSourceWorkIsMemberOfCanonicalWork",
                "hadoopWorkListsMentionAtPosition",
                "teamListsMention",
                "mentionExportRowAgrees",
                "sourceRecordFound",
                "authorNameAtSourcePosition",
                "bothAuthorsOnEverySupport",
                "yearInWindow",
                "yearSupportedByASourceRecord",
                "weightEqualsSupportCount",
                "weightCompleteVersusAuthored",
                "firstLastYear",
                "runIds",
                "memberWorksLinkedByAcceptedDecisions",
                "researcherMentionsLinkedByAcceptedDecisions",
            ]
        )
        notes = []
        trace = []

        def fail(name, why):
            checks[name] = False
            notes.append(f"{name}: {why}")

        for r in (a, b):
            if nodes.get(r) != "Researcher":
                fail("endpointsAreResearcherNodes", r)
            members = set(researcher_mentions.get(r, "").split("|"))
            if not connected(members, mention_links):
                fail("researcherMentionsLinkedByAcceptedDecisions", r)
        if e["provenance"]["runId"] != SPARK_RUN:
            fail("runIds", "edge")
        years = []
        co_listed_works = 0
        for w in support:
            if w not in works:
                fail("supportingWorksAreWorkNodes", w)
                continue
            year, members = works[w]
            if year is None or not low <= year <= high:
                fail("yearInWindow", f"{w} {year}")
            else:
                years.append(year)
            if not connected(set(members), work_links):
                fail("memberWorksLinkedByAcceptedDecisions", w)
            per_author = {}
            source_years = set()
            listed_in_source = {}
            for r in (a, b):
                if (r, w) not in authored:
                    fail("bothAuthoredEverySupport", f"{r} {w}")
                    continue
                mention_ids = authored[(r, w)][0].split("|")
                node_mentions = set(researcher_mentions.get(r, "").split("|"))
                for m in mention_ids:
                    if m not in node_mentions:
                        fail("mentionsBelongToResearcherNode", f"{r} {m}")
                    rows = author_papers.get(m, [])
                    if not rows:
                        fail("authorPaperRowForEveryMention", m)
                        continue
                    for ap in rows:
                        if ap["provenance"]["runId"] != HADOOP_RUN:
                            fail("runIds", f"authorpaper {m}")
                        member = ap["workId"]
                        if member not in members:
                            fail("mentionSourceWorkIsMemberOfCanonicalWork", f"{m} {member}")
                        candidates = source_works.get(member, [])
                        listed = [
                            (s, x) for s in candidates for x in s["authors"] if x["mentionId"] == m
                        ]
                        if not listed or all(x["position"] != ap["position"] for _, x in listed):
                            fail("hadoopWorkListsMentionAtPosition", f"{m} {member}")
                        if not any(m in t["mentionIds"] for t in teams.get(member, [])):
                            fail("teamListsMention", f"{m} {member}")
                        mrows = mentions.get(m, [])
                        if not any(
                            x["workId"] == member and x["position"] == ap["position"] for x in mrows
                        ):
                            fail("mentionExportRowAgrees", m)
                        hit = False
                        for s, x in listed:
                            if s["provenance"]["runId"] != HADOOP_RUN:
                                fail("runIds", f"work {member}")
                            records = raw_records(s)
                            if not records:
                                fail("sourceRecordFound", f"{s['source']} {s['sourceRecordId']}")
                            for record in records:
                                source_years.add(record["year"])
                                names = record["authors"]
                                p = x["position"]
                                if p < len(names) and norm_space(x["rawName"]) in {
                                    norm_space(n) for n in names[p]
                                }:
                                    hit = True
                                    key = (s["source"], s["sourceRecordId"])
                                    listed_in_source.setdefault(key, set()).add(r)
                                    trace.append(
                                        {
                                            "work": w, "researcher": r, "mentionId": m,
                                            "source": s["source"],
                                            "sourceRecordId": s["sourceRecordId"],
                                            "position": p, "rawName": x["rawName"],
                                            "sourceYear": record["year"],
                                        }
                                    )
                        if not hit:
                            fail("authorNameAtSourcePosition", f"{m} {member}")
                        else:
                            per_author[r] = True
            if len(per_author) != 2:
                fail("bothAuthorsOnEverySupport", w)
            if any(len(v) == 2 for v in listed_in_source.values()):
                co_listed_works += 1
            if year not in source_years:
                member_years = sorted(
                    {
                        str(record["year"])
                        for member in members
                        for s in source_works.get(member, [])
                        for record in raw_records(s)
                    }
                )
                fail(
                    "yearSupportedByASourceRecord",
                    f"{w} graph year {year}; years of the records listing the two authors "
                    f"{sorted(map(str, source_years))}; years of every member source record "
                    f"{member_years}",
                )
        if not (e["jointPublicationCount"] == len(set(support)) == len(support)):
            fail("weightEqualsSupportCount", str(e["jointPublicationCount"]))
        expected = [
            w for w in pair_works.get(tuple(sorted((a, b))), [])
            if works[w][0] is not None and low <= works[w][0] <= high
        ]
        if set(expected) != set(support):
            fail("weightCompleteVersusAuthored", f"expected {len(expected)} got {len(support)}")
        if not years or (e["firstCollaborationYear"], e["lastCollaborationYear"]) != (
            min(years), max(years)
        ):
            fail("firstLastYear", "mismatch")
        results.append(
            {
                "stratum": stratum,
                "window": window,
                "edgeId": edge_id,
                "researcherA": a,
                "researcherB": b,
                "jointPublicationCount": e["jointPublicationCount"],
                "supportingWorkIds": support,
                "passed": all(checks.values()),
                "failedChecks": [k for k, v in checks.items() if not v],
                "notes": notes,
                "supportsWithBothAuthorsInOneSourceRecord": co_listed_works,
                "supports": len(support),
                "trace": trace,
            }
        )

    # Chain from the run manifests back to the sample source files.
    spark_manifest = frozen.json(BASE / f"spark-out/run-manifests/{SPARK_RUN}.json")
    er_manifest = frozen.json(BASE / f"er-out/run-manifests/{ER_RUN}.json")
    hadoop_manifest = frozen.json(BASE / f"hadoop-out/run-manifests/{HADOOP_RUN}.json")
    retrieval = frozen.json(BASE / "retrieval.json")
    chain = {
        "sparkManifestNamesHadoopRun": spark_manifest["inputs"]["hadoop"]["runId"] == HADOOP_RUN,
        "sparkManifestNamesErRun": spark_manifest["inputs"]["entityResolution"]["runId"] == ER_RUN,
        "erManifestNamesHadoopRun": er_manifest["upstreamRunId"] == HADOOP_RUN,
        "hadoopManifestNamesSampleFiles": [
            hadoop_manifest[k] == str(BASE / n)
            for k, n in (("dblp", "dblp-sample.xml"), ("openAlex", "openalex-works.jsonl"),
                         ("crossref", "crossref-works.jsonl"))
        ],
        "sourceFileHashEqualsRetrievalRecord": {
            k: frozen.hashes[str(BASE / retrieval[k]["file"])] == retrieval[k]["sha256"]
            for k in ("dblp", "openalex", "crossref")
        },
    }
    # Run ID = hash of the canonical manifest JSON (core Ids.run; reimplemented here).
    ids = {}
    for rid, m in ((SPARK_RUN, spark_manifest), (ER_RUN, er_manifest), (HADOOP_RUN, hadoop_manifest)):
        text = json.dumps(m, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        ids[rid] = {"recomputed": "run-" + digest, "match": "run-" + digest == rid}
    chain["runIdFromManifestHash_informational"] = ids

    summary = {}
    for name in ("simple-random", "multi-publication supplement", "both"):
        rows = [r for r in results if name == "both" or r["stratum"] == name]
        passed = sum(r["passed"] for r in rows)
        summary[name] = {
            "edges": len(rows),
            "passed": passed,
            "passRate": rate(passed, len(rows)),
            "wilson95": wilson(passed, len(rows)) if name != "both" else None,
            "failuresByCheck": dict(collections.Counter(c for r in rows for c in r["failedChecks"])),
            "supportingWorkReferences": sum(r["supports"] for r in rows),
            "supportRefsWithBothAuthorsInOneSourceRecord": sum(
                r["supportsWithBothAuthorsInOneSourceRecord"] for r in rows
            ),
            "traceRows": sum(len(r["trace"]) for r in rows),
            "traceRowsBySource": dict(
                collections.Counter(t["source"] for r in rows for t in r["trace"])
            ),
            "byWindow": dict(collections.Counter(r["window"] for r in rows)),
        }
    return {
        "seed": SEED,
        "method": (
            "population = all rows of the coauthor-edges table of the four windows, sorted by "
            "(windowLabel, edgeId); Python random.Random(seed).sample without replacement; "
            "then, with the same generator, a separate supplement from the rows with "
            "jointPublicationCount >= 2 that were not drawn first"
        ),
        "populationRows": len(population),
        "multiPublicationPopulationRows": len(multi_population),
        "checksPerEdge": 20,
        "summary": summary,
        "chain": chain,
        "edges": results,
    }


def main():
    result, nodes, works, researcher_mentions, authored, pair_works, all_edges = census()
    neptune = frozen.json(GRAPH / "load-manifests/neptune.json")
    run_summary = frozen.json(BASE / f"spark-out/run-manifests/{SPARK_RUN}-summary.json")
    recorded_windows = {w["window"]: w for w in run_summary["report"]["windows"]}
    comparison = []

    def compare(item, recorded, recomputed):
        comparison.append(
            {"item": item, "recorded": recorded, "recomputed": recomputed,
             "match": recorded == recomputed}
        )

    compare("neptune manifest node rows", neptune["nodes"]["rows"], result["nodes"]["rows"])
    for window, block in result["windows"].items():
        old = recorded_windows[window]
        compare(f"{window} edges", old["edges"], block["tableRows"])
        compare(f"{window} researchers", old["researchers"], block["metricsRows"])
        compare(f"{window} components", old["components"], block["recomputed"]["components"])
        compare(f"{window} largest component", old["largestComponentSize"],
                block["recomputed"]["largestComponent"])
        compare(f"{window} max coreness (capped)", old["maxCoreness"],
                min(CORE_CAP, block["recomputed"]["maxCorenessUncapped"]))
    compare("pair-work incidences, every pair of a work's AUTHORED researchers",
            run_summary["report"]["job2"]["researcherPairWorks"],
            result["authored"]["pairWorkIncidencesRecomputed"])
    compare("pair-work incidences, co-listed in one source record",
            run_summary["report"]["job2"]["researcherPairWorks"],
            result["authored"]["pairWorkIncidencesCoListedInASourceRecord"])
    compare("works with a team above every source list",
            run_summary["report"]["job1"]["worksWithTeamAboveEverySourceList"],
            result["authored"]["worksWithMoreResearchersThanEverySourceTeam"])
    compare("1950-2026 researchers at the coreness cap", recorded_windows["1950-2026"]["corenessAtCap"],
            result["windows"]["1950-2026"]["recomputed"]["researchersAtOrAboveCoreCap"])
    compare("AUTHORED edges", run_summary["report"]["job1"]["authored"], result["authored"]["edges"])
    result["recordedRun"] = {
        "status": run_summary["status"],
        "invariantsChecked": run_summary["invariantsChecked"],
        "invariantFailures": run_summary["invariantFailures"],
        "inputRejects": {
            k: v["rejected"] for k, v in run_summary["report"]["inputs"].items()
            if isinstance(v, dict)
        },
        "job1": run_summary["report"]["job1"],
        "job2": run_summary["report"]["job2"],
    }
    result["comparisonWithRecordedRun"] = comparison

    audit_result = audit(nodes, works, researcher_mentions, authored, pair_works, all_edges)
    result["inputs"] = frozen.manifest()
    write_json("graph-census-25k.json", result)
    write_json("graph-provenance-audit.json", audit_result)

    lines = [
        "# Sampled coauthor-edge provenance audit (generated by experiments/phase-16/graph_check.py)",
        "",
        f"Run {SPARK_RUN}; seed {audit_result['seed']}; population {audit_result['populationRows']} rows.",
        audit_result["method"] + ".",
        "",
        "| # | stratum | window | edgeId | researcherA | researcherB | weight | supports co-listed in one source record | result | failed checks |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(audit_result["edges"], 1):
        lines.append(
            f"| {i} | {r['stratum']} | {r['window']} | {r['edgeId']} | {r['researcherA']} | "
            f"{r['researcherB']} | {r['jointPublicationCount']} | "
            f"{r['supportsWithBothAuthorsInOneSourceRecord']}/{r['supports']} | "
            f"{'PASS' if r['passed'] else 'FAIL'} | {', '.join(r['failedChecks'])} |"
        )
    write_text("graph-provenance-audit.md", "\n".join(lines) + "\n")

    compact = {k: v for k, v in result.items() if k not in ("inputs", "recordedRun", "comparisonWithRecordedRun")}
    print(json.dumps(compact, indent=1))
    print("recorded-run mismatches:", [c for c in comparison if not c["match"]])
    print(json.dumps(audit_result["summary"], indent=1))
    print(json.dumps(audit_result["chain"], indent=1))
    print("inputs verified:", len(result["inputs"]))


if __name__ == "__main__":
    main()
