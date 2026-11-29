"""Bounded, DNS-pinned HTTP(S). No proxy, cookies, JavaScript or secondary resources."""

import ipaddress
import queue
import re
import socket
import ssl
import threading
import time
import zlib
from dataclasses import dataclass
from html.parser import HTMLParser
from http.client import HTTPException, HTTPResponse
from urllib.parse import quote, urljoin, urlsplit

MAX_BYTES = 1_048_576
MAX_TEXT = 100_000
MAX_HEADERS = 32_768
TOTAL_SECONDS = 10
CONNECT_SECONDS = 3
DNS_SECONDS = 2
MAX_REDIRECTS = 3
_dns_slots = threading.BoundedSemaphore(4)


class ExtractionFailure(Exception):
    """Only fixed public messages cross the HTTP boundary."""


@dataclass(frozen=True)
class Target:
    scheme: str
    host: str
    port: int
    path: str
    authority: str


def validate_url(value: str) -> Target:
    try:
        if not isinstance(value, str) or not 1 <= len(value) <= 4096:
            raise ValueError
        if re.search(r"[\s\\\x00-\x1f\x7f]", value) or re.search(r"%(?![0-9a-fA-F]{2})", value):
            raise ValueError
        parsed = urlsplit(value)
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            raise ValueError
        if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
            raise ValueError
        host = parsed.hostname
        if not host or "%" in host or parsed.netloc.endswith(":"):
            raise ValueError
        try:
            address = ipaddress.ip_address(host)
            host = str(address)
            authority = f"[{host}]" if address.version == 6 else host
        except ValueError:
            host = host.encode("idna").decode("ascii").lower().rstrip(".")
            if len(host) > 253 or not all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                for label in host.split(".")
            ):
                raise ValueError
            authority = host
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
        if not 1 <= port <= 65535:
            raise ValueError
        default = 443 if parsed.scheme.lower() == "https" else 80
        if port != default:
            authority += f":{port}"
        path = quote(parsed.path or "/", safe="/%:@!$&'()*+,;=-._~")
        if parsed.query:
            path += "?" + quote(parsed.query, safe="/%?:@!$&'()*+,;=-._~")
        value.encode("utf-8")
        return Target(parsed.scheme.lower(), host, port, path, authority)
    except (ValueError, UnicodeError):
        raise ValueError("Ingrese una URL HTTP o HTTPS válida, sin credenciales") from None


def public_ip(value: str) -> str:
    try:
        if "%" in value:
            raise ValueError
        ip = ipaddress.ip_address(value)
        forbidden = (
            not ip.is_global
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
            or ip.is_loopback
            or ip.is_link_local
        )
        if ip.version == 4:
            forbidden |= ip in ipaddress.ip_network("192.0.0.0/24")
            forbidden |= ip in ipaddress.ip_network("192.88.99.0/24")
            forbidden |= str(ip) == "168.63.129.16"  # Azure platform virtual address.
        if ip.version == 6:
            # Reject transition/tunnel forms whose embedded IPv4 may route internally.
            forbidden |= bool(ip.ipv4_mapped or ip.sixtofour or ip.teredo)
            forbidden |= ip in ipaddress.ip_network("64:ff9b::/96")
            forbidden |= ip in ipaddress.ip_network("64:ff9b:1::/48")
        if forbidden:
            raise ValueError
        return str(ip)
    except ValueError:
        raise ExtractionFailure("El destino está bloqueado por la política de seguridad.") from None


def resolve(host: str, port: int, timeout: float) -> list[str]:
    # A stuck OS resolver occupies at most one of four daemon slots, never an unbounded pool.
    if not _dns_slots.acquire(blocking=False):
        raise ExtractionFailure("La recuperación está ocupada. Intente nuevamente.")
    result = queue.Queue(maxsize=1)

    def worker():
        try:
            result.put(socket.getaddrinfo(host, port, type=socket.SOCK_STREAM))
        except OSError:
            result.put(None)
        finally:
            _dns_slots.release()

    threading.Thread(target=worker, daemon=True).start()
    try:
        answers = result.get(timeout=timeout)
    except queue.Empty:
        raise ExtractionFailure("Se agotó el tiempo de resolución del enlace.") from None
    if not answers:
        raise ExtractionFailure("No fue posible resolver el enlace.")
    return list(dict.fromkeys(answer[4][0] for answer in answers))


