"""HU-11 exact private lookup only; no listing/filtering/processing."""

import re

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import db_session
from app.contents.router import require_verifier
from app.contents.schemas import AnalysisReference
from app.contents.service import record_data
from app.models import Analysis, Content, User

router = APIRouter(prefix="/api/v1/analyses", tags=["HU-11"])


@router.get("/by-code/{code}", response_model=AnalysisReference)
def lookup(
    code: str, user: User = Depends(require_verifier), session: Session = Depends(db_session)
):
    if not re.fullmatch(r"AN-[0-9]{12}", code):
        raise HTTPException(404, "Análisis no disponible")
    try:
        row = session.execute(
            select(Content, Analysis)
            .join(Analysis, Analysis.content_id == Content.id)
            .where(
                Analysis.formal_code == code,
                Analysis.requested_by == user.id,
                Content.created_by == user.id,
            )
        ).first()
        if row is None:
            raise HTTPException(404, "Análisis no disponible")
        return record_data(*row)
    except SQLAlchemyError:
        raise HTTPException(503, "No se pudo consultar el análisis. Intente nuevamente.") from None
