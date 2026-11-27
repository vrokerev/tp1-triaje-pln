from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.auth.router import current_user, db_session
from app.models import Analysis, Feedback, FeedbackResponse, User

router = APIRouter(prefix="/api/v1", tags=["HU-24"])


class FeedbackInput(BaseModel):
    comment: str = Field(min_length=1, max_length=4000)


class ResponseInput(BaseModel):
    response: str = Field(min_length=1, max_length=4000)


def _analysis_scope(session: Session, analysis_id: UUID, user: User):
    row = session.execute(
        select(Analysis, User)
        .join(User, User.id == Analysis.requested_by)
        .where(Analysis.id == analysis_id)
    ).first()
    if row is None:
        raise HTTPException(404, "Análisis no disponible")
    analysis, owner = row
    allowed = user.role == "ADMIN" or (user.role == "VERIFIER" and owner.id == user.id) or (
        user.role == "SUPERVISOR" and owner.supervisor_id == user.id
    )
    if not allowed:
        raise HTTPException(404, "Análisis no disponible")
    return analysis, owner


def _response_item(row):
    return {
        "id": row.id,
        "author_id": row.responder_id,
        "created_at": row.created_at,
        "response": row.response,
    }


def _feedback_item(row, responses):
    return {
        "id": row.id,
        "analysis_id": row.analysis_id,
        "author_id": row.author_id,
        "created_at": row.created_at,
        "comment": row.comment,
        "version_no": row.version_no,
        "responses": [_response_item(response) for response in responses],
    }


@router.get("/analyses/{analysis_id}/feedback")
def list_feedback(analysis_id: UUID, user: User = Depends(current_user), session: Session = Depends(db_session)):
    _analysis_scope(session, analysis_id, user)
    rows = session.scalars(
        select(Feedback).where(Feedback.analysis_id == analysis_id, Feedback.decision == "COMMENT").order_by(Feedback.version_no)
    ).all()
    response_rows = session.scalars(
        select(FeedbackResponse).join(Feedback).where(Feedback.analysis_id == analysis_id).order_by(FeedbackResponse.created_at)
    ).all()
    by_feedback = {}
    for response in response_rows:
        by_feedback.setdefault(response.feedback_id, []).append(response)
    return {"items": [_feedback_item(row, by_feedback.get(row.id, [])) for row in rows]}


@router.post("/analyses/{analysis_id}/feedback", status_code=201)
def create_feedback(analysis_id: UUID, data: FeedbackInput, user: User = Depends(current_user), session: Session = Depends(db_session)):
    analysis, _ = _analysis_scope(session, analysis_id, user)
    comment = data.comment.strip()
    if not comment:
        raise HTTPException(422, "El comentario no puede estar vacío")
    locked = session.scalar(select(Analysis).where(Analysis.id == analysis.id).with_for_update())
    next_version = session.scalar(select(func.coalesce(func.max(Feedback.version_no), 0) + 1).where(Feedback.analysis_id == analysis.id))
    row = Feedback(analysis_id=locked.id, author_id=user.id, version_no=next_version, decision="COMMENT", comment=comment)
    session.add(row)
    session.flush()
    record_audit(session, action="FEEDBACK_CREATED", entity_type="feedback", entity_id=row.id, user_id=user.id, details={"analysis_id": str(analysis_id), "result": "RECORDED"})
    session.commit()
    return {"id": row.id, "version_no": row.version_no, "created_at": row.created_at}


@router.post("/feedback/{feedback_id}/responses", status_code=201)
def create_response(feedback_id: UUID, data: ResponseInput, user: User = Depends(current_user), session: Session = Depends(db_session)):
    row = session.scalar(select(Feedback).where(Feedback.id == feedback_id))
    if row is None:
        raise HTTPException(404, "Comentario no disponible")
    if user.role != "SUPERVISOR" and user.role != "ADMIN":
        raise HTTPException(403, "Solo un Supervisor/Editor autorizado puede responder")
    _analysis_scope(session, row.analysis_id, user)
    response_text = data.response.strip()
    if not response_text:
        raise HTTPException(422, "La respuesta no puede estar vacía")
    response = FeedbackResponse(feedback_id=row.id, responder_id=user.id, response=response_text)
    session.add(response)
    session.flush()
    record_audit(session, action="FEEDBACK_RESPONSE_CREATED", entity_type="feedback_response", entity_id=response.id, user_id=user.id, details={"feedback_id": str(row.id), "result": "RECORDED"})
    session.commit()
    return {"id": response.id, "feedback_id": response.feedback_id, "created_at": response.created_at}