def dial(ip: str, port: int, timeout: float):
    # Numeric socket.connect only: no second DNS lookup, including IPv6.
    address = ipaddress.ip_address(ip)
    sock = socket.socket(
        socket.AF_INET6 if address.version == 6 else socket.AF_INET, socket.SOCK_STREAM
    )
    try:
        sock.settimeout(timeout)
        sock.connect((str(address), port))
        return sock
    except BaseException:
        sock.close()
        raise


class _HeaderReader:
    def __init__(self, file):
        self.file, self.count = file, 0

    def readline(self, limit=-1):
        line = self.file.readline(min(limit, 8193) if limit >= 0 else 8193)
        # Also bounds interim responses, chunk framing and trailers.
        self.count += len(line)
        if len(line) > 8192 or self.count > MAX_HEADERS:
            raise ExtractionFailure("La respuesta excede los límites permitidos.")
        return line

    def __getattr__(self, name):
        return getattr(self.file, name)


class _ResponseSocket:
    def __init__(self, sock):
        self.sock = sock

    def makefile(self, *args, **kwargs):
        return _HeaderReader(self.sock.makefile(*args, **kwargs))


class ReadableHTML(HTMLParser):
    ignored = {
        "script",
        "style",
        "head",
        "noscript",
        "nav",
        "header",
        "footer",
        "aside",
        "form",
        "iframe",
        "svg",
        "template",
        "button",
        "input",
        "select",
        "label",
        "menu",
        "dialog",
    }
    void_tags = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }
    boilerplate_re = re.compile(
        r"(?:^|[-_\s])(nav|navbar|header|footer|sidebar|aside|menu|login|signin|signup|auth|"
        r"newsletter|subscribe|suscrib|club|promo|banner|cookie|modal|popup|social|share|"
        r"related|recommend|comment|breadcrumb|paywall|ads?|widget|toolbar|search|"
        r"colecciones|masthead|topbar|megamenu|drawer|skip-link)(?:$|[-_\s])",
        re.IGNORECASE,
    )
    blocks = {"p", "div", "br", "article", "section", "h1", "h2", "h3", "li", "tr", "blockquote"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # list of (tag, is_ignored, is_main, is_prose)
        self.ignore_depth = 0
        self.main_depth = 0
        self.prose_depth = 0
        self.all_parts = []
        self.main_parts = []
        self.prose_parts = []

    def _is_boilerplate(self, attrs):
        for k, v in attrs:
            if k in {"class", "id", "role", "aria-label"} and v:
                if k == "role" and v.lower() in {"navigation", "banner", "contentinfo", "complementary", "search", "dialog"}:
                    return True
                if self.boilerplate_re.search(v):
                    return True
        return False

    def _is_main_container(self, tag, attrs):
        if tag in {"article", "main"}:
            return True
        for k, v in attrs:
            if k == "role" and v and v.lower() == "main":
                return True
        return False

    def handle_starttag(self, tag, attrs):
        is_void = tag in self.void_tags
        is_ignored = tag in self.ignored or self._is_boilerplate(attrs)
        is_main = not is_ignored and self._is_main_container(tag, attrs)
        is_prose = not is_ignored and tag in {"p", "h1", "h2", "h3", "blockquote"}
        if not is_void:
            self.stack.append((tag, is_ignored, is_main, is_prose))
            if is_ignored:
                self.ignore_depth += 1
            if is_main:
                self.main_depth += 1
            if is_prose:
                self.prose_depth += 1
        if tag in self.blocks and self.ignore_depth == 0:
            self.all_parts.append("\n")
            if self.main_depth > 0:
                self.main_parts.append("\n")
            if self.prose_depth > 0 or is_prose:
                self.prose_parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.void_tags:
            return
        # Find matching tag from top of stack
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == tag:
                popped = self.stack[idx:]
                self.stack = self.stack[:idx]
                for _, was_ignored, was_main, was_prose in popped:
                    if was_ignored:
                        self.ignore_depth = max(0, self.ignore_depth - 1)
                    if was_main:
                        self.main_depth = max(0, self.main_depth - 1)
                    if was_prose:
                        self.prose_depth = max(0, self.prose_depth - 1)
                break
        if tag in self.blocks and self.ignore_depth == 0:
            self.all_parts.append("\n")
            if self.main_depth > 0:
                self.main_parts.append("\n")
            if self.prose_depth > 0:
                self.prose_parts.append("\n")

    def handle_data(self, data):
        if self.ignore_depth == 0:
            # Skip standalone link/menu text outside prose tags (<p>, <h1>-<h3>, <blockquote>)
            in_link = any(t == "a" for t, _, _, _ in self.stack)
            if self.prose_depth > 0:
                self.prose_parts.append(data)
                self.all_parts.append(data)
                if self.main_depth > 0:
                    self.main_parts.append(data)
            elif not in_link:
                self.all_parts.append(data)
                if self.main_depth > 0:
                    self.main_parts.append(data)

    @staticmethod
    def _clean(parts):
        return "\n".join(
            line for part in "".join(parts).splitlines() if (line := " ".join(part.split()))
        )

    _UI_NOISE_LINES = {
        "video",
        "fin de video",
        "descubre más",
        "principales noticias",
        "no te lo pierdas",
        "lecturas más populares",
        "final de más leídas",
        "fin de anuncio app",
        "todas las noticias que necesitas están en bbc world service",
        "descárgala aquí",
    }

    def text(self):
        for parts in (self.prose_parts, self.main_parts, self.all_parts):
            cleaned = self._clean(parts)
            lines = [
                line
                for line in cleaned.splitlines()
                if line.strip().lower() not in self._UI_NOISE_LINES
            ]
            filtered = "\n".join(lines).strip()
            if len(filtered) >= 200 or parts is self.all_parts:
                return filtered
        return ""


class LinkExtractor:
    def __init__(self, resolver=resolve, connector=dial, tls_context=None, total=TOTAL_SECONDS):
        self.resolver = resolver
        self.connector = connector
        self.tls = tls_context or ssl.create_default_context()
        if not self.tls.check_hostname or self.tls.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("TLS debe verificar certificado y hostname")
        self.total = total
        self.slots = threading.BoundedSemaphore(4)

    def extract(self, source_url: str):
        validate_url(source_url)  # Syntax errors belong to 422, not extraction fallback.
        if not self.slots.acquire(blocking=False):
            return {
                "status": "FAILED",
                "message": "La recuperación está ocupada. Intente nuevamente.",
                "text": None,
            }
        try:
            return self._extract(source_url)
        except ExtractionFailure as failure:
            return {"status": "FAILED", "message": str(failure), "text": None}
        except (OSError, HTTPException, UnicodeError, ValueError, LookupError):
            return {
                "status": "FAILED",
                "message": "No se pudo recuperar el enlace (red, tiempo o TLS). Puede aportar texto manualmente.",
                "text": None,
            }
        finally:
            self.slots.release()

    def _extract(self, url):
        deadline = time.monotonic() + self.total
        for hop in range(MAX_REDIRECTS + 1):
            try:
                target = validate_url(url)
            except ValueError:
                raise ExtractionFailure("La redirección no tiene un destino permitido.") from None
            if target.port != (443 if target.scheme == "https" else 80):
                raise ExtractionFailure(
                    "La recuperación admite únicamente los puertos web estándar."
                )
            if ("." not in target.host and ":" not in target.host) or target.host.endswith(
                (".localhost", ".local", ".internal", ".lan", ".home", ".test", ".invalid")
            ):
                raise ExtractionFailure("El destino está bloqueado por la política de seguridad.")
            addresses = self.resolver(
                target.host, target.port, min(DNS_SECONDS, self._remaining(deadline))
            )
            if not addresses:
                raise ExtractionFailure("No fue posible resolver el enlace.")
            validated = [
                public_ip(value) for value in addresses
            ]  # Reject mixed public/private answers.
            sock = self.connector(
                validated[0], target.port, min(CONNECT_SECONDS, self._remaining(deadline))
            )
            timer = None
            response = None
            try:
                if target.scheme == "https":
                    sock.settimeout(min(CONNECT_SECONDS, self._remaining(deadline)))
                    sock = self.tls.wrap_socket(sock, server_hostname=target.host)

                def expire():
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass

                timer = threading.Timer(self._remaining(deadline), expire)
                timer.daemon = True
                timer.start()
                sock.settimeout(self._remaining(deadline))
                request = (
                    f"GET {target.path} HTTP/1.1\r\n"
                    f"Host: {target.authority}\r\n"
                    "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36\r\n"
                    "Accept: text/html, application/xhtml+xml, text/plain\r\n"
                    "Accept-Language: es-PE,es;q=0.9,en;q=0.8\r\n"
                    "Accept-Encoding: gzip, deflate\r\n"
                    "Connection: close\r\n\r\n"
                )
                sock.sendall(request.encode("ascii"))
                response = HTTPResponse(_ResponseSocket(sock), method="GET")
                response.begin()
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.getheader("Location")
                    if not location or hop == MAX_REDIRECTS:
                        raise ExtractionFailure(
                            "El enlace excede el límite de redirecciones o no indica un destino."
                        )
                    url = urljoin(url, location)
                    continue
                if response.status != 200:
                    raise ExtractionFailure(
                        "La página no está disponible o impide su recuperación."
                    )
                encoding = response.getheader("Content-Encoding", "identity").strip().lower()
                if encoding not in {"identity", "gzip", "deflate", ""}:
                    raise ExtractionFailure("La página utiliza una compresión no admitida.")
                mime = response.getheader("Content-Type", "").split(";", 1)[0].strip().lower()
                if mime not in {"text/html", "application/xhtml+xml", "text/plain"}:
                    raise ExtractionFailure("El enlace no devuelve un formato textual admitido.")
                length = response.getheader("Content-Length")
                if length and (not length.isdecimal() or int(length) > MAX_BYTES):
                    raise ExtractionFailure("La página supera el tamaño máximo permitido (1 MiB).")
                body = bytearray()
                while True:
                    self._remaining(deadline)
                    chunk = response.read(min(8192, MAX_BYTES + 1 - len(body)))
                    if not chunk:
                        break
                    body.extend(chunk)
                    if len(body) > MAX_BYTES:
                        raise ExtractionFailure(
                            "La página supera el tamaño máximo permitido (1 MiB)."
                        )
                self._remaining(deadline)
                raw_bytes = bytes(body)
                if encoding == "gzip":
                    raw_bytes = zlib.decompress(raw_bytes, 16 + zlib.MAX_WBITS)[:MAX_BYTES]
                elif encoding == "deflate":
                    raw_bytes = zlib.decompress(raw_bytes, -zlib.MAX_WBITS)[:MAX_BYTES]
                decoded = raw_bytes.decode(
                    response.headers.get_content_charset() or "utf-8", errors="replace"
                )
                if "\x00" in decoded or any(ord(c) < 32 and c not in "\t\r\n" for c in decoded):
                    raise ExtractionFailure("La página contiene datos no textuales.")
                if mime == "text/plain":
                    text = decoded.strip()
                else:
                    parser = ReadableHTML()
                    parser.feed(decoded)
                    parser.close()
                    text = parser.text()
                if len(text) > MAX_TEXT:
                    raise ExtractionFailure("El texto recuperado supera los 100 000 caracteres.")
                if not text.strip():
                    return {
                        "status": "NO_TEXT",
                        "message": "No se encontró texto legible. Puede aportar texto manualmente.",
                        "text": None,
                    }
                return {
                    "status": "READY",
                    "message": "Texto recuperado. Revíselo antes de utilizarlo.",
                    "text": text,
                }
            finally:
                if timer:
                    timer.cancel()
                if response:
                    response.close()
                sock.close()

    @staticmethod
    def _remaining(deadline):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ExtractionFailure("Se agotó el tiempo de recuperación del enlace.")
        return remaining
