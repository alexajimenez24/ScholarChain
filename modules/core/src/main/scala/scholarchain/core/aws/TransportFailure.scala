package scholarchain.core.aws

import java.net.URI
import java.net.http.{HttpConnectTimeoutException, HttpTimeoutException}
import java.time.Duration
import scala.util.Try

/** Whether the server can have received a request that ended without a response. */
enum Delivery:
  /** Established that no byte of the request reached the server: a repeat cannot apply it twice. */
  case NotSent

  /** Not established. Treat the request as possibly applied; do not repeat a non-idempotent one. */
  case MaybeSent

/** One link of an exception chain: full class name and sanitized message. */
final case class TransportCause(className: String, message: Option[String]):
  def render: String = message.fold(className)(m => s"$className: $m")

object TransportCause:
  private val MaxDepth = 8
  private val MaxMessage = 300
  // IllegalArgumentException and URISyntaxException messages echo their input (URI, header value).
  private val EchoesInput: Throwable => Boolean =
    case _: IllegalArgumentException | _: java.net.URISyntaxException => true
    case _                                                            => false

  private val Url = """(?i)\b([a-z][a-z0-9+.-]*://)(?:[^/\s?#"']*@)?([^/\s?#"']*)[^\s"']*""".r
  private val Query = """\?[^\s"']*=[^\s"']*""".r
  private val Scheme = """(?i)\b(AWS4-HMAC-SHA256|Bearer|Basic)\s+[^"'\r\n]*""".r
  private val Assigned =
    """(?i)(signature|credential|authorization|token|secret|password|x-amz-[a-z0-9-]+)(["']?\s*[=:]\s*["']?)[^\s,&;"']+""".r
  private val KeyId = """\b(AKIA|ASIA)[A-Z0-9]{12,}""".r
  // Signatures and session tokens. No '.' or '-', so class names and host names survive.
  private val LongToken = """[A-Za-z0-9+/=_%]{32,}""".r

  /** The cause chain of `error`, outermost first (cycle-safe, at most 8 links). Every message has
    * the given `secrets` and anything shaped like a credential, signature, token, URL path or query
    * string removed, is on one line and is at most 300 characters.
    */
  def chain(error: Throwable, secrets: Seq[String] = Nil): Vector[TransportCause] =
    val seen =
      java.util.Collections.newSetFromMap(
        new java.util.IdentityHashMap[Throwable, java.lang.Boolean]
      )
    Iterator
      .iterate(error)(_.getCause)
      .takeWhile(e => e != null && seen.add(e))
      .take(MaxDepth)
      .map { e =>
        val message =
          if EchoesInput(e) then None
          else Option(e.getMessage).map(sanitize(_, secrets)).filter(_.nonEmpty)
        TransportCause(e.getClass.getName, message)
      }
      .toVector

  private def sanitize(message: String, secrets: Seq[String]): String =
    val known = secrets
      .filter(_.length >= 4)
      .sortBy(-_.length)
      .foldLeft(message)((m, s) => m.replace(s, "***"))
    val a = Url.replaceAllIn(
      known,
      m => scala.util.matching.Regex.quoteReplacement(m.group(1) + m.group(2))
    )
    val b = Query.replaceAllIn(a, "?***")
    val c = Scheme.replaceAllIn(b, "***")
    val d = Assigned.replaceAllIn(c, "$1$2***")
    val e = LongToken.replaceAllIn(KeyId.replaceAllIn(d, "***"), "***")
    e.map(ch => if ch.isControl then ' ' else ch).take(MaxMessage)

/** A request that got no HTTP response. It holds no headers, path, query string or body: only the
  * method, scheme, authority (without user info), elapsed time, the sanitized cause chain and what
  * is known about delivery.
  */
final case class TransportFailure(
    method: String,
    scheme: String,
    authority: String,
    elapsedMs: Long,
    causes: Vector[TransportCause],
    delivery: Delivery
):
  /** True only when the request was certainly not sent. */
  def safeToRetry: Boolean = delivery == Delivery.NotSent

  /** The short text [[HttpTransport.execute]] returns. */
  def summary: String =
    val simple = causes.headOption.fold("unknown")(c =>
      c.className.substring(c.className.lastIndexOf('.') + 1)
    )
    if simple == "InterruptedException" then "request interrupted"
    else s"$method $authority: $simple"

  /** One line for logs: method, scheme, authority, elapsed time, delivery and the whole chain. */
  def describe: String =
    s"$method $scheme://$authority failed after $elapsedMs ms (delivery=$delivery): " +
      causes.map(_.render).mkString(" <- ")

object TransportFailure:
  /** Margin below the request timeout under which a connect timeout cannot be the request timer. */
  private val TimerSlackMs = 1000L

  private[aws] def from(request: HttpRequest, error: Throwable, elapsedMs: Long): TransportFailure =
    val uri = Try(URI.create(request.url)).toOption
    def part(f: URI => String) = uri.flatMap(u => Option(f(u))).getOrElse("?")
    val headerSecrets = request.headers.toVector
      .filterNot((k, _) => Set("host", "content-type", "content-length")(k.toLowerCase))
      .flatMap((_, v) => v +: v.split("[ ,=]+").toVector.filter(_.length >= 8))
    val querySecrets = uri.flatMap(u => Option(u.getRawQuery)).toVector
    val bodySecrets = Vector(new String(request.body, "UTF-8"))
    TransportFailure(
      request.method,
      part(_.getScheme),
      part(_.getRawAuthority).split('@').last,
      elapsedMs,
      TransportCause.chain(error, headerSecrets ++ querySecrets ++ bodySecrets),
      delivery(error, elapsedMs, request.timeout)
    )

  /** Conservative classification of the exception `HttpClient.send` threw.
    *
    *   - `HttpConnectTimeoutException` is `NotSent` only if it arrived clearly before the request
    *     timeout, so the connect timer raised it. The JDK request timer raises the same class when
    *     no connected exchange exists (for example a stalled TLS handshake): that stays
    *     `MaybeSent`.
    *   - `ConnectException` (refused, unreachable, unresolved) with no timeout in its chain is
    *     `NotSent`: the connection was never made.
    *   - Everything else is `MaybeSent`.
    *
    * This assumes the JDK default `jdk.httpclient.enableAllMethodRetry` (unset), so the client
    * never resends a POST that a server may have processed.
    */
  private[aws] def delivery(error: Throwable, elapsedMs: Long, timeout: Duration): Delivery =
    def hasTimeout = Iterator
      .iterate(error)(_.getCause)
      .takeWhile(_ != null)
      .take(8)
      .exists(_.isInstanceOf[HttpTimeoutException])
    error match
      case _: HttpConnectTimeoutException =>
        if elapsedMs < timeout.toMillis - TimerSlackMs then Delivery.NotSent
        else Delivery.MaybeSent
      case _: java.net.ConnectException if !hasTimeout => Delivery.NotSent
      case _                                           => Delivery.MaybeSent
