from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.router import current_user, db_session
from app.models import (
    Analysis,
    AnalysisAssignment,
    AnalysisDecision,
    AuditLog,
    ExplanationReview,
    Feedback,
    FeedbackResponse,
    User,
)

router = APIRouter(prefix="/api/v1/analyses", tags=["HU-25"])


def _scope(session: Session, analysis_id: UUID, user: User):
    row = session.execute(select(Analysis, User).join(User, User.id == Analysis.requested_by).where(Analysis.id == analysis_id)).first()
    if row is None:
        raise HTTPException(404, "Análisis no disponible")
    analysis, owner = row
    allowed = user.role == "ADMIN" or (user.role == "VERIFIER" and owner.id == user.id) or (user.role == "SUPERVISOR" and owner.supervisor_id == user.id)
    if not allowed:
        raise HTTPException(404, "Análisis no disponible")
    return analysis


def _event(created_at, event_type, action, source, analysis_id, reference_type, reference_id, actor_id=None, actor_email=None, details=None):
    return {
        "created_at": created_at,
        "event_type": event_type,
        "action": action,
        "source": source,
        "analysis_id": analysis_id,
        "reference_type": reference_type,
        "reference_id": reference_id,
        "actor_id": actor_id,
        "actor_email": actor_email,
        "details": details or {},
    }


@router.get("/{analysis_id}/history")
def history(analysis_id: UUID, user: User = Depends(current_user), session: Session = Depends(db_session)):
    analysis = _scope(session, analysis_id, user)
    events = [_event(analysis.created_at, "SYSTEM", "ANALYSIS_CREATED", "SYSTEM", analysis.id, "analysis", analysis.id)]
    if analysis.normalization_status == "VALID":
        events.append(_event(analysis.normalization_checked_at or analysis.completed_at or analysis.created_at, "AUTOMATIC_RESULT", "AUTOMATIC_RESULT_PERSISTED", "SYSTEM", analysis.id, "analysis", analysis.id, details={"model_name": analysis.model_name, "prompt_version": analysis.prompt_version}))
    users = {item.id: item for item in session.scalars(select(User)).all()}
    for row in session.scalars(select(AnalysisDecision).where(AnalysisDecision.analysis_id == analysis.id)).all():
        actor = users.get(row.author_id)
        events.append(_event(row.created_at, "HUMAN_DECISION", row.decision, "HU-22", analysis.id, "analysis_decision", row.id, row.author_id, actor.email if actor else None, {"corrected_priority": row.corrected_priority, "justification": row.justification}))
    for row in session.scalars(select(ExplanationReview).where(ExplanationReview.analysis_id == analysis.id)).all():
        actor = users.get(row.author_id)
        events.append(_event(row.created_at, "EXPLANATION_REVIEW", row.assessment, "HU-23", analysis.id, "explanation_review", row.id, row.author_id, actor.email if actor else None, {"revised_explanation": row.revised_explanation}))
    feedback = session.scalars(select(Feedback).where(Feedback.analysis_id == analysis.id, Feedback.decision == "COMMENT")).all()
    for row in feedback:
        actor = users.get(row.author_id)
        events.append(_event(row.created_at, "FEEDBACK", "COMMENT", "HU-24", analysis.id, "feedback", row.id, row.author_id, actor.email if actor else None, {"comment": row.comment, "version_no": row.version_no}))
        for reply in session.scalars(select(FeedbackResponse).where(FeedbackResponse.feedback_id == row.id)).all():
            responder = users.get(reply.responder_id)
            events.append(_event(reply.created_at, "FEEDBACK_RESPONSE", "RESPONSE", "HU-24", analysis.id, "feedback_response", reply.id, reply.responder_id, responder.email if responder else None, {"feedback_id": row.id, "response": reply.response}))
    for row in session.scalars(select(AnalysisAssignment).where(AnalysisAssignment.analysis_id == analysis.id)).all():
        actor = users.get(row.assigned_by)
        assignee = users.get(row.assigned_to)
        events.append(_event(row.assigned_at, "ASSIGNMENT", "ASSIGNED", "ASSIGNMENT", analysis.id, "analysis_assignment", row.id, row.assigned_by, actor.email if actor else None, {"assigned_to": row.assigned_to, "assigned_to_email": assignee.email if assignee else None, "ended_at": row.ended_at}))
        if row.ended_at:
            events.append(_event(row.ended_at, "ASSIGNMENT", "ASSIGNMENT_ENDED", "ASSIGNMENT", analysis.id, "analysis_assignment", row.id, row.assigned_by, actor.email if actor else None))
    for row in session.scalars(select(AuditLog).where(AuditLog.entity_type == "analysis", AuditLog.entity_id == analysis.id)).all():
        actor = users.get(row.user_id)
        events.append(_event(row.created_at, "AUDIT", row.action, "AUDIT_LOG", analysis.id, "audit_log", row.id, row.user_id, actor.email if actor else None, row.details))
    events.sort(key=lambda item: (item["created_at"], item["event_type"], str(item["reference_id"])))
    return {"items": events}
