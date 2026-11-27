from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import check_origin, db_session
from app.contents.router import require_verifier
from app.inference import normalization_service, service
from app.inference.schemas import InferenceState, NormalizedResult, TechnicalResult
from app.models import User

router = APIRouter(prefix="/api/v1/analyses", tags=["HU-12"])


class RunInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


@router.post(
    "/{analysis_id}/run", response_model=InferenceState, dependencies=[Depends(check_origin)]
)
async def run(
    analysis_id: UUID,
    data: RunInput,
    request: Request,
    response: Response,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    user_id = user.id
    session.close()  # Close auth transaction before awaiting any provider network activity.
    try:
        result, status = await service.run(
            request.app.state.engine, request.app.state.inference_provider, analysis_id, user_id
        )
        response.status_code = status
        return result
    except SQLAlchemyError:
        raise HTTPException(
            503, "No se pudo consultar o guardar el estado de PLN. El caso se conserva."
        ) from None


@router.post(
    "/{analysis_id}/retry", response_model=InferenceState, dependencies=[Depends(check_origin)]
)
async def retry(
    analysis_id: UUID,
    data: RunInput,
    request: Request,
    response: Response,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    user_id = user.id
    session.close()
    try:
        result, status = await service.retry(
            request.app.state.engine, request.app.state.inference_provider, analysis_id, user_id
        )
        response.status_code = status
        return result
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar o guardar el reintento de PLN.") from None


@router.get("/{analysis_id}/status", response_model=InferenceState)
def status(
    analysis_id: UUID,
    request: Request,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    try:
        return service.get_status(
            request.app.state.engine, request.app.state.inference_provider, analysis_id, user.id
        )
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar el estado de PLN.") from None


@router.get("/{analysis_id}/technical-result", response_model=TechnicalResult)
def result(analysis_id: UUID, request: Request, user: User = Depends(require_verifier)):
    try:
        return service.get_status(
            request.app.state.engine,
            request.app.state.inference_provider,
            analysis_id,
            user.id,
            result=True,
        )
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar la respuesta técnica.") from None


@router.post(
    "/{analysis_id}/normalize", response_model=InferenceState, dependencies=[Depends(check_origin)]
)
def normalize(
    analysis_id: UUID,
    data: RunInput,
    request: Request,
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    user_id = user.id
    session.close()
    try:
        normalization_service.normalize(request.app.state.engine, analysis_id, user_id)
        return service.get_status(
            request.app.state.engine, request.app.state.inference_provider, analysis_id, user_id
        )
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar o guardar la normalización.") from None


@router.get("/{analysis_id}/normalized-result", response_model=NormalizedResult)
def normalized_result(analysis_id: UUID, request: Request, user: User = Depends(require_verifier)):
    try:
        return normalization_service.get_result(request.app.state.engine, analysis_id, user.id)
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar el resultado estructurado.") from None
