package scholarchain.rag

import scholarchain.core.*
import scholarchain.core.VerificationStatus.*
import scholarchain.storage.*
import RagWorld.*

/** retrieval-mode-v1 (Phase 15 T5b): FUSED is the unchanged default, GRAPH_ONLY reads no vector
  * index and embeds nothing, VECTOR_ONLY reads no metric or graph store beyond identity resolution
  * and never answers a structural question from vector similarity.
  */
class RetrievalModeSuite extends munit.FunSuite:
  private val w = RagWorld.default

  /** An embedder that counts its calls, so "no query embedding" is observed, not assumed. */
  final class CountingEmbedder extends Embedder:
    private val inner = new HashingEmbedder(w.cfg.vectors.dimension)
    @volatile var calls = 0
    def modelId: String = inner.modelId
    def dimension: Int = inner.dimension
    def embed(text: String): Either[RemoteError, Vector[Float]] =
      calls += 1
      inner.embed(text)

  private def fresh()
      : (EvidencePipeline, CountingEmbedder, RuntimeStores, SemanticContextRetriever) =
    val (s, _) = w.stores()
    val emb = new CountingEmbedder
    val loaded = SmokeFixture.load(w.summaries, w.abstracts)
    val r = loaded.retriever(embedder = emb)
    (new EvidencePipeline(w.ctx, s, r), emb, s, r)

  private def req(q: String, mode: Option[RetrievalMode], c: Constraints = Constraints()) =
    AnalysisRequest(
      q,
      c,
      retrieval = mode.fold(RetrievalOptions())(m => RetrievalOptions(mode = m))
    )

  private def run(q: String, mode: Option[RetrievalMode], c: Constraints = Constraints()) =
    val (p, emb, _, _) = fresh()
    val r = p.run("qry-mode-1", req(q, mode, c)).fold(e => fail(e.describe), identity)
    (r, emb.calls)

  private val RankingQ =
    "Which researchers have the most distinct coauthors since 2015, and which of them are the strongest bridges between communities?"
  private val CoauthorQ = "Who are the coauthors of Alice Arden since 2015?"
  private val Questions = Vector(
    RankingQ,
    CoauthorQ,
    "What is the shortest coauthorship path between Alice Arden and Dan Dorsey since 2015?",
    "Which researchers have the most distinct coauthors in quantum error correction since 2015?",
    "Who are the coauthors of Wei Wang since 2015?",
    """What are the collaboration metrics of "Alice Arden" since 2015?"""
  )

  /** A stage result without wall-clock times. */
  private def stable(r: EvidenceStageResult) =
    r.copy(
      graphCalls = r.graphCalls.map(_.copy(millis = 0)),
      stages = r.stages.map(_.copy(millis = 0))
    )

  test("the request JSON: mode is optional, FUSED by default, and only the three names parse") {
    val d = upickle.default.read[RetrievalOptions]("""{"limit": 5}""")
    assertEquals(d.mode, RetrievalMode.FUSED)
    assertEquals(d.limit, 5)
    assertEquals(
      upickle.default.read[RetrievalOptions]("""{"mode": "VECTOR_ONLY"}""").mode,
      RetrievalMode.VECTOR_ONLY
    )
    assertEquals(
      upickle.default.read[RetrievalOptions]("""{"mode": "GRAPH_ONLY"}""").mode,
      RetrievalMode.GRAPH_ONLY
    )
    assert(
      scala.util.Try(upickle.default.read[RetrievalOptions]("""{"mode": "MATCH (n)"}""")).isFailure
    )
    assertEquals(
      RetrievalMode.values.toVector.map(_.toString),
      Vector("FUSED", "GRAPH_ONLY", "VECTOR_ONLY")
    )
    assertEquals(AnalysisRequest("q").retrieval.mode, RetrievalMode.FUSED)
  }

  test("FUSED: an explicit FUSED request equals the default request stage for stage") {
    Questions.foreach { q =>
      val (d, dCalls) = run(q, None)
      val (f, fCalls) = run(q, Some(RetrievalMode.FUSED))
      assertEquals(stable(f), stable(d), q)
      assertEquals(fCalls, dCalls, q)
      assertEquals(d.retrievalMode, RetrievalMode.FUSED)
      assert(!d.notes.exists(_.startsWith("retrieval mode")), d.notes.toString)
      assert(!d.stages.exists(_.status == "skipped"), d.stages.toString)
    }
    val (rank, calls) = run(RankingQ, None)
    assert(rank.bundle.deterministic.nonEmpty && rank.bundle.semantic.nonEmpty)
    assertEquals(calls, 1, "FUSED embeds the question once")
  }

  test("GRAPH_ONLY: the same graph and metric evidence, no semantic context, no embedding call") {
    Vector(RankingQ, CoauthorQ).foreach { q =>
      val (f, _) = run(q, None)
      val (g, calls) = run(q, Some(RetrievalMode.GRAPH_ONLY))
      assertEquals(calls, 0, s"no query embedding: $q")
      assertEquals(g.bundle.semantic, Vector.empty)
      assertEquals(g.bundle.deterministic, f.bundle.deterministic, q)
      assertEquals(g.bundle.identity, f.bundle.identity, q)
      assertEquals(g.abstention, f.abstention, q)
      assertEquals(g.graphCalls.map(_.templateId), f.graphCalls.map(_.templateId), q)
      assertEquals(g.retrievalMode, RetrievalMode.GRAPH_ONLY)
      assert(
        g.notes.contains(EvidencePipeline.ModeNotes(RetrievalMode.GRAPH_ONLY)),
        g.notes.toString
      )
      assert(
        !g.notes.contains(EvidencePipeline.SemanticUnavailableNote),
        "skipped is not a failure"
      )
      assertEquals(g.stages.find(_.stage == "semantic").map(_.status), Some("skipped"))
    }
  }

  test(
    "VECTOR_ONLY: a structural question abstains; its vector context is kept, no store is read"
  ) {
    val (v, calls) = run(RankingQ, Some(RetrievalMode.VECTOR_ONLY))
    assertEquals(v.abstention, Some(EvidencePipeline.VectorOnlyAbstention))
    assertEquals(v.bundle.deterministic, Vector.empty)
    assertEquals(v.named ++ v.ranked, Vector.empty)
    assert(v.bundle.semantic.nonEmpty, "the retrieved context stays in the bundle for capture")
    assert(v.bundle.semantic.forall(e => GraphValuePolicy.Descriptive(e.evidenceType)))
    assertEquals(calls, 1)
    assertEquals(v.graphCalls, Vector.empty, "no name, so not even the resolver queries the graph")
    Vector("metrics", "ranking", "bridges", "temporal", "coauthors", "paths", "communities")
      .foreach(s => assertEquals(v.stages.find(_.stage == s).map(_.status), Some("skipped"), s))
    assert(v.notes.contains(EvidencePipeline.ModeNotes(RetrievalMode.VECTOR_ONLY)))
    // a named researcher: only identity resolution touches the graph; no metrics-row note
    val (c, _) = run(CoauthorQ, Some(RetrievalMode.VECTOR_ONLY))
    assertEquals(c.abstention, Some(EvidencePipeline.VectorOnlyAbstention))
    assertEquals(c.resolutions.flatMap(_.researcherId), Vector(Alice))
    assertEquals(c.graphCalls.map(_.stage).toSet, Set("resolve"))
    assert(c.bundle.semantic.exists(_.researcherIds.contains(Alice)), c.bundle.semantic.toString)
    assert(!c.notes.exists(_.contains("no metrics row")), c.notes.toString)
  }

  test("VECTOR_ONLY: an ambiguous name still abstains with every candidate") {
    val (a, _) =
      run("Who are the coauthors of Wei Wang since 2015?", Some(RetrievalMode.VECTOR_ONLY))
    assert(
      a.abstention.exists(x => x.contains("ambiguous") && x.contains(Wei1) && x.contains(Wei2))
    )
    assertEquals(a.bundle.identity.flatMap(_.researcherIds).toSet, Set(Wei1, Wei2))
    assert(a.notes.contains(EvidencePipeline.ModeNotes(RetrievalMode.VECTOR_ONLY)))
  }

  test("VECTOR_ONLY: a topic phrase targets the topic index through the directory, not the graph") {
    val (t, _) = run(
      "Which researchers have the most distinct coauthors in quantum error correction since 2015?",
      Some(RetrievalMode.VECTOR_ONLY)
    )
    assertEquals(t.graphCalls, Vector.empty)
    assert(
      t.bundle.semantic.exists(_.values.get("entityId").contains(SmokeFixture.QuantumTopic)),
      t.bundle.semantic.map(_.values.get("entityId")).toString
    )
  }

  test("VECTOR_ONLY workflow: descriptive claims only, never VERIFIED; a model count is removed") {
    val (_, _, s, r) = fresh()
    val q = """Tell me about "Alice Arden" since 2015."""
    val det = new CollaborationWorkflow(w.ctx, s, r, DeterministicSynthesizer, new InMemoryAuditLog)
      .run("qry-mode-desc", req(q, Some(RetrievalMode.VECTOR_ONLY)))
      .fold(e => fail(e.describe), identity)
    assertEquals(det.evidence.plan.operations, Vector(QueryOperation.SEMANTIC_EXPLANATION))
    assertEquals(det.evidence.abstention, None)
    assert(!det.answer.abstained, det.answer.toString)
    assert(det.answer.claims.nonEmpty)
    assert(
      det.answer.claims.forall(_.verificationStatus == PARTIALLY_SUPPORTED),
      det.answer.toString
    )
    assertEquals(det.answer.researchers, Vector.empty)
    assert(det.answer.summary.contains("retrieval mode VECTOR_ONLY"), det.answer.summary)
    // a model that reads a count out of retrieved text: the figure is not VERIFIED and is removed
    val sem = det.evidence.bundle.semantic.find(_.researcherIds.contains(Alice)).get.evidenceId
    val reply = ujson
      .Obj(
        "schemaVersion" -> "answer-synthesis-v2",
        "summary" -> "Alice Arden works on quantum error correction.",
        "abstain" -> false,
        "abstentionReason" -> ujson.Null,
        "claims" -> ujson.Arr(
          ujson.Obj(
            "claimId" -> "claim-1",
            "text" -> "Alice Arden has {figure-1} distinct coauthors.",
            "evidenceIds" -> ujson.Arr(sem),
            "uncertainty" -> ujson.Null,
            "figures" -> ujson.read(
              upickle.default
                .write(Vector(ClaimFigure(Alice, "distinctCoauthorCount", "41", Vector(sem))))
            )
          )
        )
      )
      .render()
    val prompt = SmokeAnswerSuite.prompt
    val llm = ScriptedLlm.replies(reply)
    val m = new CollaborationWorkflow(
      w.ctx,
      s,
      r,
      new LlmSynthesizer(llm, prompt, w.cfg),
      new InMemoryAuditLog
    ).run("qry-mode-llm", req(q, Some(RetrievalMode.VECTOR_ONLY)))
      .fold(e => fail(e.describe), identity)
    assert(!m.answer.claims.exists(_.verificationStatus == VERIFIED), m.answer.toString)
    assert(!m.answer.claims.exists(_.text.contains("41")), m.answer.toString)
    assert(m.audit.removedClaims.nonEmpty)
    // a structural question in VECTOR_ONLY never reaches the model
    val none = ScriptedLlm.replies()
    val st = new CollaborationWorkflow(
      w.ctx,
      s,
      r,
      new LlmSynthesizer(none, prompt, w.cfg),
      new InMemoryAuditLog
    ).run("qry-mode-st", req(RankingQ, Some(RetrievalMode.VECTOR_ONLY)))
      .fold(e => fail(e.describe), identity)
    assert(st.answer.abstained)
    assertEquals(st.answer.abstentionReason, Some(EvidencePipeline.VectorOnlyAbstention))
    assertEquals(none.prompts, Vector.empty)
  }
