from datetime import UTC
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.contents.context import CONTEXT_LIMITS, context_matches, context_values
from app.inference.priority import priority_presentation
from app.inference.score import score_presentation
from app.models import Analysis, Content, User


def record_data(content: Content, analysis: Analysis):
    return dict(
        **priority_presentation(analysis),
        **score_presentation(analysis),
        content_id=content.id,
        analysis_id=analysis.id,
        created_by=content.created_by,
        raw_text=content.raw_text or "",
        created_at=content.created_at,
        analysis_status=analysis.request_status,
        analysis_code=analysis.formal_code,
        analysis_created_at=analysis.created_at.astimezone(UTC),
        source_url=content.source_url,
        text_origin=content.text_origin,
        extraction_status=content.extraction_status,
        content_type=content.content_type,
        extracted_text=content.extracted_text,
        extraction_message=content.extraction_message,
        original_filename=content.original_filename,
        mime_type=content.mime_type,
        size_bytes=content.size_bytes,
        file_sha256=content.file_sha256,
        **{field: getattr(content, field) for field in CONTEXT_LIMITS},
    )


def find_request(session: Session, key: UUID):
    return session.execute(
        select(Content, Analysis)
        .join(Analysis, Analysis.content_id == Content.id)
        .where(Analysis.idempotency_key == key)
    ).first()


def replay(row, user_id: UUID, raw_text: str, source_url=None, text_origin=None, context=None):
    content, analysis = row
    if (
        content.created_by != user_id
        or analysis.requested_by != user_id
        or content.content_type != ("URL" if source_url is not None else "TEXT")
        or content.raw_text != raw_text
        or content.source_url != source_url
        or (source_url is not None and content.text_origin != text_origin)
        or not context_matches(content, context_values(context))
    ):
        raise HTTPException(
            409, "La solicitud no coincide con un registro disponible. Inicie un nuevo registro."
        )
    return {**record_data(content, analysis), "replayed": True}


def register_text(
    session: Session,
    user_id: UUID,
    key: UUID,
    raw_text: str,
    source_url=None,
    text_origin=None,
    validate_automatic=None,
    context=None,
):
    context = context_values(context)
    # FOR SHARE impide que cambie el rol del creador durante la escritura.
    user = session.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update(read=True)
        .execution_options(populate_existing=True)
    )
    if user is None or not user.is_active or user.role != "VERIFIER":
        raise HTTPException(403, "Solo un Verificador activo puede registrar contenido")
    existing = find_request(session, key)
    if existing:
        return replay(existing, user.id, raw_text, source_url, text_origin, context)
    if source_url is not None and text_origin == "AUTOMATIC":
        if validate_automatic is None or not validate_automatic():
            raise HTTPException(
                422, "La recuperación venció o cambió. Recupere otra vez o aporte texto manual."
            )
    try:
        automatic = source_url is not None and text_origin == "AUTOMATIC"
        content = Content(
            **context,
            created_by=user.id,
            content_type="URL" if source_url is not None else "TEXT",
            raw_text=raw_text,
            source_url=source_url,
            text_origin=text_origin,
            extracted_text=raw_text if automatic else None,
            extraction_status="READY" if automatic else "NOT_REQUESTED",
        )
        session.add(content)
        session.flush()
        case_id = uuid4()
        # Legacy technical code remains intact; formal_code defaults in PostgreSQL.
        analysis = Analysis(
            id=case_id,
            code="internal/" + case_id.hex,
            idempotency_key=key,
            content_id=content.id,
            requested_by=user.id,
            request_status="RECEIVED",
        )
        session.add(analysis)
        session.flush()
        result = {**record_data(content, analysis), "replayed": False}
        session.commit()
        return result
    except IntegrityError:
        # La UNIQUE existente serializa reintentos concurrentes. El rollback también
        # elimina el Content provisional, evitando huérfanos de la petición perdedora.
        session.rollback()
        existing = find_request(session, key)
        if existing:
            return replay(existing, user_id, raw_text, source_url, text_origin, context)
        raise


def get_content(session: Session, user_id: UUID, content_id: UUID):
    row = session.execute(
        select(Content, Analysis)
        .join(Analysis, Analysis.content_id == Content.id)
        .where(
            Content.id == content_id,
            Content.created_by == user_id,
            Content.content_type.in_(["TEXT", "URL", "FILE", "IMAGE"]),
            Analysis.requested_by == user_id,
        )
    ).first()
    if row is None:
        raise HTTPException(404, "Contenido no disponible")
    return record_data(*row)
