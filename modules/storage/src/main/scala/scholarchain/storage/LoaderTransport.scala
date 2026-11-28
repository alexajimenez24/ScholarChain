package scholarchain.storage

import scholarchain.core.NeptuneLoaderConfig
import scholarchain.core.aws.*
import java.net.{InetAddress, InetSocketAddress, Proxy, ProxySelector, Socket, URI}
import java.util.concurrent.{ExecutionException, FutureTask, TimeUnit, TimeoutException}
import javax.net.ssl.{SNIHostName, SSLSocket, SSLSocketFactory}
import scala.jdk.CollectionConverters.*
import scala.util.control.NonFatal

enum ProbeOutcome:
  case Ok, Failed, Skipped

/** One network check. `detail` holds no credential, header, environment or property value. */
final case class ProbeCheck(name: String, outcome: ProbeOutcome, elapsedMs: Long, detail: String):
  def render: String =
    s"$name outcome=${outcome.toString.toLowerCase} elapsedMs=$elapsedMs $detail"

/** The network calls of [[LoaderProbe]], so tests can fail each one. */
trait ProbeNetwork:
  def resolve(host: String): Vector[InetAddress]
  def connect(socket: Socket, address: InetSocketAddress, timeoutMs: Int): Unit

  /** A TLS handshake on the connected socket; returns what was negotiated. */
  def handshake(socket: Socket, host: String, port: Int, timeoutMs: Int): String
  def proxies(uri: URI): Vector[Proxy]

/** The JDK defaults the real client also uses: default resolver, trust store and proxy selector.
  * TCP and TLS go directly to the target, without a proxy.
  */
object JdkProbeNetwork extends ProbeNetwork:
  private val Ipv4 = """\d{1,3}(\.\d{1,3}){3}""".r

  def resolve(host: String): Vector[InetAddress] = InetAddress.getAllByName(host).toVector

  def connect(socket: Socket, address: InetSocketAddress, timeoutMs: Int): Unit =
    socket.connect(address, timeoutMs)

  def handshake(socket: Socket, host: String, port: Int, timeoutMs: Int): String =
    socket.setSoTimeout(timeoutMs)
    val tls = SSLSocketFactory.getDefault
      .asInstanceOf[SSLSocketFactory]
      .createSocket(socket, host, port, true)
      .asInstanceOf[SSLSocket]
    val params = tls.getSSLParameters
    if !Ipv4.matches(host) && !host.contains(':') then
      params.setServerNames(java.util.List.of(new SNIHostName(host)))
    params.setEndpointIdentificationAlgorithm("HTTPS")
    params.setApplicationProtocols(Array("h2", "http/1.1"))
    tls.setSSLParameters(params)
    tls.startHandshake()
    val alpn = Option(tls.getApplicationProtocol).filter(_.nonEmpty).getOrElse("none")
    s"protocol=${tls.getSession.getProtocol} cipher=${tls.getSession.getCipherSuite} alpn=$alpn"

  def proxies(uri: URI): Vector[Proxy] =
    Option(ProxySelector.getDefault).fold(Vector.empty[Proxy])(_.select(uri).asScala.toVector)

/** Hard limit of each check. */
final case class ProbeLimits(
    dnsMs: Int = 5000,
    tcpMs: Int = 10000,
    tlsMs: Int = 20000,
    proxyMs: Int = 2000
):
  def totalMs: Int = dnsMs + tcpMs + tlsMs + proxyMs

/** Four separate checks against one host and port: DNS, TCP connect (to the first address, as the
  * JDK client does), TLS handshake and proxy selection. It sends no HTTP request. A check that
  * cannot run is `Skipped` with the reason; proxy selection depends on no other check. Each check
  * runs on a daemon thread under its own limit.
  */
