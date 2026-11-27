"""HU-07: HTTP/FastAPI y PostgreSQL reales; ninguna escritura en la base principal."""

import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import test_admin
from fastapi.testclient import TestClient
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.contents.limits import MAX_BODY_BYTES
from app.models import Analysis, Content

env = test_admin.env
pytestmark = pytest.mark.integration


def register(client, raw="Texto controlado de prueba HU-07.", key=None, **extra):
    return client.post(
        "/api/v1/contents/text",
        json={"raw_text": raw, "idempotency_key": key or str(uuid4()), **extra},
    )


@pytest.mark.parametrize(
    "raw",
    [
        "Texto válido.",
        "  Perú: ¿qué ocurrió? Ñ, áéíóú 📰\nSegunda línea\r\n  ",
        '<script>window.hu07 = true</script> & "texto" <b>literal</b>',
    ],
    ids=["simple", "unicode-and-linebreaks", "literal-html"],
)
def test_text_and_case_commit_preserve_original_and_new_connection(env, raw):
    with authenticated(env, "VERIFIER") as client:
        response = register(client, raw)
        assert response.status_code == 201
        record = response.json()
        assert record["raw_text"] == raw and record["created_by"] == env[2]["VERIFIER"]["id"]
        assert record["analysis_status"] == "RECEIVED" and not record["replayed"]
        assert response.headers["cache-control"] == "no-store"
        assert client.get("/api/v1/contents/" + record["content_id"]).json()["raw_text"] == raw
    env[0].dispose()
    with Session(env[0]) as session:
        content = session.get(Content, record["content_id"])
        case = session.get(Analysis, record["analysis_id"])
        assert content.raw_text == raw and content.content_type == "TEXT"
        assert (
            str(case.content_id) == record["content_id"] and case.requested_by == content.created_by
        )
        assert case.request_status == "RECEIVED"
        assert all(
            value is None
            for value in [
                case.priority_level,
                case.priority_score,
                case.explanation,
                case.model_name,
                case.started_at,
                case.completed_at,
            ]
        )
        assert case.attempt_count == 0


@pytest.mark.parametrize(
    "raw",
    ["", " \t\r\n ", "\u00a0\u2003", "a" * 100_001, "invalido\x00texto", "\ud800"],
    ids=["empty", "blank", "unicode-blank", "too-large", "null-character", "invalid-unicode"],
)
def test_invalid_empty_blank_large_null_or_broken_unicode_rejected(env, raw):
    with authenticated(env, "VERIFIER") as client:
        # ensure_ascii para probar también JSON escapado con un surrogate inválido.
        response = client.post(
            "/api/v1/contents/text",
            content=json.dumps({"raw_text": raw, "idempotency_key": str(uuid4())}),
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422
        assert "input" not in response.text
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 0
        assert session.scalar(select(func.count(Analysis.id))) == 0


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"raw_text": "valid"},
        {"idempotency_key": str(uuid4())},
        {"raw_text": 15, "idempotency_key": str(uuid4())},
        {"raw_text": "valid", "idempotency_key": "invalid"},
    ],
)
def test_required_fields_and_strict_types(env, payload):
    with authenticated(env, "VERIFIER") as client:
        assert client.post("/api/v1/contents/text", json=payload).status_code == 422


@pytest.mark.parametrize("role,status", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_role_permissions_for_write_and_read(env, role, status):
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert register(client).status_code == status
        assert client.get(f"/api/v1/contents/{uuid4()}").status_code == status


def test_unknown_and_other_owners_return_same_404_and_session_owner_cannot_be_spoofed(env):
    with authenticated(env, "VERIFIER") as owner:
        key = str(uuid4())
        record = register(owner, key=key).json()
        assert register(owner, user_id=env[2]["ADMIN"]["id"]).status_code == 422
    # Convertir únicamente la cuenta de prueba de este esquema a otro verificador.
    from app.models import User

    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        session.commit()
    with authenticated(env, "SUPERVISOR") as other:
        forbidden = other.get("/api/v1/contents/" + record["content_id"])
        missing = other.get(f"/api/v1/contents/{uuid4()}")
        assert forbidden.status_code == missing.status_code == 404
        assert forbidden.json() == missing.json()
        assert register(other, key=key).status_code == 409
        assert record["content_id"] not in forbidden.text


def test_idempotent_retries_and_intentional_identical_text_are_distinct(env):
    key = str(uuid4())
    with authenticated(env, "VERIFIER") as client:
        first = register(client, key=key)
        again = register(client, key=key)
        assert first.status_code == 201 and again.status_code == 200
        assert first.json()["content_id"] == again.json()["content_id"]
        assert again.json()["replayed"]
        assert register(client, raw="Otro texto", key=key).status_code == 409
        assert register(client).json()["content_id"] != first.json()["content_id"]
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 2
        assert session.scalar(select(func.count(Analysis.id))) == 2


def test_concurrent_repeated_requests_create_exactly_one_case_and_no_orphans(env):
    key = str(uuid4())

    def send(_):
        with authenticated(env, "VERIFIER") as client:
            response = register(client, key=key)
            return response.status_code, response.json()["content_id"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(send, range(4)))
    assert sorted(status for status, _ in results) == [200, 200, 200, 201]
    assert len({content_id for _, content_id in results}) == 1
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 1
        assert session.scalar(select(func.count(Analysis.id))) == 1


def test_case_failure_rolls_back_content_and_retry_can_succeed(env):
    key = str(uuid4())
    with env[0].begin() as connection:
        connection.execute(
            text(
                    "ALTER TABLE analyses ADD CONSTRAINT hu07_fail CHECK (request_status <> 'RECEIVED')"
            )
        )
    with authenticated(env, "VERIFIER") as client:
        assert register(client, key=key).status_code == 503
        with Session(env[0]) as session:
            assert session.scalar(select(func.count(Content.id))) == 0
        with env[0].begin() as connection:
            connection.execute(text("ALTER TABLE analyses DROP CONSTRAINT hu07_fail"))
        assert register(client, key=key).status_code == 201


def test_max_unicode_length_is_valid_and_origin_and_logout_are_enforced(env):
    with authenticated(env, "VERIFIER") as client:
        raw = "📰" * 100_000
        record = register(client, raw).json()
        assert record["raw_text"] == raw
        assert (
            client.post(
                "/api/v1/contents/text",
                json={"raw_text": "valid", "idempotency_key": str(uuid4())},
                headers={"Origin": "https://untrusted.invalid"},
            ).status_code
            == 403
        )
        assert client.post("/api/v1/auth/logout").status_code == 204
        assert client.get("/api/v1/contents/" + record["content_id"]).status_code == 401


@pytest.mark.parametrize("streamed", [False, True])
def test_transport_limit_before_parsing_also_for_chunked_body(env, streamed):
    with authenticated(env, "VERIFIER") as client:
        data = b"x" * (MAX_BODY_BYTES + 1)
        body = iter([data[:800_000], data[800_000:]]) if streamed else data
        result = client.post(
            "/api/v1/contents/text", content=body, headers={"Content-Type": "application/json"}
        )
        assert result.status_code == 413 and result.headers["cache-control"] == "no-store"
        assert len(result.content) < 200
