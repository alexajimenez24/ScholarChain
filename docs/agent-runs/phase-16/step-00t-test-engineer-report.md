HARNESS: claude-code
MODEL: claude-opus-5-5 (Opus), high tier (test-engineer default: Claude Code `opus`, effort high, per `.agents/models.json`)

STATUS: READY-FOR-HUMAN-REVIEW (task complete; the labels must not be used until the human has reviewed them)
OWNER: test-engineer
WORK ORDER: Phase 16 Part 1, task T2: retrieval relevance labels v1 from the human-reviewed benchmark question set v1.

FILES CREATED:
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance_labels_v1.py (generator; sha256 3c69439fb48b1346303796a958270d70f26ed198e26ff18cfc4c8e1c9df2573c)
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance-labels-v1.json (labels; status READY-FOR-HUMAN-REVIEW, useBeforeHumanReview false; sha256 bef8ceaec298d17076966c410ab2583004d8be30f34d62fa867c6666f2cea1b9)
- /home/ajcreator/scholarchain-p16/tests/benchmark/relevance-labels-v1-review.md (human review sheet, produced by the generator; sha256 1aa439be242431e929e8a7072ed55db23f8d9426cae34aed7701ee1aa4c31249)
- /home/ajcreator/scholarchain-p16/tests/benchmark/test_relevance_labels_v1.py (unit test of the derivation; sha256 b2188467f39835a1a43306f4eafe223a79b42085ef71a5948cadc9fba26b879d)