final class LoaderProbe(
    network: ProbeNetwork = JdkProbeNetwork,
    limits: ProbeLimits = ProbeLimits(),
    nanoTime: () => Long = () => System.nanoTime()
):
  /** Margin for a socket timeout to report itself before the thread limit does. */
  private val GraceMs = 500

  def run(scheme: String, host: String, port: Int): Vector[ProbeCheck] =
    def timed[A](name: String, limitMs: Int, onTimeout: () => Unit = () => ())(
        body: => A
    )(describe: A => String, error: Throwable => String = chain): (ProbeCheck, Option[A]) =
      val started = nanoTime()
      val result = bounded(limitMs, onTimeout, error)(body)
      val elapsed = (nanoTime() - started) / 1000000L
      result match
        case Right(a)  => ProbeCheck(name, ProbeOutcome.Ok, elapsed, describe(a)) -> Some(a)
        case Left(why) => ProbeCheck(name, ProbeOutcome.Failed, elapsed, why) -> None
    def skipped(name: String, why: String) =
      ProbeCheck(name, ProbeOutcome.Skipped, 0L, s"reason=$why")

    val (dns, addresses) = timed("dns", limits.dnsMs) {
      val found = network.resolve(host)
      if found.isEmpty then throw new java.net.UnknownHostException("no address")
      found
    }(a => s"addresses=${a.size} first=${a.take(4).map(_.getHostAddress).mkString(",")}")

    val socket = new Socket(Proxy.NO_PROXY)
    def close(): Unit =
      try socket.close()
      catch case NonFatal(_) => ()
    val (tcp, tls) =
      try
        addresses match
          case None =>
            skipped("tcp", "dns did not resolve the host") ->
              skipped("tls", "no TCP connection, dns did not resolve the host")
          case Some(found) =>
            val (tcp, connected) = timed("tcp", limits.tcpMs + GraceMs, () => close()) {
              network.connect(socket, new InetSocketAddress(found.head, port), limits.tcpMs)
            }(_ => s"connected=${found.head.getHostAddress}:$port direct=true")
            val tls =
              if connected.isEmpty then skipped("tls", "no TCP connection")
              else if !scheme.equalsIgnoreCase("https") then skipped("tls", "scheme is not https")
              else
                timed("tls", limits.tlsMs + GraceMs, () => close()) {
                  network.handshake(socket, host, port, limits.tlsMs)
                }(identity)._1
            tcp -> tls
      finally close()

    // Only the proxy type is shown: its address comes from a system property.
    val (proxy, _) = timed("proxy", limits.proxyMs) {
      network.proxies(new URI(scheme, null, host, port, "/", null, null))
    }(
      p =>
        val types = p.map(_.`type`().toString).distinct
        s"selected=${if types.isEmpty then "DIRECT" else types.mkString(",")}"
      ,
      e => e.getClass.getName
    )
    Vector(dns, tcp, tls, proxy)

  private def chain(e: Throwable): String =
    TransportCause.chain(e).map(_.render).mkString(" <- ")

  private def bounded[A](limitMs: Int, onTimeout: () => Unit, error: Throwable => String)(
      body: => A
  ): Either[String, A] =
    val task = new FutureTask[A](() => body)
    val thread = new Thread(task, "neptune-loader-probe")
    thread.setDaemon(true)
    thread.start()
    try Right(task.get(limitMs.toLong, TimeUnit.MILLISECONDS))
    catch
      case _: TimeoutException =>
        onTimeout()
        task.cancel(true)
        Left(s"no result within $limitMs ms")
      case e: ExecutionException   => Left(error(e.getCause))
      case _: InterruptedException =>
        Thread.currentThread().interrupt()
        Left("probe interrupted")

