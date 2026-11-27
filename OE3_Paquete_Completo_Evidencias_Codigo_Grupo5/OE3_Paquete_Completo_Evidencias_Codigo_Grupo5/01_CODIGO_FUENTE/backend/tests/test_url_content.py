"""HU-08: actual controlled HTTP/TLS and isolated PostgreSQL; no public news dependency."""

import importlib.util
import socket
import ssl
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import test_admin
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.contents.extraction import ExtractionFailure, LinkExtractor, dial, public_ip, validate_url
from app.core.config import PROJECT_ROOT
from app.models import Analysis, Content, User

spec = importlib.util.spec_from_file_location(
    "hu08_fixture", PROJECT_ROOT / "scripts/hu08_fixture.py"
)
fixture_module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = fixture_module
spec.loader.exec_module(fixture_module)
env = test_admin.env
HOST = fixture_module.HOST
PUBLIC_IP = fixture_module.PUBLIC_IP


@pytest.fixture(scope="module")
def servers():
    with fixture_module.FixtureServers() as fixture:
        yield fixture


@pytest.mark.parametrize(
    "url",
    [
        "",
        "foo",
        "https://",
        "file:///etc/passwd",
        "ftp://example.org",
        "data:text/plain,test",
        "javascript:alert(1)",
        "http://user:pass@example.org",
        "https://@example.org",
        "https://example.org:bad",
        "https://example.org:",
        "https://bad_host.org",
        "https://example.org/%zz",
        "https://example.org/\nsecret",
        "https://example.org/" + "a" * 4096,
        "https://example.org\\@local",
        "https://[::1%25eth0]/",
    ],
)
def test_invalid_urls_rejected_before_network(url):
    def forbidden(*args):
        pytest.fail("Invalid URL reached DNS")

    with pytest.raises(ValueError):
        LinkExtractor(resolver=forbidden).extract(url)


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "0.0.0.0",
        "10.0.0.1",
        "172.16.0.1",
        "192.168.1.1",
        "169.254.169.254",
        "100.64.0.1",
        "224.0.0.1",
        "240.0.0.1",
        "192.0.2.1",
        "168.63.129.16",
        "192.88.99.1",
        "::1",
        "::",
        "fc00::1",
        "fe80::1",
        "ff02::1",
        "2001:db8::1",
        "::ffff:127.0.0.1",
        "64:ff9b::7f00:1",
        "2002:7f00:1::",
    ],
)
def test_private_reserved_transition_ipv4_ipv6(ip):
    with pytest.raises(ExtractionFailure):
        public_ip(ip)


@pytest.mark.parametrize("scheme", ["http", "https"])
def test_real_http_tls_html_extraction(servers, scheme):
    result = servers.extractor().extract(f"{scheme}://{HOST}/article?context=prueba")
    assert result["status"] == "READY" and result["text"] == fixture_module.SAMPLE
    assert "onlyJS" not in result["text"] and "window.hu08" not in result["text"]


@pytest.mark.parametrize(
    "path,status",
    [
        ("empty", "NO_TEXT"),
        ("malformed", "READY"),
        ("plain", "READY"),
        ("redirect", "READY"),
        ("private", "FAILED"),
        ("loop", "FAILED"),
        ("403", "FAILED"),
        ("404", "FAILED"),
        ("500", "FAILED"),
        ("binary", "FAILED"),
        ("nul", "FAILED"),
        ("bad-charset", "FAILED"),
        ("bad-mime", "FAILED"),
        ("large", "FAILED"),
        ("stream-large", "FAILED"),
        ("long-text", "FAILED"),
        ("compressed", "FAILED"),
        ("huge-header", "FAILED"),
    ],
)
def test_controlled_failures_and_malformed_html(servers, path, status):
    result = servers.extractor().extract(f"https://{HOST}/{path}")
    assert result["status"] == status
    assert (result["text"] is None) == (status != "READY")


def test_total_timeout_dns_error_tls_error_and_proxy_ignored(servers, monkeypatch):
    start = time.monotonic()
    assert servers.extractor(total=0.12).extract(f"http://{HOST}/slow")["status"] == "FAILED"
    assert time.monotonic() - start < 1
    assert servers.extractor().extract("https://unknown.example.org/")["status"] == "FAILED"
    extractor = servers.extractor()
    extractor.tls = (
        ssl.create_default_context()
    )  # Fixture CA not trusted: must fail, never verify=False.
    assert extractor.extract(f"https://{HOST}/article")["status"] == "FAILED"
    assert (
        servers.extractor().extract(f"https://{PUBLIC_IP}/article")["status"] == "FAILED"
    )  # Trusted CA, wrong hostname.
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:1")
    assert servers.extractor().extract(f"https://{HOST}/article")["status"] == "READY"


