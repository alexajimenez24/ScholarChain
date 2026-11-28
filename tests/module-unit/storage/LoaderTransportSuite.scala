package scholarchain.storage

import scholarchain.core.*
import scholarchain.core.aws.*
import java.net.{InetAddress, InetSocketAddress, Proxy, ServerSocket, Socket, URI}
import java.nio.charset.StandardCharsets.UTF_8
import java.time.Duration
import scala.collection.mutable

object LoaderFx:
  // Synthetic values only.
  val KeyId = "ASIASYNTHETIC0000TEST"
  val SecretKey = "synthetic-secret-key-value"
  val Token = "synthetic-session-token-value"
  val Signature = "0f" * 32
  val Authorization =
    s"AWS4-HMAC-SHA256 Credential=$KeyId/x, SignedHeaders=host, Signature=$Signature"
  val Leaks = Vector(KeyId, SecretKey, Token, Signature, "synthetic-body-secret")
  val LoadId = "abcdef12-3456"
  val policy: NeptuneLoaderConfig = CliFx.cfg.neptuneLoader

  def request(method: String = "POST", url: String = "https://db.test.invalid:8182/loader") =
    HttpRequest(
      method,
      url,
      Map("authorization" -> Authorization, "x-amz-security-token" -> Token),
      "synthetic-body-secret".getBytes(UTF_8),
      Duration.ofSeconds(30)
    )

  def failure(delivery: Delivery, error: Throwable, method: String = "POST"): TransportFailure =
    TransportFailure(
      method,
      "https",
      "db.test.invalid:8182",
      20001L,
      TransportCause.chain(error, Vector(Token, Signature, SecretKey)),
      delivery
    )

  val notSent: TransportFailure = failure(
    Delivery.NotSent,
    new java.net.http.HttpConnectTimeoutException("HTTP connect timed out")
      .initCause(new java.net.ConnectException("HTTP connect timed out"))
  )
  val maybeSent: TransportFailure =
    failure(Delivery.MaybeSent, new java.net.http.HttpTimeoutException("request timed out"))

  def ok(body: String): Either[TransportFailure, HttpResponse] =
    Right(HttpResponse(200, body, Map.empty))
  def started = ok(s"""{"payload":{"loadId":"$LoadId"}}""")
  def state(s: String) = ok(s"""{"payload":{"overallStatus":{"status":"$s"}}}""")

  /** Answers in order; the last answer repeats. */
  final class Scripted(replies: Either[TransportFailure, HttpResponse]*)
      extends DetailedHttpTransport:
    val requests = mutable.ArrayBuffer.empty[HttpRequest]
    def attempt(r: HttpRequest): Either[TransportFailure, HttpResponse] =
      requests += r
      replies(math.min(requests.size - 1, replies.size - 1))

  final class Rig(
      replies: Seq[Either[TransportFailure, HttpResponse]],
      config: NeptuneLoaderConfig = policy,
      probeBody: () => Unit = () => ()
  ):
    val inner = new Scripted(replies*)
    val logs = mutable.ArrayBuffer.empty[String]
    val sleeps = mutable.ArrayBuffer.empty[Long]
    val probes = mutable.ArrayBuffer.empty[(String, String, Int)]
    val transport = new LoaderTransport(
      inner,
      config,
      logs += _,
      (s, h, p) =>
        probes += ((s, h, p))
        probeBody()
        Vector(ProbeCheck("dns", ProbeOutcome.Ok, 1, "addresses=1"))
      ,
      sleeps += _,
      () => 0L
    )
    def text = logs.mkString("\n")

  /** A network where each call succeeds unless replaced. */
  class FakeNet extends ProbeNetwork:
    val targets = mutable.ArrayBuffer.empty[String]
    def resolve(host: String): Vector[InetAddress] =
      targets += s"dns $host"
      Vector(InetAddress.getByAddress(host, Array[Byte](10, 0, 0, 7)))
    def connect(socket: Socket, address: InetSocketAddress, timeoutMs: Int): Unit =
      targets += s"tcp ${address.getAddress.getHostAddress}:${address.getPort}"
    def handshake(socket: Socket, host: String, port: Int, timeoutMs: Int): String =
      targets += s"tls $host:$port"
      "protocol=TLSv1.3"
    def proxies(uri: URI): Vector[Proxy] =
      targets += s"proxy ${uri.getHost}:${uri.getPort}"
      Vector(Proxy.NO_PROXY)

