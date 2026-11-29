package scholarchain.rag

import scholarchain.core.*
import scholarchain.storage.{LocalIngestion, RowSource}
import java.lang.management.ManagementFactory
import java.nio.charset.StandardCharsets.UTF_8
import java.nio.file.{Files, Path}
import scala.jdk.CollectionConverters.*
import scala.util.Try

/** Test-scope measurement runner, not a test (Phase 15 T5b): the heap the query service's serving
  * load needs, on a local Spark run. No AWS call, nothing written.
  *
  * It repeats, in memory, what `ServingData.load` (services/query) does with each object it reads
  * through `S3ObjectStore.getText`: the JDK client's `BodyHandlers.ofString` body (bytes, then a
  * String), `getBytes` of that body, a second String from those bytes, then strict JSON-lines
  * decoding of the whole file, for the Researcher, Topic and Institution graph nodes and every
  * window's researcher-metrics partition; then rag's `InMemoryDirectory` and
  * `InMemoryMetricRanking`, and the ranking's per-(window, metric) sort caches that queries fill.
  * `copies` > 1 emulates a larger snapshot: each part file is read as `copies` concatenated copies
  * (one larger object, as Spark writes one part per partition) and every copy's IDs are made
  * distinct.
  *
  * {{{
  * java -Xmx<N> -XX:+UseSerialGC -cp <rag Test/fullClasspath> scholarchain.rag.ServingLoadProbe <absolute run manifest .json> [copies]
  * }}}
  * Prints one `PROBE ...` line per step and a final `RESULT ...` line; an OutOfMemoryError is the
  * answer "this heap is too small" (run with -XX:+ExitOnOutOfMemoryError, as the image does).
  */