FILES MODIFIED: none. Nothing was written under /home/ajcreator/scholarchain, docs/agent-runs/**, datasets/gold/ or any sbt-visible path. A `tests/benchmark/__pycache__` created by the first unit-test run was removed; later runs used `-B`.

COMMANDS RUN (all from /home/ajcreator/scholarchain-p16; output seen):
- `timeout 600 python3 -I tests/benchmark/relevance_labels_v1.py tests/adversarial/resources/benchmark/questions-v1.json docs/agent-runs/phase-16/frozen-raw.sha256 <B>/spark/snapshot=2026-11-24/run_id=run-ccf619c509611f06 <B>/run-manifests/run-ccf619c509611f06.json tests/benchmark/relevance-labels-v1.json tests/benchmark/relevance-labels-v1-review.md`, where B=/home/ajcreator/scholarchain/datasets/samples/local/2026-11-24-25k/spark-out. Output: "relevance-labels-v1: 32 questions labelled, 1 excluded (bq-v1-12); 18 inputs checked against the freeze list", exit 0. Run about 3 s wall time.
- The same command a second time with its output going to the scratchpad (run2.json, run2.md): exit 0, and `cmp` with the first run's output: IDENTICAL (sha256 values above). It was also identical before the last edit.
- Negative check: the same command with a byte-identical copy of the benchmark at a path the freeze list does not name. Output: "...q-copy.json is not in the freeze list", exit 2, no output written.
- `timeout 120 python3 -I -B -m unittest discover -s tests/benchmark -p 'test_relevance_labels_v1.py'`: Ran 15 tests, OK.
- Read-only inspection: the schema of one store row per document type, a count of topic-institution-summary entity kinds in 2010-2014 and 2015-2026 (all topic-keyed: 1169 and 1499 rows, 0 keyed by an institution), and the top-level keys of retrieval.json.
- `sbt check` NOT run (see RISKS).

TEST RESULTS:
- test_relevance_labels_v1.py: 15 passed, 0 failed (DeriveLabels 10, MatchSummary 3, Freeze 2). It covers: a ranking labels only `top` and never the runner-up; a topic or institution filter is added; a path labels every node, hop work and hop edge plus the path itself, with a shared work counted once; a no-path answer with no IDs is excluded and not guessed; a negative pair keeps both researchers; the semanticRuleV1 flag; counts and names never become labels; an empty or non-string ID is refused; temporal windows; deterministic order; strict window matching; a path matches in either direction on the exact sequence only; no document type exists for edges, components or institutions; an unlisted file, a changed file and a malformed freeze line are refused.
- Generator self-checks, all passed: the benchmark version is benchmark-questions-v1; the graph run is run-ccf619c509611f06 and the run manifest names ER run run-cb5a0421c406737d, matching the benchmark; both load manifests name the graph run; each partition's row count equals its manifest; every labelled ID exists in the graph; `topName` and `pathNames` equal the graph display names; researcherId, researcherA and researcherB are among the question's named researchers.
- No failing tests, so there is nothing for the fairness loop.

VALIDATION RESULTS:
- Counts: 33 questions; 32 labelled; 1 excluded (bq-v1-12). Labels by type: researcher 46, work 21, coauthor-edge 13, path 3, component 3, community 3, topic 3, institution 3. Relevant stored documents in the question windows: researcher-profile 49 (46 plus the second window of the 3 temporal questions), collaboration-community 3, topic-institution-summary 3, paper-abstract 3. Every labelled question has at least one relevant document.
- Excluded: bq-v1-12 ("shortest path from Fan Bai to Haizhou Li in 2010-2014"). Its expected answer holds only `found: false` and `reachableFromSource: 40` and names no ID. The endpoint IDs appear in other questions, but this question's expected answer does not determine them, so the human decides.
- Labels with no vector document (the review sheet lists each one): every coauthor-edge, component and institution label (no document type represents them); all 3 expected paths (none of the 52 or 78 collaboration-path documents in their window is that path); 18 of 21 works (no abstract in the export; only dblp:conf/icccn/SongCLBZZ16 and dblp:conf/icpr/OuyangYLW14, the latter counted in 2 questions, have one).
- What "relevant" means, per type (also in the JSON `semantics` and in the sheet):
  - researcher: the ranking answer `top`, a named subject, or a node on the expected path. Document: researcher-profile with that entityId, in a question window.
  - work: a supporting, hop-supporting or maximum-team work. Document: paper-abstract with that workId (abstracts have no window).
  - coauthor-edge: the expected edge or a hop edge. Graph evidence only.
  - path: the unique expected shortest path. Document: collaboration-path whose graphPath equals it in either direction, in the window.
  - component: graph evidence only.
  - community: collaboration-community with that entityId, in the window.
  - topic: topic-institution-summary with that entityId, in the window.
  - institution: no institution-keyed document exists. Graph evidence only.
- Grading: binary; no grades are invented. nDCG is not supported, because the spec asks for nDCG only "when graded relevance labels exist". Recall@K and MRR are supported. Precision@K holds only as a lower bound, because unlabelled items are unjudged and not irrelevant. Its ceiling is min(K, relevant)/K, and most questions have 1 to 5 relevant documents.
- Exhaustiveness: complete under the rule (every entity the expected answer names, and every stored document of those entities in the question windows). It is not complete with respect to usefulness: coauthors, other component or community members, topic works and the runner-up are unlabelled.
- Mapping to retrievable items: match chunks by metadata (documentType, entityId, window). `documentKey` is Spark's chunkId. Per docs/embeddings.md it is the vector key only for a one-chunk document; multi-chunk keys and all abstract keys are made by the loader and are not determined from the stores.
- Protected now: the derivation reads no retrieval output; every input is hash-checked against the freeze list; the output is deterministic; under-derivable questions are excluded with a reason.

ASSUMPTIONS (choices made with the human away; each one is a review point on the sheet):
1. Labels come from the `expected` object only, using the same entity fields as semantic-relevance-rule-v1 (the rule the human reviewed in Phase 09; `BenchmarkWorkflowSuite.entities`). Two typed additions are flagged `inSemanticRuleV1: false`: coauthor-edge (edgeId and hop edgeIds) and path. They are what graph-only retrieval returns for pair and path questions; an evaluator can drop them by the flag.
2. Ranking questions label only `top`, because each asks for one researcher. The runner-up stays unlabelled; it is not judged irrelevant.
3. Window matching is strict: a document counts only in the question window(s), with both windows for temporal questions. Rule v1 matched entityId in any window and also on researcherIds membership. That lenient variant is described, but no exhaustive document list is produced for it.
4. bq-v1-12 is excluded rather than labelled from other questions' resolutions of the same names.
5. bq-v1-09 (negative answer: no edge) is labelled with both researchers and flagged `negativeAnswer`.
6. The topic works of topic questions are not labelled, because the expected answer gives only their count.
7. The store reads are limited to what maps a label to stored documents and gives names for the sheet: graph nodes, semantic summaries of 2010-2014 and 2015-2026, paper abstracts, and the load and run manifests (18 files, all in the freeze list).
8. The freeze list's own hash is not recorded, because the list grows on Monday. Each input's sha256 is recorded instead.
9. retrieval.json in 2026-11-24-25k is the dataset fetch record written by datasets/scripts/fetch_samples.py `record()` (keys crossref, dblp, dblp-dtd, openalex, with sha256, counts and filters). It is not a retrieval output and is not read by the generator.
10. Inputs not read, by me or by the code: any retrieval or vector-search result, phase-08b and phase-09 output-benchmark.md, test reports with semantic results, target/, and Phase 15 outputs. I read only the rule definition (lines 1 to 130) of BenchmarkWorkflowSuite.scala, a test file. No src/main file was read.

RISKS:
- `sbt check` was not run. The change adds only Python, JSON and Markdown files under tests/benchmark/, and nothing in build.sbt or the sbt test sources references them (only BenchmarkQuestionSetSuite names tests/benchmark, for questions_v1.py). A 45-minute full check was not worth it with the Phase 15 monitor running on 5 GB. The unit test is not part of sbt check; this is deliberate, and no sbt suite changes.
- Local ingestion subset: LocalRuntimeSettings.vectorRowsPerType keeps 8000 rows per type, so some relevant documents may not be in a local index. Which ones depends on the loader's row key, which I did not derive (it would mean reading src/main). E1 must report recall against the full list and state the subset; this caps local vector-only recall.
- Graph-only matching: which EvidenceItem field holds a component, community or edge ID is left to E1, and it must be fixed from the core contract before any result is scored.
- The vector-only ceiling is low by construction: 18 of 21 work labels, every path, edge, component and institution label have no document.
- Observation for E2, not acted on: collaboration-community document text states "Members: N", while the benchmark records community size as MISSING_EVIDENCE for the runtime.
- State left: 4 new untracked files under tests/benchmark/; nothing committed; scratchpad copies (run2.*, q-copy.json) in the session scratchpad only.

MANUAL ACTION REQUIRED: the human reviews /home/ajcreator/scholarchain-p16/tests/benchmark/relevance-labels-v1-review.md on Monday (decision points 1 to 5 on the sheet: the rules, the runner-up, the bq-v1-12 exclusion, strict windows, and the edge and path additions). Any change goes back to test-engineer as a rule change (v1 to v2), never as a hand edit of the JSON.
BLOCKED-ON OWNER: none
BLOCKED-ON EVIDENCE: none
NEXT GATE: human review of the labels (Part 2, Monday); then E1 group 3 uses them.