class LoaderTransportSuite extends munit.FunSuite:
  import LoaderFx.*

  private def assertNoLeak(text: String): Unit =
    Leaks.foreach(s => assert(!text.contains(s), s"$s in:\n$text"))

  test("the loader policy is 20 s connect timeout, 3 attempts, 1 s backoff") {
    assertEquals(policy, NeptuneLoaderConfig(20000, 3, 1000))
  }

  test("a not-sent failure is retried and attempt 2 succeeds, with the same signed request") {
    val r = new Rig(Seq(Left(notSent), started))
    assertEquals(r.transport.execute(request()).map(_.status), Right(200))
    assertEquals((r.inner.requests.size, r.sleeps.toVector), (2, Vector(1000L)))
    assert(r.inner.requests.forall(_ eq r.inner.requests.head))
    assertEquals(r.probes.size, 0, "no probe when the request succeeds")
    assert(r.text.contains("attempt 1/3 failed") && r.text.contains("attempt 2/3 -> HTTP 200"))
  }

  test("exhausted retries: 3 attempts, backoff 1 s then 2 s, one probe, full chain kept") {
    val r = new Rig(Seq(Left(notSent)))
    val out = r.transport.execute(request())
    assertEquals((r.inner.requests.size, r.sleeps.toVector), (3, Vector(1000L, 2000L)))
    assertEquals(r.probes.toVector, Vector(("https", "db.test.invalid", 8182)))
    (1 to 3).foreach(n => assert(r.text.contains(s"attempt $n/3 failed"), r.text))
    assert(r.text.contains("not retried: attempts exhausted"), r.text)
    val error = out.left.toOption.get
    Seq(
      "after 3 attempt(s)",
      "after 20001 ms",
      "java.net.http.HttpConnectTimeoutException: HTTP connect timed out <- java.net.ConnectException"
    ).foreach(s => assert(error.contains(s), error))
    println(r.text)
  }

  test("a MaybeSent failure is never repeated, for POST and for the idempotent GET") {
    Seq("POST", "GET").foreach { method =>
      val r = new Rig(Seq(Left(maybeSent), started))
      assert(r.transport.execute(request(method)).isLeft)
      assertEquals((r.inner.requests.size, r.sleeps.size, r.probes.size), (1, 0, 1))
      assert(r.text.contains("may have been sent"), r.text)
    }
  }

  test("a GET that was not sent is retried like a POST") {
    val r = new Rig(Seq(Left(notSent), state("LOAD_COMPLETED")))
    assert(r.transport.execute(request("GET")).isRight)
    assertEquals(r.inner.requests.size, 2)
  }

  test("no HTTP status is retried: 400, 403, 404, 429, 500 and 503 make one attempt") {
    Seq(400, 403, 404, 429, 500, 503).foreach { status =>
      val r = new Rig(Seq(Right(HttpResponse(status, "denied", Map.empty)), started))
      assertEquals(r.transport.execute(request()), Right(HttpResponse(status, "denied", Map.empty)))
      assertEquals((r.inner.requests.size, r.sleeps.size, r.probes.size), (1, 0, 0))
    }
  }

  test("no retry starts when it could outlast the signature") {
    val r = new Rig(Seq(Left(notSent)), NeptuneLoaderConfig(20000, 3, 300000))
    assert(r.transport.execute(request()).isLeft)
    assertEquals((r.inner.requests.size, r.sleeps.size), (1, 0))
    assert(r.text.contains("signature could expire"), r.text)
  }

  test("the probe runs at most once per method") {
    val r = new Rig(Seq(Left(maybeSent)))
    Seq("POST", "GET", "GET", "POST").foreach(m => r.transport.execute(request(m)))
    assertEquals(r.probes.size, 2)
    assert(r.text.contains("probe not repeated"), r.text)
  }

  test("a probe that throws does not replace the error or make the request succeed") {
    val r = new Rig(
      Seq(Left(maybeSent)),
      probeBody = () => throw new IllegalStateException(s"probe broke $Token")
    )
    val out = r.transport.execute(request())
    assert(out.left.exists(_.contains("request timed out")), out.toString)
    assert(r.text.contains("probe itself failed: java.lang.IllegalStateException"), r.text)
    assertNoLeak(r.text)
  }

  test("exception messages and error bodies are logged without credentials or signatures") {
    val noisy = failure(
      Delivery.NotSent,
      new java.io.IOException(
        s"Authorization: $Authorization",
        new RuntimeException(s"x-amz-security-token=$Token key $SecretKey sig $Signature")
      )
    )
    val r = new Rig(Seq(Left(noisy)))
    val out = r.transport.execute(request())
    assertNoLeak(r.text + out.toString)
    val echo = s"signature mismatch; $Authorization\nx-amz-security-token:$Token"
    val denied = new Rig(Seq(Right(HttpResponse(403, echo, Map.empty))))
    val reply = denied.transport.execute(request()).toOption.get
    assert(reply.body.startsWith("signature mismatch"), reply.body)
    assertNoLeak(reply.body + denied.text)
  }