object ServingLoadProbe:
  private val mem = ManagementFactory.getMemoryMXBean
  private val pools = ManagementFactory.getMemoryPoolMXBeans.asScala.toVector
    .filter(_.getType == java.lang.management.MemoryType.HEAP)
  private def mib(b: Long) = b / (1024 * 1024)
  private def used = mem.getHeapMemoryUsage.getUsed
  private def gcUsed(): Long =
    System.gc(); System.gc(); used
  private def log(step: String): Unit =
    println(
      s"PROBE step=$step heapUsedMiB=${mib(used)} maxMiB=${mib(Runtime.getRuntime.maxMemory)}"
    )

  private def bytes(p: Path, copies: Int): Array[Byte] =
    val one = Files.readAllBytes(p)
    if copies == 1 then one
    else
      val out = new Array[Byte](one.length * copies)
      (0 until copies).foreach(k => System.arraycopy(one, 0, out, k * one.length, one.length))
      out

  /** The JDK `ofString` body: its byte buffers are released once the String exists. */
  private def body(p: Path, copies: Int): String = new String(bytes(p, copies), UTF_8)

  /** `S3ObjectStore.get` (`r.body.getBytes`) then `ObjectStore.getText` (`new String`). */
  private def getText(p: Path, copies: Int): String =
    val b = body(p, copies)
    new String(b.getBytes(UTF_8), UTF_8)

  private def files(dir: Path): Vector[Path] =
    Files
      .list(dir)
      .iterator
      .asScala
      .toVector
      .filter(f => f.toString.endsWith(".json") || f.toString.endsWith(".jsonl"))
      .sorted

  private def rows[A: upickle.default.ReadWriter](
      dir: Path,
      validate: A => Validate.Errors,
      extra: Set[String],
      copies: Int
  ): Vector[(A, Int)] =
    files(dir).flatMap { f =>
      val text = getText(f, copies)
      val perCopy = text.linesIterator.count(_.trim.nonEmpty) / copies
      val decoded = RowSource.jsonLines[A](text.linesIterator, validate, extra).rows.toVector
      decoded.collectFirst { case Left(e) => e }.foreach(e => sys.error(s"$f: ${e.take(200)}"))
      val out = decoded.collect { case Right(a) => a }.zipWithIndex.map((a, i) => (a, i / perCopy))
      log(s"read:${dir.getFileName}/${f.getFileName.toString.take(10)}:rows=${out.size}")
      out
    }

  private def suffix(id: String, k: Int) = if k == 0 then id else s"$id~$k"

  def main(args: Array[String]): Unit =
    val manifest = Path.of(args(0))
    val copies = args.lift(1).flatMap(_.toIntOption).getOrElse(1)
    require(manifest.isAbsolute && copies >= 1, "usage: <absolute run manifest .json> [copies]")
    val cfg = LocalIngestion.localConfig().fold(sys.error, identity)
    val runId = manifest.getFileName.toString.stripSuffix(".json")
    val m = ujson.read(Files.readString(manifest, UTF_8))
    val folder = manifest.toAbsolutePath.getParent.getParent
      .resolve(s"spark/snapshot=${m("snapshot").str}/run_id=$runId")
    def extra(manifestFile: String, entry: ujson.Value => ujson.Value): Set[String] =
      val j = ujson.read(Files.readString(folder.resolve(s"load-manifests/$manifestFile"), UTF_8))
      Try(entry(j)("jsonLines")("extraFields").arr.map(_.str).toSet).getOrElse(Set.empty)
    val nodeExtra = extra("neptune.json", _("nodes"))
    val metricExtra = extra("dynamodb.json", _("tables")(0)("source"))
    val baseline = gcUsed()
    log("start")
    // The decoded rows are unreachable once load returns, as after ServingData.load.
    val (directory, ranking, counts) = load(cfg, folder, nodeExtra, metricExtra, copies)
    val loaded = gcUsed()
    log("loaded")
    for w <- cfg.graph.windows; metric <- CollaborationMetric.values do
      ranking.top(w, cfg.graph.metricVersion, metric, 50, None).fold(sys.error, identity)
    val warmed = gcUsed()
    log("ranking-caches-filled")
    val peak = pools.map(_.getPeakUsage.getUsed).sum
    println(
      s"RESULT copies=$copies researchers=${directory.size} entities=${counts._1} " +
        s"metricRows=${counts._2} baselineMiB=${mib(baseline)} retainedAfterLoadMiB=${mib(loaded - baseline)} " +
        s"retainedWithCachesMiB=${mib(warmed - baseline)} sumOfPoolPeaksMiB=${mib(peak)} " +
        s"maxHeapMiB=${mib(Runtime.getRuntime.maxMemory)}"
    )

  private def load(
      cfg: ScholarChainConfig,
      folder: Path,
      nodeExtra: Set[String],
      metricExtra: Set[String],
      copies: Int
  ): (InMemoryDirectory, InMemoryMetricRanking, (Int, Int)) =
    val nodes = Vector(GraphLabels.Researcher, GraphLabels.Topic, GraphLabels.Institution).flatMap {
      l =>
        rows[GraphNode](
          folder.resolve(s"jsonl/graph-nodes/label=$l"),
          Validate.graphNode,
          nodeExtra,
          copies
        )
    }
    val metricRows = cfg.graph.windows.map(_.label).flatMap { w =>
      rows[ResearcherMetrics](
        folder.resolve(s"jsonl/researcher-metrics/windowLabel=$w"),
        Validate.metrics,
        metricExtra,
        copies
      )
    }
    val researchers = nodes.collect {
      case (n, k) if n.label == GraphLabels.Researcher =>
        ResearcherEntry
          .fromNode(n)
          .fold(sys.error, e => e.copy(researcherId = suffix(e.researcherId, k)))
    }
    val named = nodes.collect {
      case (n, k) if n.label != GraphLabels.Researcher =>
        NamedEntity(suffix(n.nodeId, k), n.label, n.properties.getOrElse("name", ""))
    }
    val directory = new InMemoryDirectory(researchers, named)
    val ranking = new InMemoryMetricRanking(
      metricRows.map((r, k) =>
        if k == 0 then r else r.copy(researcherId = suffix(r.researcherId, k))
      )
    )
    (directory, ranking, (named.size, metricRows.size))
