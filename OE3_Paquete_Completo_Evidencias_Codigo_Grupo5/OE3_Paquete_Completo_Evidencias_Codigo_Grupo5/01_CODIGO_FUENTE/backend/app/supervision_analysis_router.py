from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.audit import record_audit
from app.auth.router import current_user, db_session
from app.models import Analysis, AnalysisAssignment, Content, User

router = APIRouter(prefix="/api/v1/supervision", tags=["HU-26", "HU-27"])


class AssignmentInput(BaseModel):
    verifier_id: UUID
    expected_assignee_id: UUID | None = None


def _manager(user: User):
    if user.role not in {"SUPERVISOR", "ADMIN"}:
        raise HTTPException(403, "Esta operación requiere Supervisor/Editor")


def _scope_query(user: User):
    owner = aliased(User)
    query = select(Analysis, Content, owner).join(Content, Content.id == Analysis.content_id).join(owner, owner.id == Analysis.requested_by)
    if user.role == "SUPERVISOR":
        query = query.where(owner.supervisor_id == user.id)
    return query


def _case_scope(session: Session, user: User, analysis_id: UUID, lock=False):
    query = _scope_query(user).where(Analysis.id == analysis_id)
    row = session.execute(query.with_for_update(of=Analysis) if lock else query).first()
    if not row:
        raise HTTPException(404, "Análisis no disponible para este ámbito")
    return row


def _assignment(session: Session, analysis_id: UUID):
    return session.scalar(select(AnalysisAssignment).where(AnalysisAssignment.analysis_id == analysis_id, AnalysisAssignment.ended_at.is_(None)))


def _row(session: Session, case, content, owner):
    current = _assignment(session, case.id)
    assignee = session.get(User, current.assigned_to) if current else None
    category = "UNASSIGNED" if current is None else "OBSERVED" if case.review_status == "OBSERVED" else "IN_REVIEW"
    return {"analysis_id": case.id, "analysis_code": case.formal_code, "content_id": content.id, "content_type": content.content_type, "analysis_status": case.request_status, "review_status": case.review_status, "operational_category": category, "owner_id": owner.id, "assignee_id": assignee.id if assignee else None, "assignee_email": assignee.email if assignee else None, "analysis_created_at": case.created_at}


@router.get("/analyses")
def managed_analyses(user: User = Depends(current_user), session: Session = Depends(db_session)):
    _manager(user)
    return {"verifiers": [{"id": row.id, "email": row.email, "is_active": row.is_active} for row in session.scalars(select(User).where(User.role == "VERIFIER", User.is_active.is_(True), User.supervisor_id == user.id if user.role == "SUPERVISOR" else True).order_by(User.email))], "items": [_row(session, case, content, owner) for case, content, owner in session.execute(_scope_query(user).order_by(Analysis.created_at, Analysis.id)).all()]}


@router.post("/analyses/{analysis_id}/assignment", status_code=201)
def assign_analysis(analysis_id: UUID, data: AssignmentInput, user: User = Depends(current_user), session: Session = Depends(db_session)):
    _manager(user)
    case, content, owner = _case_scope(session, user, analysis_id, lock=True)
    verifier = session.get(User, data.verifier_id)
    if verifier is None or verifier.role != "VERIFIER" or not verifier.is_active or (user.role == "SUPERVISOR" and verifier.supervisor_id != user.id):
        raise HTTPException(403, "El verificador no pertenece al ámbito autorizado")
    current = _assignment(session, case.id)
    if current and current.assigned_to == data.verifier_id:
        return {"changed": False, "assignment_id": current.id, "assignee_id": current.assigned_to}
    if current and data.expected_assignee_id != current.assigned_to:
        raise HTTPException(409, "La asignación cambió desde su consulta")
    if current:
        current.ended_at = func.now()
    assignment = AnalysisAssignment(analysis_id=case.id, assigned_by=user.id, assigned_to=verifier.id)
    session.add(assignment)
    session.flush()
    record_audit(session, action="ANALYSIS_REASSIGNED" if current else "ANALYSIS_ASSIGNED", entity_type="analysis_assignment", entity_id=assignment.id, user_id=user.id, details={"analysis_id": str(case.id), "previous_assignee_id": str(current.assigned_to) if current else None, "new_assignee_id": str(verifier.id), "result": "RECORDED"})
    case.assigned_to = verifier.id
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "La asignación cambió desde su consulta") from None
    return {"changed": True, "assignment_id": assignment.id, "assignee_id": verifier.id, "assignee_email": verifier.email}


@router.get("/panel")
def supervision_panel(category: Literal["UNASSIGNED", "IN_REVIEW", "OBSERVED"] | None = None, user: User = Depends(current_user), session: Session = Depends(db_session)):
    _manager(user)
    items = [_row(session, case, content, owner) for case, content, owner in session.execute(_scope_query(user).order_by(Analysis.created_at, Analysis.id)).all()]
    counts = {key: sum(item["operational_category"] == key for item in items) for key in ("UNASSIGNED", "IN_REVIEW", "OBSERVED")}
    return {"counts": counts, "items": [item for item in items if category is None or item["operational_category"] == category]}
