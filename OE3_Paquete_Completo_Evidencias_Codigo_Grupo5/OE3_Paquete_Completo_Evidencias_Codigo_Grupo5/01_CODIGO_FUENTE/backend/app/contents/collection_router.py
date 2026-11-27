"""Minimal HU-06 read-only collections; no editorial history, filters or assignments."""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.router import db_session
from app.contents.router import require_verifier
from app.contents.schemas import AnalysisReference
from app.inference.priority import priority_presentation
from app.inference.score import score_presentation
from app.models import Analysis, Content, User

router = APIRouter(prefix="/api/v1/analyses", tags=["HU-06"])


class CollectionItem(AnalysisReference):
    transport_status: str
    normalization_status: str


class CollectionPage(BaseModel):
    items: list[CollectionItem]
    page: int
    page_size: int
    total: int
    priority_counts: dict[str, int]


@router.get("/records", response_model=CollectionPage)
def records(
    page: int = Query(default=1, ge=1, le=100000),
    page_size: int = Query(default=10, ge=1, le=50),
    user: User = Depends(require_verifier),
    session: Session = Depends(db_session),
):
    scope = (Analysis.requested_by == user.id, Content.created_by == user.id)
    try:
        scoped = (
            select(
                Analysis.id,
                Analysis.priority_level,
                Analysis.normalization_status,
                Analysis.request_status,
            )
            .join(Content, Analysis.content_id == Content.id)
            .where(*scope)
            .cte("owned")
        )
        count_expressions = {
            level: func.count(scoped.c.id).filter(
                scoped.c.priority_level == level,
                scoped.c.normalization_status == "VALID",
                scoped.c.request_status == "PERSISTED",
            ).label(level)
            for level in ("HIGH", "MEDIUM", "LOW")
        }
        summary = session.execute(
            select(
                func.count(scoped.c.id).label("total"),
                *count_expressions.values(),
            )
        ).one()
        paged = (
            select(Analysis.id)
            .where(Analysis.id.in_(select(scoped.c.id)))
            .order_by(Analysis.created_at.desc(), Analysis.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
            .subquery()
        )
        # A count row survives even when the requested page is empty.
        result = session.execute(
            select(Analysis, Content)
            .select_from(Analysis)
            .outerjoin(Content, Content.id == Analysis.content_id)
            .where(Analysis.id.in_(select(paged.c.id)))
            .order_by(Analysis.created_at.desc(), Analysis.id.desc())
        ).all()
        items = [
            CollectionItem(
                content_id=content.id,
                analysis_id=case.id,
                analysis_code=case.formal_code,
                analysis_created_at=case.created_at,
                analysis_status=case.request_status,
                content_type=content.content_type,
                transport_status=case.inference_status or "NOT_STARTED",
                normalization_status=case.normalization_status or "NOT_STARTED",
                **priority_presentation(case),
                **score_presentation(case),
            )
            for case, content in result
            if case is not None
        ]
        return CollectionPage(
            items=items,
            page=page,
            page_size=page_size,
            total=summary.total,
            priority_counts={level: getattr(summary, level) for level in count_expressions},
        )
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            503, "No se pudieron consultar los registros. Intente nuevamente."
        ) from None
