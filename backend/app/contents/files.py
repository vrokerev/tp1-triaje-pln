"""HU-09 transactional intake, private ownership and compensating cleanup."""

import hashlib
import secrets
import tempfile
import unicodedata
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.contents.context import context_matches, context_values
from app.contents.file_limits import inspect_file
from app.contents.service import find_request, record_data
from app.models import Analysis, Content, User

MIMES = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def filename(value):
    try:
        encoded_size = len(value.encode("utf-8")) if value else 0
    except UnicodeError:
        raise HTTPException(422, "El nombre debe contener Unicode válido.") from None
    if (
        not value
        or len(value) > 180
        or encoded_size > 512
        or value != value.strip()
        or value in {".", ".."}
        or any(c in value for c in "/\\:")
        or any(unicodedata.category(c).startswith("C") for c in value)
    ):
        raise HTTPException(
            422, "Nombre de archivo inválido; use un nombre simple sin rutas ni controles."
        )
    extension = Path(value).suffix.lower()
    if extension not in MIMES:
        raise HTTPException(415, "Tipos permitidos: PDF, DOCX, JPG/JPEG y PNG.")
    return value, extension


def request_lock(session, key):
    number = key.int % (2**63)
    session.execute(text("SET LOCAL lock_timeout = '5s'"))
    session.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": number})
    return number


def compensate(engine, store, reference, nonce, key):
    # Commit may have succeeded even if its acknowledgement was lost. Never delete blindly.
    try:
        with Session(engine) as check:
            request_lock(check, key)
            if check.scalar(select(Content.id).where(Content.storage_uri == reference)) is None:
                store.remove_owned(reference, nonce)
    except Exception:
        # If SQL/storage cannot confirm absence, retain object for safe age-based janitor.
        return False
    return True


def register_file(session, store, user_id, key, name, declared_mime, data, context=None):
    context = context_values(context)
    name, extension = filename(name)
    if declared_mime and declared_mime.lower() not in {
        MIMES[extension],
        "application/octet-stream",
    }:
        raise HTTPException(415, "El MIME declarado no corresponde al formato permitido.")
    if not data:
        raise HTTPException(422, "El archivo está vacío.")
    digest = hashlib.sha256(data).hexdigest()
    lock_key = request_lock(session, key)
    user = session.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
    )
    if user is None or not user.is_active or user.role != "VERIFIER":
        raise HTTPException(403, "Solo un Verificador activo puede adjuntar archivos")
    existing = find_request(session, key)
    if existing:
        content, case = existing
        if (
            content.created_by != user_id
            or case.requested_by != user_id
            or content.content_type not in {"FILE", "IMAGE"}
            or content.file_sha256 != digest
            or content.original_filename != name
            or content.mime_type != MIMES[extension]
            or not context_matches(content, context)
        ):
            raise HTTPException(
                409, "La clave no coincide con el archivo registrado. Inicie otro registro."
            )
        return {**record_data(content, case), "replayed": True}
    with tempfile.TemporaryDirectory(prefix="tp1-file-") as directory:
        path = Path(directory) / ("source" + extension)
        path.write_bytes(data)
        result = inspect_file(path, extension)
    content_id = uuid4()
    reference, nonce = "blob://" + content_id.hex, secrets.token_hex(16)
    try:
        store.upload(reference, data, result["mime_type"], digest, nonce, lock_key)
        content = Content(
            **context,
            id=content_id,
            created_by=user_id,
            content_type="IMAGE" if extension in {".jpg", ".jpeg", ".png"} else "FILE",
            raw_text=None,
            extracted_text=result["text"],
            text_origin="AUTOMATIC" if result["status"] == "READY" else None,
            extraction_status=result["status"],
            extraction_message=result["message"],
            storage_uri=reference,
            original_filename=name,
            mime_type=result["mime_type"],
            size_bytes=len(data),
            file_sha256=digest,
        )
        session.add(content)
        session.flush()
        case_id = uuid4()
        case = Analysis(
            id=case_id,
            code="internal/" + case_id.hex,
            idempotency_key=key,
            content_id=content_id,
            requested_by=user_id,
            request_status="RECEIVED",
        )
        session.add(case)
        session.flush()
        response = {**record_data(content, case), "replayed": False}
        session.commit()
        return response
    except Exception:
        engine = session.bind
        try:
            session.rollback()
        except SQLAlchemyError:
            pass
        compensate(engine, store, reference, nonce, key)
        raise HTTPException(
            503,
            "No se pudo confirmar el adjunto. Conserve la selección y reintente la misma solicitud.",
        ) from None


def owned_file(session, user_id, content_id):
    row = session.execute(
        select(Content)
        .join(Analysis, Analysis.content_id == Content.id)
        .where(
            Content.id == content_id,
            Content.created_by == user_id,
            Analysis.requested_by == user_id,
            Content.content_type.in_(["FILE", "IMAGE"]),
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Archivo no disponible")
    return row