def test_dns_timeout_has_bounded_daemon_slots(monkeypatch):
    from app.contents.extraction import resolve

    blocked = threading.Event()
    completed = threading.Event()
    count = []

    def stuck(*args, **kwargs):
        blocked.wait(2)
        count.append(1)
        if len(count) == 4:
            completed.set()
        return []

    monkeypatch.setattr(socket, "getaddrinfo", stuck)
    try:
        for _ in range(4):
            with pytest.raises(ExtractionFailure, match="tiempo"):
                resolve("article.example.org", 443, 0.02)
        with pytest.raises(ExtractionFailure, match="ocupada"):
            resolve("article.example.org", 443, 0.02)
    finally:
        blocked.set()
        assert completed.wait(2)


def test_rebinding_all_addresses_validated_and_exact_connected_ip(servers):
    calls = []
    base = servers.extractor()

    def resolver(*args):
        calls.append("dns")
        return [PUBLIC_IP] if calls.count("dns") == 1 else ["127.0.0.1"]

    def connector(ip, port, timeout):
        calls.append(ip)
        return base.connector(ip, port, timeout)

    extractor = LinkExtractor(resolver, connector, base.tls)
    assert extractor.extract(f"https://{HOST}/article")["status"] == "READY"
    assert calls == ["dns", PUBLIC_IP]  # No uncontrolled second resolution.
    calls.clear()
    extractor.resolver = lambda *args: [PUBLIC_IP, "127.0.0.1"]
    assert extractor.extract(f"https://{HOST}/article")["status"] == "FAILED"
    assert calls == []
    extractor.resolver = lambda *args: [PUBLIC_IP]
    # Actual redirect must resolve the *new* target, not reuse the initial public result.
    extractor = servers.extractor()
    seen = []
    original = extractor.connector

    def track(ip, port, timeout):
        seen.append(ip)
        return original(ip, port, timeout)

    extractor.connector = track
    assert extractor.extract(f"https://{HOST}/private")["status"] == "FAILED"
    assert seen == [PUBLIC_IP]


@pytest.mark.parametrize(
    "ip,family", [(PUBLIC_IP, socket.AF_INET), ("2606:4700:4700::1111", socket.AF_INET6)]
)
def test_production_connector_uses_numeric_socket_without_dns(monkeypatch, ip, family):
    calls = []

    class Sock:
        def settimeout(self, timeout):
            pass

        def connect(self, target):
            calls.append(target)

    def create_socket(actual_family, kind):
        assert actual_family == family and kind == socket.SOCK_STREAM
        return Sock()

    monkeypatch.setattr(socket, "socket", create_socket)
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args: pytest.fail("Second DNS lookup"))
    dial(public_ip(ip), 443, 1)
    assert calls == [(ip, 443)]


def register(
    client, url, text="Texto manual de prueba Perú 📰.", origin="MANUAL", key=None, receipt=None
):
    return client.post(
        "/api/v1/contents/url",
        json={
            "source_url": url,
            "raw_text": text,
            "text_origin": origin,
            "idempotency_key": key or str(uuid4()),
            "extraction_receipt": receipt,
        },
    )


@pytest.mark.integration
def test_automatic_registration_receipt_postgresql_and_original_unicode_url(env, servers):
    env[1].state.link_extractor = servers.extractor()
    url = f"https://{HOST}/article?tema=Perú&valor=%26#sección"
    with authenticated(env, "VERIFIER") as client:
        extracted = client.post("/api/v1/contents/url/extract", json={"source_url": url})
        assert extracted.status_code == 200 and extracted.json()["status"] == "READY"
        data = extracted.json()
        key = str(uuid4())
        response = register(client, url, data["text"], "AUTOMATIC", key, data["extraction_receipt"])
        assert response.status_code == 201
        record = response.json()
        assert record["analysis_status"] == "RECEIVED" and record["source_url"] == url
        assert record["text_origin"] == "AUTOMATIC" and record["extraction_status"] == "READY"
        assert record["created_by"] == env[2]["VERIFIER"]["id"]
        assert (
            client.get("/api/v1/contents/" + record["content_id"]).json()["raw_text"]
            == data["text"]
        )
        assert register(client, url, data["text"], "AUTOMATIC", key, None).status_code == 200
        assert (
            register(client, url + "changed", data["text"], "AUTOMATIC", key, None).status_code
            == 409
        )
        assert (
            register(
                client, url, "Texto alterado", "AUTOMATIC", receipt=data["extraction_receipt"]
            ).status_code
            == 422
        )
    env[0].dispose()
    with Session(env[0]) as session:
        content = session.get(Content, record["content_id"])
        analysis = session.get(Analysis, record["analysis_id"])
        assert (
            content.source_url == url and content.extracted_text == data["text"] == content.raw_text
        )
        assert analysis.request_status == "RECEIVED" and analysis.priority_score is None
        assert (
            analysis.priority_level is None
            and analysis.model_name is None
            and analysis.attempt_count == 0
        )
        assert session.scalar(select(func.count(Content.id))) == 1