class LoaderProbeSuite extends munit.FunSuite:
  import LoaderFx.*
  import ProbeOutcome.{Failed, Ok, Skipped}

  private def run(net: ProbeNetwork, limits: ProbeLimits = ProbeLimits()) =
    new LoaderProbe(net, limits).run("https", "db.test.invalid", 8182)

  private def outcomes(checks: Vector[ProbeCheck]) = checks.map(c => c.name -> c.outcome)

  test("all four checks run in order against the same host and port") {
    val net = new FakeNet
    val checks = run(net)
    assertEquals(
      outcomes(checks),
      Vector("dns" -> Ok, "tcp" -> Ok, "tls" -> Ok, "proxy" -> Ok)
    )
    assertEquals(
      net.targets.toVector,
      Vector(
        "dns db.test.invalid",
        "tcp 10.0.0.7:8182",
        "tls db.test.invalid:8182",
        "proxy db.test.invalid:8182"
      )
    )
    assert(checks.last.detail == "selected=DIRECT", checks.last.detail)
  }

  test("DNS failure: tcp and tls are skipped with the reason, proxy still runs") {
    val checks = run(new FakeNet:
      override def resolve(host: String) = throw new java.net.UnknownHostException(host))
    assertEquals(
      outcomes(checks),
      Vector("dns" -> Failed, "tcp" -> Skipped, "tls" -> Skipped, "proxy" -> Ok)
    )
    assert(checks(0).detail.contains("java.net.UnknownHostException"))
    assert(checks(1).detail.contains("dns did not resolve"), checks(1).detail)
  }

  test("TCP failure: tls is skipped, dns and proxy still report") {
    val checks = run(new FakeNet:
      override def connect(s: Socket, a: InetSocketAddress, t: Int) =
        throw new java.net.SocketTimeoutException("Connect timed out"))
    assertEquals(
      outcomes(checks),
      Vector("dns" -> Ok, "tcp" -> Failed, "tls" -> Skipped, "proxy" -> Ok)
    )
    assert(checks(1).detail.contains("Connect timed out"))
    assertEquals(checks(2).detail, "reason=no TCP connection")
  }

  test("TLS failure and proxy failure are reported separately, without their secrets") {
    val checks = run(new FakeNet:
      override def handshake(s: Socket, h: String, p: Int, t: Int) =
        throw new javax.net.ssl.SSLHandshakeException(s"bad certificate token=$Token")
      override def proxies(uri: URI) =
        throw new IllegalStateException(s"http://user:$SecretKey@proxy.invalid:3128"))
    assertEquals(
      outcomes(checks),
      Vector("dns" -> Ok, "tcp" -> Ok, "tls" -> Failed, "proxy" -> Failed)
    )
    assert(checks(2).detail.contains("SSLHandshakeException: bad certificate"))
    assertEquals(checks(3).detail, "java.lang.IllegalStateException")
    Leaks.foreach(s => assert(!checks.mkString.contains(s), checks.mkString))
  }

  test("a selected proxy is named by type only") {
    val checks = run(new FakeNet:
      override def proxies(uri: URI) = Vector(
        new Proxy(Proxy.Type.HTTP, InetSocketAddress.createUnresolved("proxy.invalid", 3128))
      ))
    assertEquals(checks.last.detail, "selected=HTTP")
  }

  test("a check that hangs ends at its limit") {
    val checks = run(
      new FakeNet:
        override def resolve(host: String) =
          new java.util.concurrent.CountDownLatch(1).await()
          Vector.empty
      ,
      ProbeLimits(100, 100, 100, 100)
    )
    assertEquals(checks.head.outcome, Failed)
    assertEquals(checks.head.detail, "no result within 100 ms")
    assertEquals(ProbeLimits().totalMs, 37000)
  }

  private val loopback = InetAddress.getByAddress(Array[Byte](127, 0, 0, 1))

  /** The JDK network, with the name resolved to loopback without a lookup. */
  private object Loopback extends ProbeNetwork:
    def resolve(host: String) = Vector(loopback)
    def connect(s: Socket, a: InetSocketAddress, t: Int) = JdkProbeNetwork.connect(s, a, t)
    def handshake(s: Socket, h: String, p: Int, t: Int) = JdkProbeNetwork.handshake(s, h, p, t)
    def proxies(uri: URI) = JdkProbeNetwork.proxies(uri)

  test("real sockets: a silent server is tcp ok and tls failed; a closed port is tcp failed") {
    val server = new ServerSocket(0, 5, loopback) // accepts in the backlog, never answers
    val port = server.getLocalPort
    val probe = new LoaderProbe(Loopback, ProbeLimits(1000, 1000, 300, 1000))
    try
      val stall = probe.run("https", "localhost", port)
      assertEquals(outcomes(stall).take(3), Vector("dns" -> Ok, "tcp" -> Ok, "tls" -> Failed))
      assert(stall(2).detail.toLowerCase.contains("timed out"), stall(2).detail)
      assert(stall(2).elapsedMs >= 250, stall(2).toString)
    finally server.close()
    val closed = probe.run("https", "localhost", port)
    assertEquals(outcomes(closed).take(3), Vector("dns" -> Ok, "tcp" -> Failed, "tls" -> Skipped))
  }

