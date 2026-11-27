from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.auth.router import db_session
from app.contents.router import require_verifier
from app.inference.service import owned
from app.models import AnalysisDecision, ExplanationReview, User

router = APIRouter(prefix="/api/v1/analyses", tags=["HU-22", "HU-23"])

class DecisionIn(BaseModel):
    idempotency_key: UUID
    decision: str
    corrected_priority: str | None = None
    justification: str | None = None

class ExplanationReviewIn(BaseModel):
    idempotency_key: UUID
    assessment: str
    revised_explanation: str | None = None

def _text(value):
    return value.strip() if value else None

@router.get("/{analysis_id}/decisions")
def decisions(analysis_id: UUID, user: User = Depends(require_verifier), session: Session = Depends(db_session)):
    owned(session, analysis_id, user.id)
    rows = session.scalars(select(AnalysisDecision).where(AnalysisDecision.analysis_id == analysis_id).order_by(AnalysisDecision.created_at)).all()
    return {"items": [{"id": r.id, "decision": r.decision, "corrected_priority": r.corrected_priority, "justification": r.justification, "author_id": r.author_id, "created_at": r.created_at} for r in rows]}

@router.post("/{analysis_id}/decisions", status_code=201)
def create_decision(analysis_id: UUID, data: DecisionIn, user: User = Depends(require_verifier), session: Session = Depends(db_session)):
    owned(session, analysis_id, user.id)
    if data.decision not in {"CONFIRM", "ADJUST", "DISCARD"} or (data.decision == "ADJUST" and (data.corrected_priority not in {"LOW", "MEDIUM", "HIGH"} or not _text(data.justification))):
        raise HTTPException(422, "Ajuste requiere prioridad corregida y justificación no vacía")
    existing = session.scalar(select(AnalysisDecision).where(AnalysisDecision.idempotency_key == data.idempotency_key))
    if existing:
        if existing.analysis_id != analysis_id or existing.decision != data.decision:
            raise HTTPException(409, "La clave de idempotencia ya fue utilizada con otra solicitud")
        return {"id": existing.id, "replayed": True}
    row = AnalysisDecision(analysis_id=analysis_id, author_id=user.id, idempotency_key=data.idempotency_key, decision=data.decision, corrected_priority=data.corrected_priority, justification=_text(data.justification))
    session.add(row)
    session.flush()
    record_audit(session, action=f"DECISION_{data.decision}", entity_type="analysis_decision", entity_id=row.id, user_id=user.id, details={"analysis_id": str(analysis_id), "result": "RECORDED"})
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "La solicitud ya fue registrada") from None
    return {"id": row.id, "replayed": False}

@router.get("/{analysis_id}/explanation-reviews")
def explanation_reviews(analysis_id: UUID, user: User = Depends(require_verifier), session: Session = Depends(db_session)):
    owned(session, analysis_id, user.id)
    rows = session.scalars(select(ExplanationReview).where(ExplanationReview.analysis_id == analysis_id).order_by(ExplanationReview.created_at)).all()
    return {"items": [{"id": r.id, "assessment": r.assessment, "revised_explanation": r.revised_explanation, "author_id": r.author_id, "created_at": r.created_at} for r in rows]}

@router.post("/{analysis_id}/explanation-reviews", status_code=201)
def create_explanation_review(analysis_id: UUID, data: ExplanationReviewIn, user: User = Depends(require_verifier), session: Session = Depends(db_session)):
    owned(session, analysis_id, user.id)
    revised = _text(data.revised_explanation)
    if data.assessment not in {"ADEQUATE", "CORRECTION"} or (data.assessment == "CORRECTION" and not revised):
        raise HTTPException(422, "La corrección requiere una explicación u observación no vacía")
    existing = session.scalar(select(ExplanationReview).where(ExplanationReview.idempotency_key == data.idempotency_key))
    if existing:
        if existing.analysis_id != analysis_id or existing.assessment != data.assessment:
            raise HTTPException(409, "La clave de idempotencia ya fue utilizada con otra solicitud")
        return {"id": existing.id, "replayed": True}
    row = ExplanationReview(analysis_id=analysis_id, author_id=user.id, idempotency_key=data.idempotency_key, assessment=data.assessment, revised_explanation=revised)
    session.add(row)
    session.flush()
    record_audit(session, action=f"EXPLANATION_{data.assessment}", entity_type="explanation_review", entity_id=row.id, user_id=user.id, details={"analysis_id": str(analysis_id), "result": "RECORDED"})
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "La solicitud ya fue registrada") from None
    return {"id": row.id, "replayed": False}
