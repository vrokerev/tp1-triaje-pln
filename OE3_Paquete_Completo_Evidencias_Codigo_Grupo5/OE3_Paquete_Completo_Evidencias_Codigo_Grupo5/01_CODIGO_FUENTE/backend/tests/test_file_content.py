"""HU-09 real Azurite/PG/parser/OCR. Failure injection explicitly marked."""

import hashlib
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import UUID, uuid4

import pytest
import test_admin
from azure.core.exceptions import ResourceNotFoundError
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter
from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from test_admin import ORIGIN, authenticated

from app.contents.file_limits import inspect_file
from app.contents.files import compensate, filename, register_file
from app.contents.storage import ObjectStore
from app.core.config import PROJECT_ROOT
from app.models import Analysis, Content, User

env = test_admin.env
SAMPLES = PROJECT_ROOT / "docs/material-prueba/hu09"
MIMES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".png": "image/png",
    ".jpg": "image/jpeg",
}


@pytest.fixture
def storage_env(env):
    config = env[1].state.settings.model_copy(update={"blob_container": "hu09-test-" + uuid4().hex})
    store = ObjectStore(config)
    env[1].state.object_store = store
    try:
        yield env
    finally:
        try:
            store.service.get_container_client(config.blob_container).delete_container()
        except ResourceNotFoundError:
            pass


def post(client, name="prueba-texto.pdf", data=None, mime=None, key=None, **fields):
    content = (SAMPLES / name).read_bytes() if data is None else data
    return client.post(
        "/api/v1/contents/file",
        files={
            "file": (
                name,
                content,
                mime or MIMES.get(Path(name).suffix, "application/octet-stream"),
            )
        },
        data={"idempotency_key": key or str(uuid4()), **fields},
    )


@pytest.mark.parametrize(
    "name,has_text",
    [
        ("prueba-texto.pdf", True),
        ("prueba-parrafos-tabla.docx", True),
        ("prueba-texto.jpg", True),
        ("prueba-texto.png", True),
        ("prueba-sin-texto.pdf", False),
        ("prueba-escaneado.pdf", False),
        ("prueba-imagen-sin-texto.png", False),
    ],
)
def test_real_four_formats_extraction_object_readback_and_postgresql(storage_env, name, has_text):
    env = storage_env
    raw = (SAMPLES / name).read_bytes()
    with authenticated(env, "VERIFIER") as client:
        result = post(client, name)
        assert result.status_code == 201, result.text
        record = result.json()
        assert record["original_filename"] == name and record["size_bytes"] == len(raw)
        assert record["file_sha256"] == hashlib.sha256(raw).hexdigest()
        assert record["extraction_status"] == ("READY" if has_text else "NO_TEXT")
        assert bool(record["extracted_text"]) == has_text
        assert (
            record["analysis_status"] == "RECEIVED"
            and record["created_by"] == env[2]["VERIFIER"]["id"]
        )
        if name.endswith(".docx"):
            assert (
                "Documento ficticio" in record["extracted_text"]
                and "PENDING" in record["extracted_text"]
            )
        if name.endswith((".jpg", ".png")) and has_text:
            assert (
                "Texto ficticio" in record["extracted_text"]
            )  # Real offline OCR, no transcription fixture.
        assert "storage_uri" not in record and "container" not in result.text
        assert (
            client.get("/api/v1/contents/" + record["content_id"]).json()["file_sha256"]
            == record["file_sha256"]
        )
        download = client.get("/api/v1/contents/" + record["content_id"] + "/file")
        assert download.status_code == 200 and download.content == raw
        assert download.headers["content-disposition"].startswith("attachment;")
        assert download.headers["x-content-type-options"] == "nosniff"
        assert download.headers["cache-control"] == "no-store"
    env[0].dispose()
    with Session(env[0]) as session:
        content = session.get(Content, record["content_id"])
        case = session.get(Analysis, record["analysis_id"])
        assert content.storage_uri.startswith("blob://") and content.raw_text is None
        assert content.mime_type == MIMES[Path(name).suffix]
        assert (
            case.request_status == "RECEIVED"
            and case.priority_score is None
            and case.model_name is None
            and case.priority_level is None
            and case.attempt_count == 0
        )
        store = env[1].state.object_store
        assert store.read(content.storage_uri, len(raw), content.file_sha256) == raw
        container = store.container()
        assert not container.get_container_properties().get("public_access")
        with __import__("httpx").Client() as anonymous:
            assert anonymous.get(store.blob(content.storage_uri).url).status_code in {403, 404}


