"""HU-10 actual PostgreSQL/Azurite and controlled HTTP/TLS; no main-data mutation."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
import test_admin
import test_file_content
import test_url_content
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.contents.context import CONTEXT_LIMITS, ContentContextInput
from app.models import Analysis, Content, User

env = test_admin.env
storage_env = test_file_content.storage_env
servers = test_url_content.servers
FULL = {
    "context_origin": "  Fuente ficticia Perú 📰\nOrigen independiente de la URL.  ",
    "context_author": "María Ñ — autor declarado, no cuenta de usuario",
    "context_channel": "Canal ficticio & libre <canal>",
    "context_reason": "  Revisión técnica de prueba.\n<script>window.hu10Executed=true</script> '); DROP TABLE users; --  ",
}
SAMPLES = test_file_content.SAMPLES


def payload(context=None, key=None):
    return {
        "raw_text": "Texto ficticio HU-10 Perú.",
        "idempotency_key": key or str(uuid4()),
        **(context or {}),
    }


def send(client, mode, context=None, key=None, sample="prueba-texto.pdf"):
    data = payload(context, key)
    if mode == "text":
        return client.post("/api/v1/contents/text", json=data)
    if mode == "url":
        return client.post(
            "/api/v1/contents/url",
            json={
                **data,
                "source_url": "https://article-hu08.example.org/article",
                "text_origin": "MANUAL",
            },
        )
    raw = (SAMPLES / sample).read_bytes()
    return client.post(
        "/api/v1/contents/file",
        files={"file": (sample, raw, test_file_content.MIMES[(SAMPLES / sample).suffix])},
        data={
            "idempotency_key": data["idempotency_key"],
            **({"context_json": json.dumps(context)} if context is not None else {}),
        },
    )


@pytest.mark.parametrize("field,limit", list(CONTEXT_LIMITS.items()))
def test_context_unicode_boundaries_preserve_significant_data(field, limit):
    assert ContentContextInput(**{field: "📰" * limit}).model_dump()[field] == "📰" * limit
    with pytest.raises(ValidationError):
        ContentContextInput(**{field: "x" * (limit + 1)})
    for value in ["  Perú & <b>literal</b>\n  ", "\ufeff"]:
        assert ContentContextInput(**{field: value}).model_dump()[field] == value


@pytest.mark.parametrize("field", list(CONTEXT_LIMITS))
@pytest.mark.parametrize("value", [15, True, [], {}, "nul\x00", "\ud800"])
def test_context_rejects_invalid_types_nulls_and_unicode(field, value):
    with pytest.raises(ValidationError):
        ContentContextInput(**{field: value})


@pytest.mark.parametrize("value", [None, "", " \t\r\n", "\u00a0\u0085\u001c\u3000"])
def test_optional_empty_context_is_null_without_inference(value):
    assert ContentContextInput(
        **{field: value for field in CONTEXT_LIMITS}
    ).model_dump() == dict.fromkeys(CONTEXT_LIMITS)


@pytest.mark.parametrize(
    "context",
    [
        FULL,
        {"context_origin": FULL["context_origin"], "context_reason": FULL["context_reason"]},
        {},
    ],
    ids=["full", "partial", "omitted"],
)
def test_text_context_commits_relations_and_new_connection_read(env, context):
    expected = ContentContextInput(**context).model_dump()
    with authenticated(env, "VERIFIER") as client:
        response = send(client, "text", context)
        assert response.status_code == 201
        record = response.json()
        assert all(record[field] == value for field, value in expected.items())
        assert (
                record["analysis_status"] == "RECEIVED"
            and record["created_by"] == env[2]["VERIFIER"]["id"]
        )
        assert client.get("/api/v1/contents/" + record["content_id"]).json() == {
            key: value for key, value in record.items() if key != "replayed"
        }
    env[0].dispose()
    with Session(env[0]) as session:
        content = session.get(Content, record["content_id"])
        case = session.get(Analysis, record["analysis_id"])
        assert all(getattr(content, field) == value for field, value in expected.items())
        assert case.content_id == content.id and case.request_status == "RECEIVED"
        assert case.model_name is None and case.priority_score is None
        assert session.scalar(select(func.count(User.id))) == 3  # SQL-like text was not executed.


@pytest.mark.parametrize("automatic", [False, True])
def test_url_context_is_independent_of_source_and_automatic_receipt(env, servers, automatic):
    env[1].state.link_extractor = servers.extractor()
    url = "https://article-hu08.example.org/article?tema=Perú#fuente"
    with authenticated(env, "VERIFIER") as client:
        data = payload(FULL)
        data.update(source_url=url, text_origin="AUTOMATIC" if automatic else "MANUAL")
        if automatic:
            result = client.post("/api/v1/contents/url/extract", json={"source_url": url}).json()
            assert result["status"] == "READY"
            data.update(raw_text=result["text"], extraction_receipt=result["extraction_receipt"])
        else:
            assert (
                client.post(
                    "/api/v1/contents/url/extract",
                    json={"source_url": "https://article-hu08.example.org/403"},
                ).json()["status"]
                == "FAILED"
            )
        response = client.post("/api/v1/contents/url", json=data)
        assert response.status_code == 201
        record = response.json()
        assert record["source_url"] == url and record["text_origin"] == data["text_origin"]
        assert all(record[field] == value for field, value in FULL.items())
        assert (
            client.get("/api/v1/contents/" + record["content_id"]).json()["context_origin"]
            == FULL["context_origin"]
        )


@pytest.mark.parametrize(
    "sample",
    [
        "prueba-texto.pdf",
        "prueba-parrafos-tabla.docx",
        "prueba-texto.jpg",
        "prueba-texto.png",
        "prueba-sin-texto.pdf",
    ],
)
def test_file_context_real_blob_integrity_and_extraction_preserved(storage_env, sample):
    env = storage_env
    raw = (SAMPLES / sample).read_bytes()
    with authenticated(env, "VERIFIER") as client:
        response = send(client, "file", FULL, sample=sample)
        assert response.status_code == 201, response.text
        record = response.json()
        assert all(record[field] == value for field, value in FULL.items())
        assert record["file_sha256"] == hashlib.sha256(raw).hexdigest()
        assert record["extraction_status"] == ("NO_TEXT" if "sin-texto" in sample else "READY")
        assert client.get("/api/v1/contents/" + record["content_id"] + "/file").content == raw
    env[0].dispose()
    with Session(env[0]) as session:
        content = session.get(Content, record["content_id"])
        assert all(getattr(content, field) == value for field, value in FULL.items())
        assert (
            env[1].state.object_store.read(
                content.storage_uri, content.size_bytes, content.file_sha256
            )
            == raw
        )


@pytest.mark.parametrize("mode", ["text", "url", "file"])
def test_idempotency_context_incompatible_and_intentional_new_record(storage_env, mode):
    env = storage_env
    key = str(uuid4())
    with authenticated(env, "VERIFIER") as client:
        first = send(client, mode, FULL, key)
        again = send(client, mode, FULL, key)
        assert first.status_code == 201 and again.status_code == 200
        assert first.json()["content_id"] == again.json()["content_id"]
        assert send(client, mode, {**FULL, "context_author": "Otro autor"}, key).status_code == 409
        record = client.get("/api/v1/contents/" + first.json()["content_id"]).json()
        assert record["context_author"] == FULL["context_author"]
        assert send(client, mode, FULL).status_code == 201
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 2
    if mode == "file":
        assert len(list(env[1].state.object_store.container().list_blobs())) == 2


@pytest.mark.parametrize("mode", ["text", "url", "file"])
def test_legacy_omission_and_empty_context_remain_idempotent(storage_env, mode):
    key = str(uuid4())
    with authenticated(storage_env, "VERIFIER") as client:
        first = send(client, mode, key=key)
        assert first.status_code == 201
        empty = {field: " \t\u00a0" for field in CONTEXT_LIMITS}
        response = send(client, mode, empty, key)
        assert response.status_code == 200
        assert all(response.json()[field] is None for field in CONTEXT_LIMITS)


@pytest.mark.parametrize("mode", ["text", "url", "file"])
@pytest.mark.parametrize("different", [False, True])
def test_context_concurrent_retries_do_not_overwrite(storage_env, mode, different):
    env = storage_env
    key = str(uuid4())
    contexts = [FULL, {**FULL, "context_reason": "Otra justificación"} if different else FULL]
    with authenticated(env, "VERIFIER") as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda context: send(client, mode, context, key), contexts))
        assert sorted(result.status_code for result in results) == (
            [201, 409] if different else [200, 201]
        )
        winner = next(result.json() for result in results if result.status_code == 201)
        assert (
            client.get("/api/v1/contents/" + winner["content_id"]).json()["context_reason"]
            == winner["context_reason"]
        )
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 1
        assert session.scalar(select(func.count(Analysis.id))) == 1
    if mode == "file":
        assert len(list(env[1].state.object_store.container().list_blobs())) == 1


@pytest.mark.parametrize("mode", ["text", "url", "file"])
def test_context_sql_failure_rolls_back_and_preserves_prior_valid_objects(storage_env, mode):
    env = storage_env
    with authenticated(env, "VERIFIER") as client:
        first = send(client, mode, FULL).json()
        with env[0].begin() as connection:
            # Real database failure in this test's own schema, after upload for FILE.
            connection.execute(
                text(
                    "ALTER TABLE contents ADD CONSTRAINT hu10_failure CHECK (context_reason <> 'FALLO_CONTROLADO_HU10')"
                )
            )
        assert send(client, mode, {"context_reason": "FALLO_CONTROLADO_HU10"}).status_code == 503
        assert (
            client.get("/api/v1/contents/" + first["content_id"]).json()["context_reason"]
            == FULL["context_reason"]
        )
        if mode == "file":
            assert len(list(env[1].state.object_store.container().list_blobs())) == 1
            assert (
                client.get("/api/v1/contents/" + first["content_id"] + "/file").content
                == (SAMPLES / "prueba-texto.pdf").read_bytes()
            )
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 1
        assert session.scalar(select(func.count(Analysis.id))) == 1


@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_context_requires_session_and_verifier_role(env, role, expected):
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        for mode in ["text", "url", "file"]:
            assert send(client, mode, FULL).status_code == expected


def test_context_idor_and_author_cannot_change_owner_or_supervision(env):
    with authenticated(env, "VERIFIER") as client:
        response = send(client, "text", {**FULL, "context_author": env[2]["ADMIN"]["id"]})
        record = response.json()
        assert record["created_by"] == env[2]["VERIFIER"]["id"]
        assert (
            client.post(
                "/api/v1/contents/text", json={**payload(FULL), "created_by": env[2]["ADMIN"]["id"]}
            ).status_code
            == 422
        )
    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        assert session.get(User, env[2]["VERIFIER"]["id"]).supervisor_id is None
        session.commit()
    with authenticated(env, "SUPERVISOR") as stranger:
        response = stranger.get("/api/v1/contents/" + record["content_id"])
        assert response.status_code == 404 and "context_" not in response.text


@pytest.mark.parametrize("mode", ["text", "url", "file"])
def test_context_api_rejects_large_null_and_malformed_values_before_storage(storage_env, mode):
    with authenticated(storage_env, "VERIFIER") as client:
        for context in [
            {"context_origin": "x" * 1001},
            {"context_author": "x" * 301},
            {"context_channel": "x" * 301},
            {"context_reason": "x" * 2001},
            {"context_origin": "nul\x00"},
        ]:
            assert send(client, mode, context).status_code == 422
        if mode != "file":
            for value in [15, True, [], {}, "\ud800"]:
                data = payload({"context_origin": value})
                if mode == "url":
                    data.update(source_url="https://example.org/", text_origin="MANUAL")
                response = client.post(
                    "/api/v1/contents/" + mode,
                    content=json.dumps(data),
                    headers={"Content-Type": "application/json"},
                )
                assert response.status_code == 422 and "input" not in response.text
    with Session(storage_env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 0


@pytest.mark.parametrize(
    "encoded", ["{invalid", "[]", "null", '{"context_origin":15}', '{"created_by":"untrusted"}']
)
def test_file_context_json_malformed_or_extra_fields_rejected(storage_env, encoded):
    with authenticated(storage_env, "VERIFIER") as client:
        response = client.post(
            "/api/v1/contents/file",
            files={
                "file": (
                    "prueba.pdf",
                    (SAMPLES / "prueba-texto.pdf").read_bytes(),
                    "application/pdf",
                )
            },
            data={"idempotency_key": str(uuid4()), "context_json": encoded},
        )
        assert response.status_code == 422 and "input" not in response.text
    with Session(storage_env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 0


def test_file_context_max_escaped_unicode_and_exact_linebreaks(storage_env):
    values = {field: "📰" * limit for field, limit in CONTEXT_LIMITS.items()}
    with authenticated(storage_env, "VERIFIER") as client:
        response = send(client, "file", values)
        assert response.status_code == 201
        assert all(response.json()[field] == value for field, value in values.items())
        values = {"context_origin": "  LF\nCRLF\r\nCR\rfin  "}
        response = send(client, "file", values)
        assert (
            response.status_code == 201
            and response.json()["context_origin"] == values["context_origin"]
        )