class LoaderCliSuite extends munit.FunSuite:
  import CliFx.{cfg, env}
  import LoaderFx.*

  /** The real [[AwsPipelineDeps]] loader wiring over a scripted connection. */
  private final class Wired(replies: Either[TransportFailure, HttpResponse]*):
    val inner = new Scripted(replies*)
    var connectTimeout: Option[Duration] = None
    val sleeps = mutable.ArrayBuffer.empty[Long]
    var slept = 0L
    var clock = 0L
    var readMillis = 0L
    private val otherCalls: HttpTransport = _ => fail("the loader used the shared transport")
    private val aws = new AwsPipelineDeps(
      cfg,
      Map("AWS_ACCESS_KEY_ID" -> KeyId, ("AWS_" + "SECRET_ACCESS_KEY") -> SecretKey),
      otherCalls,
      t =>
        connectTimeout = Some(t)
        inner
      ,
      (_, _, _) => Vector(ProbeCheck("tcp", ProbeOutcome.Failed, 7, "synthetic")),
      sleeps += _
    )
    val deps: PipelineDeps = new PipelineDeps:
      private val fakes = new CliFx.Deps()
      def objects = fakes.objects
      def kv = fakes.kv
      def vectors = fakes.vectors
      def embedder = fakes.embedder
      def queue = fakes.queue
      def renderer = fakes.renderer
      def neptuneLoader(role: String, log: String => Unit) = aws.neptuneLoader(role, log)
      override def sleep(millis: Long): Unit = slept += millis
      // every second reading is the end of a status read
      private var reading = false
      override def monotonicMillis(): Long =
        if reading then clock += readMillis
        reading = !reading
        clock

    def run(wait: Int = 60): (Int, String) =
      val out = new StringBuilder
      val code = PipelineCli.run(
        List("neptune-load", "--spark-output", CliFx.Out, "--wait-seconds", wait.toString),
        env,
        _ => deps,
        s => out.append(s).append('\n'): Unit
      )
      (code, out.toString)

    def methods = inner.requests.map(_.method).toVector

  test("neptune-load retries POST and GET connections and logs each attempt in the step output") {
    val w = new Wired(Left(notSent), started, Left(notSent), state("LOAD_COMPLETED"))
    val (code, out) = w.run()
    assertEquals(code, PipelineCli.Ok, out)
    assertEquals(w.methods, Vector("POST", "POST", "GET", "GET"))
    assertEquals(w.connectTimeout, Some(Duration.ofSeconds(20)))
    assertEquals((w.sleeps.toVector, w.slept), (Vector(1000L, 1000L), 0L))
    assert(out.contains("neptune-loader POST /loader attempt 1/3 failed"), out)
    assert(out.contains(s"neptune-loader GET /loader/$LoadId attempt 2/3 -> HTTP 200"), out)
  }

  test("a start that cannot connect fails the step with the diagnostics and the chain") {
    val w = new Wired(Left(notSent))
    val (code, out) = w.run()
    assertEquals(code, PipelineCli.Failed, out)
    assertEquals(w.methods, Vector.fill(3)("POST"))
    assert(out.contains(s"probe ${cfg.neptune.endpoint}:8182 tcp outcome=failed"), out)
    assert(out.contains("==> STEP neptune-load FAILED: neptune-loader POST /loader"), out)
    assert(out.contains("<- java.net.ConnectException"), out)
    val signature = w.inner.requests.head.headers("authorization").split("Signature=")(1)
    (Leaks :+ signature).foreach(s => assert(!out.contains(s), out))
  }

  test("a start answered with 4xx or 503, or maybe sent, is posted once") {
    Seq(
      Right(HttpResponse(400, "bad", Map.empty)),
      Right(HttpResponse(503, "busy", Map.empty)),
      Left(maybeSent)
    ).foreach { reply =>
      val w = new Wired(reply, started)
      assertEquals(w.run()._1, PipelineCli.Failed)
      assertEquals(w.methods, Vector("POST"))
    }
  }

  test("a 4xx status read ends the step at once, without another poll") {
    Seq(400, 403, 404, 429).foreach { status =>
      val w = new Wired(started, Right(HttpResponse(status, "no", Map.empty)))
      val (code, out) = w.run()
      assertEquals(code, PipelineCli.Failed, out)
      assertEquals((w.methods, w.slept), (Vector("POST", "GET"), 0L))
      assert(out.contains("status read refused, not retried"), out)
    }
  }

  test("a MaybeSent or 5xx status read waits for the next poll") {
    val w = new Wired(
      started,
      Left(maybeSent),
      Right(HttpResponse(503, "busy", Map.empty)),
      state("LOAD_COMPLETED")
    )
    assertEquals(w.run()._1, PipelineCli.Ok)
    assertEquals((w.methods.size, w.sleeps.size, w.slept), (4, 0, 2 * PipelineCli.PollMillis))
  }

  test("time spent in failing status reads counts against the wait") {
    val w = new Wired(started, Left(notSent))
    w.readMillis = 63000L
    val (code, out) = w.run(wait = 3600)
    assertEquals(code, PipelineCli.LoaderPending, out)
    // 39 reads of 63 s with 38 pauses of 30 s: 3597 s, then one more pause and read
    assertEquals(w.slept, 39 * PipelineCli.PollMillis)
    assert(w.slept + 40 * w.readMillis <= (3600 + 30 + 63) * 1000L)
    assertEquals(out.linesIterator.count(_.contains("probe " + cfg.neptune.endpoint)), 1)
  }