@pytest.mark.integration
def test_failed_empty_blocked_extraction_manual_fallback_and_owner(env, servers):
    env[1].state.link_extractor = servers.extractor()
    with authenticated(env, "VERIFIER") as client:
        for path, expected in [("empty", "NO_TEXT"), ("403", "FAILED"), ("private", "FAILED")]:
            url = f"https://{HOST}/{path}"
            result = client.post("/api/v1/contents/url/extract", json={"source_url": url}).json()
            assert result["status"] == expected and result["text"] is None
            response = register(client, url)
            assert response.status_code == 201
            record = response.json()
            assert (
                record["text_origin"] == "MANUAL" and record["extraction_status"] == "NOT_REQUESTED"
            )
        # A different authenticated verifier must receive the same generic 404 as a nonexistent ID.
        with Session(env[0]) as session:
            account = session.get(User, env[2]["SUPERVISOR"]["id"])
            account.role = "VERIFIER"
            session.commit()
        with authenticated(env, "SUPERVISOR") as stranger:
            assert stranger.get("/api/v1/contents/" + record["content_id"]).status_code == 404
        assert client.get("/api/v1/contents/" + record["content_id"]).json()["source_url"] == url


@pytest.mark.integration
@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_auth_role_origin_and_no_outbound_request(env, role, expected):
    class Forbidden:
        def extract(self, url):
            pytest.fail("Unauthorized outbound fetch")

    env[1].state.link_extractor = Forbidden()
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert (
            client.post(
                "/api/v1/contents/url/extract", json={"source_url": f"https://{HOST}/article"}
            ).status_code
            == expected
        )
        assert register(client, f"https://{HOST}/article").status_code == expected
    with authenticated(env, "VERIFIER") as client:
        assert (
            client.post(
                "/api/v1/contents/url/extract",
                json={"source_url": f"https://{HOST}/article"},
                headers={"Origin": "https://evil.example.org"},
            ).status_code
            == 403
        )


@pytest.mark.integration
def test_validation_receipt_errors_and_concurrent_idempotency(env):
    with authenticated(env, "VERIFIER") as client:
        for url in ["", "ftp://example.org", "https://user:secret@example.org"]:
            response = register(client, url)
            assert response.status_code == 422 and "secret" not in response.text
            assert (
                client.post("/api/v1/contents/url/extract", json={"source_url": url}).status_code
                == 422
            )
        for text in ["", "  ", "x" * 100001, "nul\x00"]:
            assert register(client, f"https://{HOST}/article", text).status_code == 422
        assert register(client, f"https://{HOST}/article", origin="AUTOMATIC").status_code == 422
        key = str(uuid4())
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(
                pool.map(lambda _: register(client, f"https://{HOST}/article", key=key), range(4))
            )
        assert sorted(response.status_code for response in responses) == [200, 200, 200, 201]
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 1
        assert session.scalar(select(func.count(Analysis.id))) == 1


def test_receipts_bound_to_user_url_text_and_expiry(monkeypatch):
    from app.contents.receipts import ExtractionReceipts

    receipts = ExtractionReceipts()
    receipt = receipts.issue("user", "https://example.org/", "text")
    assert receipts.verify(receipt, "user", "https://example.org/", "text")
    assert not receipts.verify(receipt, "other", "https://example.org/", "text")
    assert not receipts.verify("1.é", "user", "https://example.org/", "text")
    assert not receipts.verify(None, "user", "https://example.org/", "text")
    assert not receipts.verify(receipt, "user", "https://example.org/other", "text")
    monkeypatch.setattr(time, "time", lambda: int(receipt.split(".")[0]) + 601)
    assert not receipts.verify(receipt, "user", "https://example.org/", "text")


def test_url_preserves_original_with_idna_normalization():
    target = validate_url("https://noticias.perú.org/á?tema=Ñ#frag")
    assert target.host == "noticias.xn--per-boa.org" and "%C3%A1" in target.path
