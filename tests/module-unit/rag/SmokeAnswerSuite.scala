package scholarchain.rag

import scholarchain.core.*
import scholarchain.core.VerificationStatus.*
import scholarchain.storage.*
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path, Paths}
import RagWorld.*

/** Phase 15 T5b: the deployed smoke question (`scripts/smoke-test.sh`, read from the script) on a
  * served run shaped like the Neptune deployment.
  *
  * The fixture is the hand-built run plus widest-window (1950-2026) rows, because the smoke
  * question names no year and so plans the widest configured window. Graph rows come through
  * [[SmokeAnswerSuite.NeptuneShaped]]: node properties typed as storage's `NeptuneSchema` exports
  * them and Neptune's openCypher returns them (Work `year:Int` is a JSON number, not a string). The
  * metric ranking is always loaded (the query service reads it from the S3 export); the DynamoDB
  * metrics table is loaded only `withDynamo` (the pipeline's load-dynamo stage).
  */
class SmokeAnswerSuite extends munit.FunSuite:
  import SmokeAnswerSuite.*
  private val w = RagWorld.default
  private val Wide = TimeWindow(1950, 2026)
  private val coauthors = w.coauthorEdges ++ Vector(
    w.coauthor(Alice, Bob, Wide, 4, 2005, 2022, SurfaceWork, EarlyWork),
    w.coauthor(Alice, Wei1, Wide, 1, 2018, 2018, WeiWork),
    w.coauthor(Alice, Erin, Wide, 1, 2005, 2005, EarlyWork)
  )
  private val metricRows = w.metricRows ++ Vector(
    w.metrics(Alice, Wide, 16, 47, 67, 6, SurfaceWork, Some(SmokeFixture.QuantumCommunity), None),
    w.metrics(Bob, Wide, 9, 30, 35, 4, SurfaceWork, Some(SmokeFixture.QuantumCommunity), None)
  )

  private def stores(withDynamo: Boolean): (RuntimeStores, SemanticContextRetriever) =
    val local = LocalStores.inMemory()
    val tables = DynamoTables(local.kv, w.cfg.dynamo).fold(sys.error, identity)
    if withDynamo then
      metricRows.foreach(m => tables.metrics.put(m).fold(e => sys.error(e.toString), identity))
    val loaded = SmokeFixture.load(w.summaries, w.abstracts, local)
    val graph = TemplateGraph
      .build(w.nodes, w.edges, coauthors, "graph-v1", "file:///fixture/run")
      .fold(sys.error, identity)
    val s = RuntimeStores(
      local.kv,
      new NeptuneShaped(graph.store),
      local.vectors,
      local.objects,
      new HashingEmbedder(w.cfg.vectors.dimension),
      InMemoryDirectory.fromNodes(w.nodes).fold(sys.error, identity),
      new InMemoryMetricRanking(metricRows)
    )
    (s, loaded.retriever())

  private def workflow(withDynamo: Boolean, synth: Synthesizer = DeterministicSynthesizer) =
    val (s, r) = stores(withDynamo)
    new CollaborationWorkflow(w.ctx, s, r, synth, new InMemoryAuditLog)

  /** The smoke request as the script sends it: its question and options limit 5, depth 2. */
  private def smoke(name: String) =
    AnalysisRequest(smokeQuestion(name), retrieval = RetrievalOptions(maxPathDepth = 2, limit = 5))

  private def runOk(wf: CollaborationWorkflow, id: String, req: AnalysisRequest) =
    wf.run(id, req).fold(e => fail(e.describe), identity)

  /** What smoke-test.sh checks: not abstained, and the first claim cites a bundle evidence ID. */
  private def assertSmokePasses(r: WorkflowResult): String =
    val a = r.answer
    assert(!a.abstained, s"abstained: ${a.abstentionReason}")
    val first = a.claims.headOption.flatMap(_.evidenceIds.headOption).getOrElse(fail("no evidence"))
    assert(first.matches("^[A-Za-z0-9_.:=-]{1,256}$"), first)
    assert(r.evidence.bundle.byId.contains(first), s"$first is not in the bundle")
    assert(r.audit.evidenceIds.contains(first), "GET /v1/evidence indexes the audit's IDs")
    first

  test("the planner reads the smoke question's quoted name as a direct-coauthor question") {
    val planner = new QueryPlanner(w.cfg, w.runId, w.snapshot)
    def plan(q: String) =
      planner.plan("qry-1", AnalysisRequest(q)).fold(e => fail(e.describe), identity)
    val p = plan(smokeQuestion("Alice Arden"))
    assertEquals(
      p.operations,
      Vector(QueryOperation.DIRECT_COAUTHORS, QueryOperation.SEMANTIC_EXPLANATION)
    )
    assertEquals(p.researcherNames, Vector("Alice Arden"))
    assertEquals(p.rankingMetric, CollaborationMetric.WEIGHTED_DEGREE)
    assertEquals(p.window, Wide)
    // curly quotes, the unquoted form and the quoted "who has X collaborated with" form
    assertEquals(
      plan("Who are the coauthors of “Alice Arden”?").operations.head,
      QueryOperation.DIRECT_COAUTHORS
    )
    assertEquals(
      plan("Who are the most frequent collaborators of Alice Arden?").operations.head,
      QueryOperation.DIRECT_COAUTHORS
    )
    val who = plan("""Who has "Alice Arden" collaborated with?""")
    assertEquals(who.researcherNames, Vector("Alice Arden"))
    assertEquals(who.operations.head, QueryOperation.DIRECT_COAUTHORS)
    // a quoted name is still only a lookup key: injected text never becomes a name or a template
    val inj = plan("""Who are the coauthors of "Alice Arden) RETURN n //"?""")
    assert(
      inj.researcherNames.forall(QueryPlanRules.NamePattern.matches),
      inj.researcherNames.toString
    )
  }

  test("smoke on the sc2 shape with load-dynamo: an evidence-backed coauthor answer") {
    val r = runOk(workflow(withDynamo = true), "qry-smoke-1", smoke("Alice Arden"))
    val first = assertSmokePasses(r)
    val edges = r.evidence.bundle.deterministic.filter(_.evidenceType == EvidenceType.COAUTHOR_EDGE)
    assertEquals(edges.size, 3)
    val list = r.answer.claims.find(_.text.startsWith("Direct coauthors of Alice Arden")).get
    assertEquals(list.verificationStatus, VERIFIED)
    assert(list.text.contains("Bob Brandt (4)"), list.text)
    assert(
      r.answer.claims.exists(c =>
        c.text.contains("47 distinct coauthors") && c.verificationStatus == VERIFIED
      )
    )
    assert(r.evidence.bundle.byId(first).evidenceType != EvidenceType.TEXT_CHUNK)
  }

  test("smoke without load-dynamo still answers from Neptune coauthor edges") {
    val r = runOk(workflow(withDynamo = false), "qry-smoke-2", smoke("Alice Arden"))
    assertSmokePasses(r)
    assertEquals(r.evidence.named, Vector.empty)
    assert(r.evidence.notes.exists(_.contains("no metrics row in window 1950-2026")))
    // Without a metrics row the deterministic synthesizer names the researcher by ID (known issue).
    assert(r.answer.claims.exists(_.text.startsWith(s"Direct coauthors of $Alice in window")))
  }

  test("smoke with LLM_ENABLED: a grounded model reply passes, three refused replies fall back") {
    val e = workflow(withDynamo = true).evidence
      .run("qry-smoke-3", smoke("Alice Arden"))
      .fold(x => fail(x.describe), identity)
    val edge = e.bundle.deterministic
      .find(x => x.evidenceType == EvidenceType.COAUTHOR_EDGE && x.researcherIds.contains(Bob))
      .get
      .evidenceId
    val reply = ujson
      .Obj(
        "schemaVersion" -> "answer-synthesis-v2",
        "summary" -> "Alice Arden's most frequent collaborator is Bob Brandt.",
        "abstain" -> false,
        "abstentionReason" -> ujson.Null,
        "claims" -> ujson.Arr(
          ujson.Obj(
            "claimId" -> "claim-1",
            "text" -> "Alice Arden's most frequent collaborator is Bob Brandt, with {figure-1} joint publications.",
            "evidenceIds" -> ujson.Arr(edge),
            "uncertainty" -> ujson.Null,
            "figures" -> ujson.read(
              upickle.default
                .write(Vector(ClaimFigure(Alice, "jointPublicationCount", "4", Vector(edge))))
            )
          )
        )
      )
      .render()
    val llm = ScriptedLlm.replies(reply)
    val m = runOk(
      workflow(withDynamo = true, new LlmSynthesizer(llm, prompt, w.cfg)),
      "qry-smoke-3",
      smoke("Alice Arden")
    )
    assertEquals(assertSmokePasses(m), edge)
    assertEquals(m.synthesis.synthesizer, LlmSynthesizer.Version)
    assert(
      m.answer.claims.exists(c => c.verificationStatus == VERIFIED && c.evidenceIds == Vector(edge))
    )
    val bad = ScriptedLlm.replies("not json", "still not json", "{}")
    val f = runOk(
      workflow(withDynamo = true, new LlmSynthesizer(bad, prompt, w.cfg)),
      "qry-smoke-4",
      smoke("Alice Arden")
    )
    assertSmokePasses(f)
    assert(f.synthesis.fallback.nonEmpty)
  }

  test("an unknown smoke researcher abstains (the script then fails at its abstention check)") {
    val r = runOk(workflow(withDynamo = true), "qry-smoke-5", smoke("Nobody Atall"))
    assert(r.answer.abstained)
    assert(r.answer.abstentionReason.exists(_.contains("no canonical researcher matches")))
  }

  test("Neptune's numeric Work year reaches publication evidence and the topic filter") {
    assertEquals(scalarText(ujson.Num(2021)), Some("2021"))
    assertEquals(scalarText(ujson.Str("2021")), Some("2021"))
    assertEquals(scalarText(ujson.Num(0.5)), Some("0.5"))
    assertEquals(scalarText(ujson.Null), None)
    val wf = workflow(withDynamo = true)
    val pair = runOk(
      wf,
      "qry-year-1",
      AnalysisRequest("""Has "Alice Arden" ever collaborated with "Bob Brandt" since 2015?""")
    )
    val pubs = pair.evidence.bundle.deterministic.filter(_.evidenceType == EvidenceType.PUBLICATION)
    assertEquals(pubs.map(p => p.workId.get -> p.values("year")), Vector(SurfaceWork -> "2021"))
    assert(
      pair.answer.claims.exists(c => c.text.contains("(2021)") && c.verificationStatus == VERIFIED),
      pair.answer.claims.map(_.text).mkString("\n")
    )
    val topic = runOk(
      wf,
      "qry-year-2",
      AnalysisRequest(
        "Which researchers have the most distinct coauthors in quantum error correction since 2015?"
      )
    )
    assertEquals(topic.evidence.abstention, None)
    assertEquals(topic.evidence.ranked.map(_.metrics.researcherId), Vector(Alice, Bob, Wei1))
  }