@pytest.mark.parametrize(
    "name,data,mime,expected",
    [
        ("prueba.txt", b"text", "text/plain", 415),
        ("empty.pdf", b"", "application/pdf", 422),
        ("fake.pdf", b"PNG invalid", "application/pdf", 422),
        ("broken.pdf", b"%PDF-1.7\ntruncated", "application/pdf", 422),
        ("broken.docx", b"PK\x03\x04broken", MIMES[".docx"], 422),
        ("fake.png", b"not a png", "image/png", 422),
        ("fake.jpg", b"not jpeg", "image/jpeg", 422),
        ("wrong.pdf", None, "image/png", 415),
    ],
)
def test_invalid_empty_signature_corruption_and_mime_rejected(
    storage_env, name, data, mime, expected
):
    with authenticated(storage_env, "VERIFIER") as client:
        response = post(
            client,
            name,
            data=(SAMPLES / "prueba-texto.pdf").read_bytes() if data is None else data,
            mime=mime,
        )
        assert response.status_code == expected
        assert "Traceback" not in response.text
    with Session(storage_env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 0
    assert list(storage_env[1].state.object_store.container().list_blobs()) == []


@pytest.mark.parametrize(
    "name",
    [
        "../evil.pdf",
        "..\\evil.pdf",
        "C:evil.pdf",
        "../folder/evil.png",
        "\u202eevil.pdf",
        " bad.pdf",
        "a" * 181 + ".pdf",
        "bad\x00.pdf",
        "\ud800.pdf",
    ],
)
def test_names_reject_traversal_controls_and_size(name):
    with pytest.raises(HTTPException):
        filename(name)


def test_unicode_name_extension_uppercase_and_identical_retry(storage_env):
    raw = (SAMPLES / "prueba-texto.pdf").read_bytes()
    key = str(uuid4())
    with authenticated(storage_env, "VERIFIER") as client:
        response = post(
            client, 'Prueba Perú & "fuente".PDF', data=raw, mime="application/pdf", key=key
        )
        assert response.status_code == 201
        assert (
            post(
                client, 'Prueba Perú & "fuente".PDF', data=raw, mime="application/pdf", key=key
            ).status_code
            == 200
        )
        assert post(client, "changed.pdf", data=raw, key=key).status_code == 409
        assert (
            post(
                client,
                'Prueba Perú & "fuente".PDF',
                data=raw + b"different",
                mime="application/pdf",
                key=key,
            ).status_code
            == 409
        )
    assert len(list(storage_env[1].state.object_store.container().list_blobs())) == 1


@pytest.mark.parametrize("role,expected", [(None, 401), ("ADMIN", 403), ("SUPERVISOR", 403)])
def test_session_role_required(storage_env, role, expected):
    with (
        authenticated(storage_env, role)
        if role
        else TestClient(storage_env[1], headers={"Origin": ORIGIN})
    ) as client:
        assert post(client).status_code == expected
        assert client.get("/api/v1/contents/file-options").status_code == expected
        assert client.get(f"/api/v1/contents/{uuid4()}/file").status_code == expected


def test_owner_origin_required_and_no_storage_for_stranger(storage_env):
    env = storage_env
    with authenticated(env, "VERIFIER") as client:
        assert (
            client.post(
                "/api/v1/contents/file",
                files={"file": ("test.pdf", b"data", "application/pdf")},
                data={"idempotency_key": str(uuid4())},
                headers={"Origin": "https://evil.example.org"},
            ).status_code
            == 403
        )
        record = post(client).json()
    with Session(env[0]) as session:
        session.get(User, env[2]["SUPERVISOR"]["id"]).role = "VERIFIER"
        session.commit()
    with authenticated(env, "SUPERVISOR") as stranger:
        assert stranger.get("/api/v1/contents/" + record["content_id"]).status_code == 404
        assert stranger.get("/api/v1/contents/" + record["content_id"] + "/file").status_code == 404


def test_configured_size_and_chunked_transport_bound(storage_env):
    env = storage_env
    env[1].state.settings.file_max_bytes = 1024
    with authenticated(env, "VERIFIER") as client:
        assert post(client, data=b"x" * 1025).status_code == 413

        # ASGI transport cap remains distinct from the smaller per-file configuration.
        def chunks():
            for _ in range(12):
                yield b"x" * (1024 * 1024)

        response = client.post(
            "/api/v1/contents/file",
            content=chunks(),
            headers={"Content-Type": "multipart/form-data; boundary=test"},
        )
        assert response.status_code == 413


def test_concurrent_idempotency_real_blob_not_deleted(storage_env):
    env = storage_env
    key = str(uuid4())
    with authenticated(env, "VERIFIER") as client:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: post(client, key=key), range(2)))
        assert sorted(result.status_code for result in results) == [200, 201]
        ids = {result.json()["content_id"] for result in results}
        assert len(ids) == 1
        assert client.get("/api/v1/contents/" + ids.pop() + "/file").status_code == 200
    assert len(list(env[1].state.object_store.container().list_blobs())) == 1
    with Session(env[0]) as session:
        assert session.scalar(select(func.count(Content.id))) == 1
        assert session.scalar(select(func.count(Analysis.id))) == 1


def test_storage_failure_after_real_upload_compensates_only_own_object(storage_env, monkeypatch):
    env = storage_env
    store = env[1].state.object_store
    with authenticated(env, "VERIFIER") as client:
        first = post(client).json()
        original = store.upload

        def fail(*args):
            original(*args)
            raise OSError("injected storage acknowledgement failure")

        monkeypatch.setattr(store, "upload", fail)
        assert post(client).status_code == 503
        assert client.get("/api/v1/contents/" + first["content_id"] + "/file").status_code == 200
    assert len(list(store.container().list_blobs())) == 1


