"""HU-11 PostgreSQL-generated identity, real concurrency and historical migration."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import test_admin
import test_content_context
import test_file_content
import test_url_content
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.core.config import PROJECT_ROOT, load_settings
from app.database import build_engine
from app.models import Analysis, Content, User

env = test_admin.env
storage_env = test_file_content.storage_env
servers = test_url_content.servers
CONTEXT = test_content_context.FULL


def send(client, mode="text", key=None, **extra):
    data = {
        "raw_text": "TEXTO FICTICIO HU-11. Perú.",
        "idempotency_key": key or str(uuid4()),
        **CONTEXT,
        **extra,
    }
    if mode == "text":
        return client.post("/api/v1/contents/text", json=data)
    if mode == "url":
        return client.post(
            "/api/v1/contents/url",
            json={
                **data,
                "source_url": "https://ejemplo-hu11.invalid/fuente",
                "text_origin": "MANUAL",
            },
        )
    return test_content_context.send(client, "file", CONTEXT, data["idempotency_key"], sample=mode)


def assert_identity(record):
    assert re.fullmatch(r"AN-[0-9]{12}", record["analysis_code"])
    date = datetime.fromisoformat(record["analysis_created_at"])
    assert date.tzinfo is not None and date.utcoffset() == timedelta(0)
    return date


@pytest.mark.parametrize(
    "mode",
    [
        "text",
        "url",
        "prueba-texto.pdf",
        "prueba-parrafos-tabla.docx",
        "prueba-texto.jpg",
        "prueba-texto.png",
    ],
)
def test_identity_all_sources_commit_new_connection_timestamp_and_context(storage_env, mode):
    env = storage_env
    with env[0].connect() as conn:
        before = conn.scalar(text("SELECT clock_timestamp()"))
    key = str(uuid4())
    with authenticated(env, "VERIFIER") as client:
        response = send(client, mode, key)
        assert response.status_code == 201
        record = response.json()
        created = assert_identity(record)
        again = send(client, mode, key)
        assert again.status_code == 200
        assert again.json()["analysis_code"] == record["analysis_code"]
        assert again.json()["analysis_created_at"] == record["analysis_created_at"]
        assert (
            client.get("/api/v1/contents/" + record["content_id"]).json()["analysis_code"]
            == record["analysis_code"]
        )
        lookup = client.get("/api/v1/analyses/by-code/" + record["analysis_code"])
        assert lookup.status_code == 200
        assert lookup.json()["analysis_created_at"] == record["analysis_created_at"]
        assert set(lookup.json()) == {
            "score_available",
            "priority_score",
            "score_message",
            "priority_available",
            "priority_level",
            "priority_label",
            "priority_message",
            "priority_provider_mode",
            "content_id",
            "analysis_id",
            "analysis_code",
            "analysis_created_at",
            "analysis_status",
            "content_type",
        }
        assert response.headers["cache-control"] == lookup.headers["cache-control"] == "no-store"
        assert all(record[field] == value for field, value in CONTEXT.items())
        if mode.endswith(("pdf", "docx", "jpg", "png")):
            assert (
                client.get("/api/v1/contents/" + record["content_id"] + "/file").content
                == (test_file_content.SAMPLES / mode).read_bytes()
            )
            assert len(list(env[1].state.object_store.container().list_blobs())) == 1
    env[0].dispose()
    with Session(env[0]) as session:
        case = session.get(Analysis, record["analysis_id"])
        content = session.get(Content, record["content_id"])
        after = session.scalar(text("SELECT clock_timestamp()"))
        assert before <= created <= after
        assert case.formal_code == record["analysis_code"] and case.created_at == created
        assert case.code == "internal/" + case.id.hex and case.content_id == content.id
        assert (
                case.request_status == "RECEIVED"
            and case.started_at is None
            and case.completed_at is None
            and case.attempt_count == 0
        )
        assert case.priority_score is None and case.model_name is None


def test_automatic_url_receipt_and_identity_remain_independent(env, servers):
    env[1].state.link_extractor = servers.extractor()
    url = "https://article-hu08.example.org/article"
    with authenticated(env, "VERIFIER") as client:
        extracted = client.post("/api/v1/contents/url/extract", json={"source_url": url}).json()
        data = {
            "raw_text": extracted["text"],
            "source_url": url,
            "text_origin": "AUTOMATIC",
            "extraction_receipt": extracted["extraction_receipt"],
            "idempotency_key": str(uuid4()),
            **CONTEXT,
        }
        record = client.post("/api/v1/contents/url", json=data).json()
        assert_identity(record)
        assert record["source_url"] == url and record["text_origin"] == "AUTOMATIC"
        assert (
            client.post("/api/v1/contents/url", json=data).json()["analysis_code"]
            == record["analysis_code"]
        )


@pytest.mark.parametrize("mode", ["text", "url", "prueba-texto.pdf"])
@pytest.mark.parametrize("same_key", [True, False])
def test_real_postgresql_concurrent_requests_unique_or_stable(storage_env, mode, same_key):
    env = storage_env
    keys = [str(uuid4())] * 2 if same_key else [str(uuid4()), str(uuid4())]
    with authenticated(env, "VERIFIER") as client:
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda key: send(client, mode, key), keys))
        assert sorted(r.status_code for r in responses) == ([200, 201] if same_key else [201, 201])
        codes = {r.json()["analysis_code"] for r in responses}
        dates = {r.json()["analysis_created_at"] for r in responses}
        assert len(codes) == (1 if same_key else 2)
        if same_key:
            assert len(dates) == 1
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Analysis.id))) == len(codes)
        assert session.scalar(select(func.count(Content.id))) == len(codes)


def test_sequence_is_shared_across_distinct_verifiers(env):
    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        session.commit()

    def create(role):
        with authenticated(env, role) as client:
            response = send(client)
            assert response.status_code == 201
            return response.json()

    with ThreadPoolExecutor(max_workers=8) as pool:
        records = list(pool.map(create, ["VERIFIER", "SUPERVISOR"] * 4))
    assert len({record["analysis_code"] for record in records}) == 8
    assert len({record["created_by"] for record in records}) == 2


@pytest.mark.parametrize(
    "field", ["code", "formal_code", "analysis_code", "created_at", "analysis_created_at"]
)
def test_client_cannot_supply_identity_or_timestamp(storage_env, field):
    with authenticated(storage_env, "VERIFIER") as client:
        assert send(client, "text", **{field: "AN-123456789012"}).status_code == 422
        assert send(client, "url", **{field: "AN-123456789012"}).status_code == 422
        response = client.post(
            "/api/v1/contents/file",
            files={
                "file": (
                    "prueba.pdf",
                    (test_file_content.SAMPLES / "prueba-texto.pdf").read_bytes(),
                    "application/pdf",
                )
            },
            data={"idempotency_key": str(uuid4()), field: "AN-123456789012"},
        )
        assert response.status_code == 422
    with Session(storage_env[0]) as session:
        assert session.scalar(select(func.count(Analysis.id))) == 0


@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_lookup_session_and_role(env, role, expected):
    with (
        authenticated(env, role) if role else TestClient(env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert client.get("/api/v1/analyses/by-code/AN-000000000001").status_code == expected


def test_lookup_missing_or_foreign_codes_do_not_reveal_existence(env):
    with authenticated(env, "VERIFIER") as client:
        record = send(client).json()
    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        session.commit()
    with authenticated(env, "SUPERVISOR") as stranger:
        forbidden = stranger.get("/api/v1/analyses/by-code/" + record["analysis_code"])
        missing = stranger.get("/api/v1/analyses/by-code/AN-999999999999")
        malformed = stranger.get("/api/v1/analyses/by-code/not-a-code")
        assert forbidden.status_code == missing.status_code == malformed.status_code == 404
        assert forbidden.json() == missing.json() == malformed.json()
        assert record["content_id"] not in forbidden.text


@pytest.mark.parametrize("change", ["formal_code", "created_at"])
def test_database_identity_immutability(env, change):
    with authenticated(env, "VERIFIER") as client:
        record = send(client).json()
    with env[0].connect() as connection:
        with pytest.raises(IntegrityError) as error:
            connection.execute(
                text(
                    "UPDATE analyses SET "
                    + (
                        "formal_code='AN-999999999999'"
                        if change == "formal_code"
                        else "created_at=created_at + interval '1 second'"
                    )
                    + " WHERE id=:id"
                ),
                {"id": record["analysis_id"]},
            )
        assert error.value.orig.sqlstate == "23514"
        connection.rollback()
    with authenticated(env, "VERIFIER") as client:
        again = client.get("/api/v1/contents/" + record["content_id"]).json()
        assert (
            again["analysis_code"] == record["analysis_code"]
            and again["analysis_created_at"] == record["analysis_created_at"]
        )


def test_database_unique_and_format_guards(env):
    with authenticated(env, "VERIFIER") as client:
        record = send(client).json()
    for value, state in [(record["analysis_code"], "23505"), ("BAD-CODE", "23514")]:
        with Session(env[0]) as session:
            session.add(
                Analysis(
                    code="test/" + uuid4().hex,
                    formal_code=value,
                    idempotency_key=uuid4(),
                    content_id=record["content_id"],
                    requested_by=record["created_by"],
                )
            )
            with pytest.raises(IntegrityError) as error:
                session.flush()
            assert error.value.orig.sqlstate == state
            session.rollback()


def test_sql_failure_leaves_gap_but_no_partial_case_and_retry_keeps_code(env):
    key = str(uuid4())
    with env[0].begin() as connection:
        connection.execute(
            text(
                    "ALTER TABLE analyses ADD CONSTRAINT hu11_failure CHECK (request_status <> 'RECEIVED')"
            )
        )
    with authenticated(env, "VERIFIER") as client:
        assert send(client, key=key).status_code == 503
        with env[0].begin() as connection:
            assert connection.scalar(text("SELECT count(*) FROM analyses")) == 0
            assert connection.scalar(text("SELECT count(*) FROM contents")) == 0
            consumed = connection.scalar(text("SELECT last_value FROM analysis_formal_number_seq"))
            connection.execute(text("ALTER TABLE analyses DROP CONSTRAINT hu11_failure"))
        record = send(client, key=key).json()
        assert int(record["analysis_code"][3:]) > consumed
        assert send(client, key=key).json()["analysis_code"] == record["analysis_code"]


def test_incompatible_context_key_never_changes_identity(storage_env):
    with authenticated(storage_env, "VERIFIER") as client:
        key = str(uuid4())
        record = send(client, key=key).json()
        assert send(client, key=key, context_author="Otra declaración").status_code == 409
        again = client.get("/api/v1/contents/" + record["content_id"]).json()
        assert (
            again["analysis_code"] == record["analysis_code"]
            and again["analysis_created_at"] == record["analysis_created_at"]
        )


def test_analysis_timestamp_does_not_reuse_content_or_processing_date(env):
    with Session(env[0]) as session:
        content = Content(
            created_by=env[2]["VERIFIER"]["id"],
            content_type="TEXT",
            raw_text="Historical fixture.",
            created_at=datetime(2020, 1, 1, tzinfo=UTC),
        )
        session.add(content)
        session.flush()
        case = Analysis(
            content_id=content.id,
            requested_by=content.created_by,
            code="test/" + uuid4().hex,
            idempotency_key=uuid4(),
            request_status="PENDING",
            created_at=datetime(2021, 2, 3, tzinfo=UTC),
        )
        session.add(case)
        session.commit()
        content_id = content.id
    with authenticated(env, "VERIFIER") as client:
        record = client.get("/api/v1/contents/" + str(content_id)).json()
        assert datetime.fromisoformat(record["analysis_created_at"]).year == 2021
        assert datetime.fromisoformat(record["created_at"]).year == 2020


def test_migration_backfills_deterministically_without_touching_original_values():
    settings = load_settings()
    admin = build_engine(settings)
    schema = "tp1_test_hu11_" + uuid4().hex
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    engine = create_engine(
        settings.database_url.get_secret_value(),
        hide_parameters=True,
        connect_args={"options": f"-csearch_path={schema}"},
    )
    config = Config(str(PROJECT_ROOT / "backend/alembic.ini"))
    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0004_file_metadata")
            user = uuid4()
            connection.execute(
                text(
                    "INSERT INTO users (id,email,password_hash,role) VALUES (:id,'historical@example.invalid','disabled-fixture','VERIFIER')"
                ),
                {"id": user},
            )
            cases = []
            for year in [2022, 2020, 2022]:
                content, case = uuid4(), uuid4()
                connection.execute(
                    text(
                        "INSERT INTO contents(id,created_by,content_type,raw_text,context_origin) VALUES (:id,:user,'TEXT','Historical fixture.','Original context')"
                    ),
                    {"id": content, "user": user},
                )
                connection.execute(
                    text(
                        "INSERT INTO analyses(id,code,idempotency_key,content_id,requested_by,created_at,request_status) VALUES(:id,:code,:key,:content,:user,:date,'PENDING')"
                    ),
                    {
                        "id": case,
                        "code": "internal/" + case.hex,
                        "key": uuid4(),
                        "content": content,
                        "user": user,
                        "date": datetime(year, 1, 1, tzinfo=UTC),
                    },
                )
                cases.append(case)
            columns = list(connection.execute(text("SELECT * FROM analyses LIMIT 0")).keys())
            before = list(
                connection.execute(text("SELECT * FROM analyses ORDER BY created_at,id")).mappings()
            )
            command.upgrade(config, "head")
            after = list(
                connection.execute(text("SELECT * FROM analyses ORDER BY created_at,id")).mappings()
            )
            assert [{key: row[key] for key in columns} for row in after] == [
                dict(row) for row in before
            ]
            assert [row["formal_code"] for row in after] == [f"AN-{i:012d}" for i in range(1, 4)]
            command.upgrade(config, "head")
            assert list(
                connection.execute(
                    text("SELECT formal_code FROM analyses ORDER BY created_at,id")
                ).scalars()
            ) == [row["formal_code"] for row in after]
            assert connection.scalar(text("SELECT nextval('analysis_formal_number_seq')")) == 4
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
