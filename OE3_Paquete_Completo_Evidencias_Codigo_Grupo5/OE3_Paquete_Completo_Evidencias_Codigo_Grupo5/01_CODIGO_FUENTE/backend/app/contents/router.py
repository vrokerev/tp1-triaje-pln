from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import check_origin, current_user, db_session
from app.contents.context import CONTEXT_LIMITS
from app.contents.schemas import (
    ContentRecord,
    ExtractionResult,
    RegistrationResult,
    TextInput,
    UrlInput,
    UrlRegistration,
)
from app.contents.service import get_content, register_text
from app.models import User

router = APIRouter(prefix="/api/v1/contents", tags=["HU-07"])


def require_verifier(user: User = Depends(current_user)):
    if user.role != "VERIFIER":
        raise HTTPException(403, "Esta operación requiere el rol Verificador")
    return user


@router.post("/url/extract", response_model=ExtractionResult, dependencies=[Depends(check_origin)])
def extract_url(data: UrlInput, request: Request, user: User = Depends(require_verifier)):
    result = request.app.state.link_extractor.extract(data.source_url)
    if result["status"] == "READY":
        result["extraction_receipt"] = request.app.state.extraction_receipts.issue(
            user.id, data.source_url, result["text"]
        )
    return result


@router.post(
    "/url",
    response_model=RegistrationResult,
    status_code=201,
    responses={200: {"model": RegistrationResult}},
    dependencies=[Depends(check_origin)],
)
def create_url(
    data: UrlRegistration,
    request: Request,
    response: Response,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    try:
        result = register_text(
            session,
            user.id,
            data.idempotency_key,
            data.raw_text,
            data.source_url,
            data.text_origin,
            lambda: request.app.state.extraction_receipts.verify(
                data.extraction_receipt, user.id, data.source_url, data.raw_text
            ),
            context=data.model_dump(include=set(CONTEXT_LIMITS)),
        )
        response.status_code = 200 if result["replayed"] else 201
        return result
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            503, "No se pudo confirmar el registro. Conserve URL y texto y reintente."
        ) from None


@router.post(
    "/text",
    response_model=RegistrationResult,
    status_code=201,
    responses={200: {"model": RegistrationResult}},
    dependencies=[Depends(check_origin)],
)
def create_text(
    data: TextInput,
    response: Response,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    try:
        result = register_text(
            session,
            user.id,
            data.idempotency_key,
            data.raw_text,
            context=data.model_dump(include=set(CONTEXT_LIMITS)),
        )
        response.status_code = 200 if result["replayed"] else 201
        return result
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            503,
            "No se pudo confirmar el registro. Conserve el texto y reintente la misma solicitud.",
        ) from None


@router.get("/{content_id}", response_model=ContentRecord)
def read_text(
    content_id: UUID, user: User = Depends(require_verifier), session: Session = Depends(db_session)
):
    try:
        return get_content(session, user.id, content_id)
    except SQLAlchemyError:
        raise HTTPException(
            503, "No se pudo consultar el contenido. Inténtelo nuevamente."
        ) from None