@pytest.mark.parametrize("commit_confirmed", [False, True])
def test_sql_failure_or_lost_commit_ack_never_deletes_valid_blob(
    storage_env, monkeypatch, commit_confirmed
):
    env = storage_env
    store = env[1].state.object_store
    raw = (SAMPLES / "prueba-texto.pdf").read_bytes()
    with Session(env[0]) as session:
        key = uuid4()
        if commit_confirmed:
            original = session.commit

            def fail():
                original()
                raise OperationalError("injected", {}, Exception("test"))

            monkeypatch.setattr(session, "commit", fail)
        else:
            original_flush = session.flush

            def fail_after_object(*args, **kwargs):
                if any(isinstance(obj, Content) for obj in session.new):
                    raise OperationalError("injected", {}, Exception("test"))
                return original_flush(*args, **kwargs)

            monkeypatch.setattr(session, "flush", fail_after_object)
        with pytest.raises(HTTPException) as error:
            register_file(
                session,
                store,
                UUID(env[2]["VERIFIER"]["id"]),
                key,
                "test.pdf",
                "application/pdf",
                raw,
            )
        assert error.value.status_code == 503
    with Session(env[0]) as session:
        count = session.scalar(select(func.count(Content.id)))
        assert count == int(commit_confirmed)
    assert len(list(store.container().list_blobs())) == int(commit_confirmed)


def test_compensation_cannot_delete_another_nonce(storage_env):
    env = storage_env
    store = env[1].state.object_store
    reference = "blob://" + uuid4().hex
    data = b"owned test bytes"
    store.upload(
        reference,
        data,
        "application/octet-stream",
        hashlib.sha256(data).hexdigest(),
        "nonce-owned",
        1,
    )
    assert compensate(env[0], store, reference, "other-operation", uuid4())
    assert store.read(reference, len(data), hashlib.sha256(data).hexdigest()) == data


@pytest.mark.parametrize(
    "kind",
    [
        "zip-bomb",
        "external",
        "macro",
        "xml-entity",
        "image-dimensions",
        "pdf-active",
        "pdf-many-pages",
    ],
)
def test_reject_resource_bombs_and_active_content(tmp_path, kind):
    if kind.startswith("pdf"):
        writer = PdfWriter()
        writer.add_blank_page(width=100, height=100)
        if kind == "pdf-active":
            writer.add_js("app.alert('not executed')")
        else:
            for _ in range(50):
                writer.add_blank_page(width=100, height=100)
        path = tmp_path / "unsafe.pdf"
        writer.write(path)
    elif kind == "image-dimensions":
        path = tmp_path / "unsafe.png"
        Image.new("RGB", (4001, 1), "white").save(path)
    else:
        path = tmp_path / "unsafe.docx"
        with (
            zipfile.ZipFile(SAMPLES / "prueba-parrafos-tabla.docx") as source,
            zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as target,
        ):
            for item in source.infolist():
                data = source.read(item.filename)
                if kind == "xml-entity" and item.filename == "word/document.xml":
                    data = b'<!DOCTYPE x [<!ENTITY test "do not expand">]><x>&test;</x>'
                if kind == "external" and item.filename == "_rels/.rels":
                    data = b'<Relationships><Relationship TargetMode="External" Target="http://127.0.0.1/"/></Relationships>'
                target.writestr(item.filename, data)
            if kind == "zip-bomb":
                target.writestr("word/bomb.xml", b"a" * 1000000)
            if kind == "macro":
                target.writestr("word/vbaProject.bin", b"never executed")
    with pytest.raises(HTTPException) as error:
        inspect_file(path, path.suffix)
    assert error.value.status_code == 422


def test_encrypted_pdf_retained_as_failed_not_empty(tmp_path):
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    writer.encrypt("test-document-password-not-an-account")
    path = tmp_path / "encrypted.pdf"
    writer.write(path)
    result = inspect_file(path, ".pdf")
    assert (
        result["status"] == "FAILED" and "cifrado" in result["message"] and result["text"] is None
    )


def test_worker_timeout_is_real_and_bounded(tmp_path):
    path = tmp_path / "source.pdf"
    path.write_bytes((SAMPLES / "prueba-texto.pdf").read_bytes())
    with pytest.raises(HTTPException) as error:
        inspect_file(path, ".pdf", timeout=0.001)
    assert error.value.status_code == 422


def test_worker_os_memory_limit_is_enforced(tmp_path, monkeypatch):
    import app.contents.file_limits as limits

    # Controlled worker double attempts a real allocation under the production OS limit.
    worker = tmp_path / "file_worker.py"
    worker.write_text(
        'import sys,json\njson.loads(sys.stdin.buffer.readline())\ntry:\n data=bytearray(512*1024*1024)\n message="limit-not-enforced"\nexcept MemoryError:\n message="limit-enforced"\nprint(json.dumps({"status":"NO_TEXT","message":message,"text":None,"mime_type":"application/pdf"}))\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(limits, "__file__", str(tmp_path / "file_limits.py"))
    result = limits.inspect_file(tmp_path / "unused.pdf", ".pdf")
    assert result["message"] == "limit-enforced"
