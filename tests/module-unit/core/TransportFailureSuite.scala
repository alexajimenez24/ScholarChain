package scholarchain.core.aws

import com.sun.net.httpserver.HttpServer
import java.io.IOException
import java.net.{ConnectException, InetAddress, InetSocketAddress, ServerSocket}
import java.net.http.{HttpConnectTimeoutException, HttpTimeoutException}
import java.time.Duration
import javax.net.ssl.SSLHandshakeException
import scholarchain.core.ConfigLoader

/** Offline: loopback sockets only. */
class TransportFailureSuite extends munit.FunSuite:
  private val loopback = InetAddress.getByName("127.0.0.1")

  private def request(url: String, timeoutMs: Long, headers: Map[String, String] = Map.empty) =
    HttpRequest("POST", url, headers, "BODY-SECRET-1".getBytes, Duration.ofMillis(timeoutMs))

  private def failure(t: DetailedHttpTransport, r: HttpRequest): TransportFailure =
    t.attempt(r) match
      case Left(f)  => f
      case Right(a) => fail(s"expected a failure, got HTTP ${a.status}")

  /** A listener the kernel completes TCP for, which never writes a byte. */
  private def withSilentServer[A](body: ServerSocket => A): A =
    val server = new ServerSocket(0, 5, loopback)
    try body(server)
    finally server.close()

  test("closed port: ConnectException, certainly not sent, full diagnostics") {
    val socket = new ServerSocket(0, 1, loopback)
    val port = socket.getLocalPort
    socket.close()
    val r = request(s"https://127.0.0.1:$port/loader?q=QUERY-SECRET-1", 10000)
    val f = failure(new JdkHttpTransport(), r)
    assertEquals(f.delivery, Delivery.NotSent, f.describe)
    assert(f.safeToRetry)
    assertEquals((f.method, f.scheme, f.authority), ("POST", "https", s"127.0.0.1:$port"))
    assertEquals(f.causes.head.className, "java.net.ConnectException")
    assert(f.causes.size > 1, f.describe)
    assert(f.elapsedMs >= 0 && f.elapsedMs < 10000, f.describe)
    assert(!f.describe.contains("SECRET") && !f.describe.contains("/loader"), f.describe)
    assertEquals(f.summary, s"POST 127.0.0.1:$port: ConnectException")
    assertEquals(new JdkHttpTransport().execute(r), Left(f.summary))
  }

  test("stalled TLS handshake at the request timeout: connect-timeout class, not safe to retry") {
    withSilentServer { server =>
      val f = failure(
        new JdkHttpTransport(Duration.ofSeconds(10)),
        request(s"https://127.0.0.1:${server.getLocalPort}/loader", 2000)
      )
      // Step 16 inference, observed: the request timer raises the connect-timeout class.
      assertEquals(f.causes.head.className, classOf[HttpConnectTimeoutException].getName)
      assert(f.elapsedMs >= 1900, f.describe)
      assertEquals(f.delivery, Delivery.MaybeSent, f.describe)
      val accepted = server.accept()
      try
        // Only a TLS handshake record (type 22) reached the server.
        assertEquals(accepted.getInputStream.read(), 22)
      finally accepted.close()
    }
  }

  test("a sent request without a reply is MaybeSent") {
    withSilentServer { server =>
      val f = failure(
        new JdkHttpTransport(),
        request(s"http://127.0.0.1:${server.getLocalPort}/loader", 1500)
      )
      assertEquals(f.causes.head.className, classOf[HttpTimeoutException].getName, f.describe)
      assertEquals(f.delivery, Delivery.MaybeSent)
      assert(!f.safeToRetry)
    }
  }

  test("an HTTP 4xx reply is a response, never a transport failure") {
    val server = HttpServer.create(new InetSocketAddress(loopback, 0), 0)
    server.createContext("/", ex => { ex.sendResponseHeaders(403, -1); ex.close() })
    server.start()
    try
      val url = s"http://127.0.0.1:${server.getAddress.getPort}/loader"
      assertEquals(new JdkHttpTransport().attempt(request(url, 5000)).map(_.status), Right(403))
    finally server.stop(0)
  }

  test("delivery is conservative") {
    val timeout = Duration.ofSeconds(30)
    def of(e: Throwable, ms: Long) = TransportFailure.delivery(e, ms, timeout)
    def connectTimeout =
      val e = new HttpConnectTimeoutException("HTTP connect timed out")
      e.initCause(new ConnectException("HTTP connect timed out"))
      e
    assertEquals(of(connectTimeout, 20050), Delivery.NotSent)
    assertEquals(of(connectTimeout, 29500), Delivery.MaybeSent)
    assertEquals(of(connectTimeout, 30010), Delivery.MaybeSent)
    assertEquals(of(new ConnectException("Connection refused"), 3), Delivery.NotSent)
    val wrapped = new ConnectException("x")
    wrapped.initCause(new HttpTimeoutException("request timed out"))
    assertEquals(of(wrapped, 3), Delivery.MaybeSent)
    for e <- Seq(
        new HttpTimeoutException("request timed out"),
        new IOException("Connection reset", new ConnectException("inner")),
        new SSLHandshakeException("handshake"),
        new InterruptedException(),
        new RuntimeException("other")
      )
    do assertEquals(of(e, 5), Delivery.MaybeSent, e.toString)
  }

  test("an exception that echoes a header value leaks nothing") {
    val token = "TOKEN-SECRET\nVALUE"
    val f = failure(
      new JdkHttpTransport(),
      request("http://127.0.0.1:1/x", 1000, Map("x-amz-security-token" -> token))
    )
    assert(!f.toString.contains("TOKEN-SECRET"), f.toString)
    assertEquals(f.causes.head, TransportCause("java.lang.IllegalArgumentException", None))
    assertEquals(f.delivery, Delivery.MaybeSent)
  }

  test("user info, path and query of the URL never appear") {
    val f = TransportFailure.from(
      request("https://user:PASSWORD-1@host.example:8182/p-SECRET?sig=QS", 1000),
      new IOException("failed"),
      7
    )
    assertEquals(f.authority, "host.example:8182")
    assert(!f.describe.contains("SECRET") && !f.describe.contains("PASSWORD"), f.describe)
  }

  test("chain messages are sanitized, host names and class names survive") {
    val signature = "0123456789abcdef" * 4
    val auth = s"AWS4-HMAC-SHA256 Credential=ASIAABCDEFGHIJKLMNOP/x, Signature=$signature"
    val inner = new IOException(
      s"at https://u:pw@db.cluster-abc123.us-east-2.neptune.amazonaws.com:8182/loader?X-Amz-Signature=$signature\n" +
        s"Authorization: $auth"
    )
    val outer = new IOException(
      s"echo sess-7 and BODY-SECRET-1 key AKIAABCDEFGHIJKLMNOP sig $signature /r?a=QUERYVAL",
      inner
    )
    val f = TransportFailure.from(
      request("https://h/x", 1000, Map("x-custom" -> "sess-7")),
      outer,
      12
    )
    val text = f.describe
    for leaked <- Seq(
        signature,
        "sess-7",
        "BODY-SECRET-1",
        "ASIAABC",
        "AKIAABC",
        "/loader",
        "pw@",
        "QUERYVAL",
        "\n"
      )
    do assert(!text.contains(leaked), s"$leaked in $text")
    assert(text.contains("db.cluster-abc123.us-east-2.neptune.amazonaws.com:8182"), text)
    assert(text.contains("after 12 ms") && text.contains("java.io.IOException"), text)
    assertEquals(f.causes.size, 2)
  }

  test("a cyclic cause chain ends") {
    val a = new IOException("a")
    val b = new IOException("b", a)
    a.initCause(b)
    assertEquals(TransportCause.chain(a).flatMap(_.message), Vector("a", "b"))
  }

  test("neptuneLoader policy comes from the versioned file, can be overridden and is validated") {
    def load(env: Map[String, String]) = ConfigLoader.load(env)
    val loader = load(Map.empty).map(_.neptuneLoader)
    assertEquals(
      loader.map(l => (l.connectTimeoutMs, l.maxAttempts, l.retryBackoffMs)),
      Right((20000, 3, 1000))
    )
    assertEquals(
      load(Map("SCHOLARCHAIN__NEPTUNELOADER__CONNECTTIMEOUTMS" -> "7000"))
        .map(_.neptuneLoader.connectTimeoutMs),
      Right(7000)
    )
    for key <- Seq("CONNECTTIMEOUTMS", "MAXATTEMPTS", "RETRYBACKOFFMS") do
      val r = load(Map(s"SCHOLARCHAIN__NEPTUNELOADER__$key" -> "0"))
      assert(r.left.exists(_.toUpperCase.contains(key)), r.toString)
  }
