from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import check_origin, current_user, db_session
from app.contents.schemas import ContentRecord, RegistrationResult, TextInput
from app.contents.service import get_content, register_text
from app.models import User

router = APIRouter(prefix="/api/v1/contents", tags=["HU-07"])


def require_verifier(user: User = Depends(current_user)):
    if user.role != "VERIFIER":
        raise HTTPException(403, "Esta operación requiere el rol Verificador")
    return user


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
        result = register_text(session, user.id, data.idempotency_key, data.raw_text)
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
