from urllib.parse import quote
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, Response, UploadFile
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import check_origin, db_session
from app.contents.context import ContentContextInput
from app.contents.files import owned_file, register_file
from app.contents.router import require_verifier
from app.contents.schemas import RegistrationResult
from app.models import User

router = APIRouter(prefix="/api/v1/contents", tags=["HU-09"])


async def strict_upload_fields(request: Request):
    form = await request.form()
    if set(form.keys()) - {"file", "idempotency_key", "context_json"}:
        raise HTTPException(
            422,
            "La carga admite archivo, clave y contexto. El código y las fechas los genera el servidor.",
        )


def file_context(
    context_json: str | None = Form(default=None, max_length=50000),
):
    try:
        # Multipart browsers canonicalize bare text newlines to CRLF. JSON escapes
        # preserve the exact four values; storage still uses independent SQL columns.
        return (
            ContentContextInput.model_validate_json(context_json)
            if context_json is not None
            else ContentContextInput()
        )
    except ValidationError:
        raise HTTPException(
            422, "Revise los campos de contexto, sus límites y caracteres válidos."
        ) from None


@router.get("/file-options")
def file_options(request: Request, user: User = Depends(require_verifier)):
    return {
        "max_bytes": request.app.state.settings.file_max_bytes,
        "extensions": [".pdf", ".docx", ".jpg", ".jpeg", ".png"],
    }


@router.post(
    "/file",
    response_model=RegistrationResult,
    status_code=201,
    responses={200: {"model": RegistrationResult}},
    dependencies=[Depends(check_origin), Depends(strict_upload_fields)],
)
def create_file(
    request: Request,
    response: Response,
    file: UploadFile = File(...),
    idempotency_key: UUID = Form(...),
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
    context: ContentContextInput = Depends(file_context),
):
    data = bytearray()
    try:
        while chunk := file.file.read(65536):
            data.extend(chunk)
            if len(data) > request.app.state.settings.file_max_bytes:
                raise HTTPException(413, "El archivo supera el tamaño máximo configurado.")
        result = register_file(
            session,
            request.app.state.object_store,
            user.id,
            idempotency_key,
            file.filename,
            file.content_type,
            bytes(data),
            context=context.model_dump(),
        )
        response.status_code = 200 if result["replayed"] else 201
        return result
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            503, "No se pudo confirmar el adjunto. Conserve la selección y reintente."
        ) from None
    finally:
        file.file.close()


@router.get("/{content_id}/file")
def download_file(
    content_id: UUID,
    request: Request,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    try:
        content = owned_file(session, user.id, content_id)
        data = request.app.state.object_store.read(
            content.storage_uri, content.size_bytes, content.file_sha256
        )
        return Response(
            data,
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": "attachment; filename=contenido; filename*=UTF-8''"
                + quote(content.original_filename, safe=""),
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "sandbox; default-src 'none'",
            },
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "No se pudo recuperar el archivo. Intente nuevamente.") from None
