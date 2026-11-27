"""ISOLATED TEST CONTENT. Real HTTP/TLS servers + explicit numeric-IP test adapter.

Never imported by the production app factory. TLS verifies the fixture hostname.
"""

import datetime
import ipaddress
import socket
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

HOST = "article-hu08.example.org"
PUBLIC_IP = "93.184.215.14"
SAMPLE = (
    "CONTENIDO CONTROLADO DE PRUEBA HU-08.\nPerú: información para revisar, áéíóú y Ñ."
)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # No URL/request log, including query strings.

    def do_GET(self):
        path = self.path.split("?")[0]
        status, mime, body = (
            200,
            "text/html; charset=utf-8",
            (
                "<html><head><title>No incluir</title></head><body><nav>Menú</nav>"
                "<article><h1>CONTENIDO CONTROLADO DE PRUEBA HU-08.</h1>"
                "<p>Perú: información para revisar, áéíóú y Ñ.</p></article>"
                "<script>window.hu08Executed=true</script><style>body{}</style></body></html>"
            ).encode(),
        )
        headers = {}
        if path in {"/403", "/404", "/500"}:
            status = int(path[1:])
        elif path == "/empty":
            body = b"<html><script>onlyJS()</script></html>"
        elif path == "/malformed":
            body = (
                "<article><p>Texto legible de prueba &amp; Perú<b> incompleto".encode()
            )
        elif path == "/plain":
            mime, body = "text/plain; charset=utf-8", SAMPLE.encode()
        elif path == "/binary":
            mime, body = "application/pdf", b"%PDF-test"
        elif path == "/nul":
            mime, body = "text/plain", b"binary\x00test"
        elif path == "/bad-charset":
            mime = "text/plain; charset=unknown-hu08-encoding"
        elif path == "/bad-mime":
            mime = "invalid"
        elif path == "/large":
            body = b"a" * 1_048_577
        elif path == "/long-text":
            body = b"a" * 100_001
        elif path == "/compressed":
            headers["Content-Encoding"] = "gzip"
        elif path == "/private":
            status, headers["Location"] = (
                302,
                "http://169.254.169.254/latest/meta-data/",
            )
        elif path == "/redirect":
            status, headers["Location"] = 302, "/article"
        elif path == "/loop":
            status, headers["Location"] = 302, "/loop"
        elif path == "/slow":
            time.sleep(0.5)
        elif path == "/huge-header":
            headers["X-Large"] = "x" * 9000
        self.send_response(status)
        self.send_header("Content-Type", mime)
        # /stream-large verifies the streaming bound without Content-Length.
        if path == "/stream-large":
            body = b"a" * 1_048_577
        else:
            self.send_header("Content-Length", str(len(body)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (OSError, ssl.SSLError):
            pass


class FixtureServers:
    def __enter__(self):
        self.temp = TemporaryDirectory(prefix="tp1-hu08-")
        folder = Path(self.temp.name)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOST)])
        now = datetime.datetime.now(datetime.UTC)
        cert = (
            x509.CertificateBuilder()
            .subject_name(name)
            .issuer_name(name)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(minutes=1))
            .not_valid_after(now + datetime.timedelta(days=1))
            .add_extension(
                x509.SubjectAlternativeName([x509.DNSName(HOST)]), critical=False
            )
            .add_extension(
                x509.BasicConstraints(ca=True, path_length=None), critical=True
            )
            .sign(key, hashes.SHA256())
        )
        self.ca_file = folder / "fixture-ca.pem"
        self.ca_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        key_file = folder / "fixture-key.pem"
        key_file.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.https = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(self.ca_file, key_file)
        self.https.socket = tls.wrap_socket(self.https.socket, server_side=True)
        for server in (self.http, self.https):
            threading.Thread(target=server.serve_forever, daemon=True).start()
        return self

    def extractor(self, **kwargs):
        from app.contents.extraction import LinkExtractor

        return LinkExtractor(
            resolver=fixture_resolver,
            connector=fixture_connector(self.http.server_port, self.https.server_port),
            tls_context=ssl.create_default_context(cafile=str(self.ca_file)),
            **kwargs,
        )

    def __exit__(self, *args):
        for server in (self.http, self.https):
            server.shutdown()
            server.server_close()
        self.temp.cleanup()


def fixture_resolver(host, port, timeout):
    if host == HOST:
        return [PUBLIC_IP]
    # Never allow a different public destination to be mapped to the local fixture.
    try:
        return [str(ipaddress.ip_address(host))]
    except ValueError:
        raise OSError("Fixture hostname unavailable") from None


def fixture_connector(http_port, https_port):
    def connect(ip, port, timeout):
        if ip != PUBLIC_IP or port not in {80, 443}:
            raise OSError("Fixture only")
        return socket.create_connection(
            ("127.0.0.1", https_port if port == 443 else http_port), timeout
        )

    return connect