/** The transport of the Neptune loader calls (`POST /loader`, `GET /loader/{id}`) only.
  *
  * One rule for both methods: an attempt is repeated only when [[TransportFailure.safeToRetry]]
  * (the connection was certainly never made, so nothing was sent), up to `policy.maxAttempts`
  * attempts, waiting `retryBackoffMs * 2^(n-1)`. A response with any HTTP status is returned as it
  * is and never repeated; so is a `MaybeSent` failure, for the idempotent GET too. The caller's
  * SigV4 signature is reused, so no attempt starts that could end after [[SignatureWindowMs]].
  *
  * When a request finally fails without a response, the probe runs against the same host and port,
  * at most once per method for each transport. It only logs: the result is the original failure.
  * `log` lines hold no header, body or credential; non-2xx bodies are sanitized before the caller
  * can print them.
  */
final class LoaderTransport(
    inner: DetailedHttpTransport,
    policy: NeptuneLoaderConfig,
    log: String => Unit,
    probe: (String, String, Int) => Vector[ProbeCheck] = (s, h, p) =>
      new LoaderProbe().run(s, h, p),
    sleeper: Long => Unit = ms => Thread.sleep(ms),
    nanoTime: () => Long = () => System.nanoTime()
) extends HttpTransport:
  /** Below the five minutes within which a signed request must reach AWS:
    * https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_sigv.html
    */
  val SignatureWindowMs = 240000L
  private val probed = scala.collection.mutable.Set.empty[String]

  def execute(request: HttpRequest): Either[String, HttpResponse] =
    val uri = scala.util.Try(URI.create(request.url)).toOption
    val path = uri.flatMap(u => Option(u.getRawPath)).getOrElse("?")
    val what = s"neptune-loader ${request.method} $path"
    val first = nanoTime()
    def millisSince(t: Long) = (nanoTime() - t) / 1000000L

    def attempt(n: Int): Either[String, HttpResponse] =
      val started = nanoTime()
      val of = s"attempt $n/${policy.maxAttempts}"
      inner.attempt(request) match
        case Right(r) =>
          log(s"$what $of -> HTTP ${r.status} after ${millisSince(started)} ms")
          Right(if r.ok then r else r.copy(body = sanitized(request, r.body)))
        case Left(f) =>
          log(s"$what $of failed: ${f.describe}")
          val wait = policy.retryBackoffMs.toLong << math.min(n - 1, 20)
          val stop =
            if !f.safeToRetry then Some("the request may have been sent (delivery=MaybeSent)")
            else if n >= policy.maxAttempts then Some("attempts exhausted")
            else if millisSince(first) + wait + request.timeout.toMillis > SignatureWindowMs then
              Some("the signature could expire during another attempt")
            else None
          stop match
            case None =>
              log(s"$what retry in $wait ms (connection-level failure, nothing was sent)")
              sleeper(wait)
              attempt(n + 1)
            case Some(why) =>
              log(s"$what not retried: $why")
              diagnose(request.method, what, uri)
              Left(s"$what failed after $n attempt(s), ${millisSince(first)} ms: ${f.describe}")

    attempt(1)

  private def sanitized(request: HttpRequest, body: String): String =
    val secrets = request.headers.toVector
      .filter((k, _) => Set("authorization", "x-amz-security-token")(k.toLowerCase))
      .flatMap((_, v) => v +: v.split("[ ,=]+").toVector.filter(_.length >= 8))
    TransportCause
      .chain(new RuntimeException(body), secrets)
      .headOption
      .flatMap(_.message)
      .getOrElse("")

  private def diagnose(method: String, what: String, uri: Option[URI]): Unit =
    if !probed.add(method) then log(s"$what probe not repeated: it already ran for $method")
    else
      try
        uri.flatMap(u => Option(u.getHost).map(u -> _)) match
          case None            => log(s"$what probe skipped: the URL has no host")
          case Some((u, host)) =>
            val scheme = u.getScheme.toLowerCase
            val port =
              if u.getPort >= 0 then u.getPort else if scheme == "http" then 80 else 443
            probe(scheme, host, port).foreach(c => log(s"$what probe $host:$port ${c.render}"))
      catch
        case NonFatal(e) =>
          log(s"$what probe itself failed: ${e.getClass.getName}")