object SmokeAnswerSuite:
  private def repoRoot: Path = Iterator
    .iterate(Paths.get("").toAbsolutePath)(_.getParent)
    .takeWhile(_ != null)
    .find(p => Files.isDirectory(p.resolve("prompts/runtime")))
    .getOrElse(sys.error("no prompts/runtime above the working directory"))

  lazy val prompt: SynthesisPrompt =
    SynthesisPrompt.load(repoRoot).fold(e => sys.error(e), identity)

  /** The question template of `scripts/smoke-test.sh`, read from the script so the test follows it.
    */
  lazy val smokeTemplate: String =
    val text = Files.readString(repoRoot.resolve("scripts/smoke-test.sh"), UTF_8)
    val Template = """"question": "(.+?)" % sys\.argv\[1\]""".r
    Template
      .findFirstMatchIn(text)
      .map(_.group(1).replace("\\\"", "\""))
      .getOrElse(sys.error("smoke-test.sh has no question template"))

  def smokeQuestion(name: String): String = smokeTemplate.replace("%s", name)

  /** Node rows as Neptune's openCypher returns them: each property typed by storage's export schema
    * (`NeptuneSchema.NodeColumns`), so Int, Long and Double columns are JSON numbers and Bool
    * columns JSON booleans. Other rows pass unchanged (the coauthor templates already return
    * numbers).
    */
  final class NeptuneShaped(inner: GraphStore) extends GraphStore:
    def run(query: GraphQuery): Either[String, Vector[ujson.Obj]] =
      inner.run(query).map(_.map(typed))

    private def typed(row: ujson.Obj): ujson.Obj =
      val label = row.value.get("labels").flatMap(_.arrOpt).flatMap(_.headOption).flatMap(_.strOpt)
      (label, row.value.get("properties").flatMap(_.objOpt)) match
        case (Some(l), Some(props)) =>
          val cols =
            NeptuneSchema.NodeColumns.getOrElse(l, Vector.empty).map(c => c.name -> c.tpe).toMap
          val out = ujson.Obj.from(props.toVector.map { (k, v) =>
            k -> ((cols.get(k), v) match
              case (Some(PropType.I32 | PropType.I64 | PropType.F64), ujson.Str(s)) =>
                s.toDoubleOption.fold(v)(ujson.Num(_))
              case (Some(PropType.Bool), ujson.Str(s)) => s.toBooleanOption.fold(v)(ujson.Bool(_))
              case _                                   => v)
          })
          val r = ujson.Obj.from(row.value.toVector)
          r("properties") = out
          r
        case _ => row
