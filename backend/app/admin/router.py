from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, aliased

from app.admin.service import ROLE_CHANGE, change_role, user_summary
from app.admin.supervision import assign_supervisor, list_supervision
from app.auth.router import check_origin, current_user, db_session
from app.models import Analysis, AuditLog, User

router = APIRouter(prefix="/api/v1/users", tags=["HU-04"])
Role = Literal["VERIFIER", "SUPERVISOR", "ADMIN"]


class RoleInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    role: Role
    expected_role: Role | None = None


class SupervisorInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    supervisor_id: UUID
    # Obligatorio aunque sea null: evita sobrescribir una relación que cambió entretanto.
    expected_supervisor_id: UUID | None


def require_admin(user: User = Depends(current_user)):
    if user.role != "ADMIN":
        raise HTTPException(403, "Solo un administrador puede consultar o modificar usuarios")
    return user


@router.get("/audit", tags=["HU-28"])
def audit_events(limit: int = Query(100, ge=1, le=500), actor: User = Depends(require_admin), session: Session = Depends(db_session)):
    author = aliased(User)
    query = select(AuditLog, author.email).outerjoin(author, AuditLog.user_id == author.id).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    return [{"id": event.id, "action": event.action, "entity_type": event.entity_type, "entity_id": event.entity_id, "user_id": event.user_id, "user_email": email, "created_at": event.created_at, "details": event.details} for event, email in session.execute(query)]


@router.get("/metrics", tags=["HU-29"])
def metrics(actor: User = Depends(require_admin), session: Session = Depends(db_session)):
    analysis_total = session.scalar(select(func.count(Analysis.id))) or 0
    by_request = dict(session.execute(select(Analysis.request_status, func.count(Analysis.id)).group_by(Analysis.request_status)).all())
    by_transport = dict(session.execute(select(Analysis.inference_status, func.count(Analysis.id)).group_by(Analysis.inference_status)).all())
    user_total = session.scalar(select(func.count(User.id))) or 0
    active = session.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    inactive = session.scalar(select(func.count(User.id)).where(User.is_active.is_(False))) or 0
    roles = dict(session.execute(select(User.role, func.count(User.id)).group_by(User.role)).all())
    return {"analyses": {"total": analysis_total, "by_request_status": by_request, "by_inference_status": by_transport}, "users": {"total": user_total, "active": active, "inactive": inactive, "by_role": roles}}


@router.get("/supervision", tags=["HU-05"])
def get_supervision(actor: User = Depends(require_admin), session: Session = Depends(db_session)):
    return list_supervision(session)


@router.patch("/{user_id}/supervisor", tags=["HU-05"], dependencies=[Depends(check_origin)])
def update_supervisor(
    user_id: UUID,
    data: SupervisorInput,
    actor: User = Depends(require_admin),
    session: Session = Depends(db_session),
):
    try:
        return assign_supervisor(
            session, actor.id, user_id, data.supervisor_id, data.expected_supervisor_id
        )
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(503, "No se pudo guardar la relación. Inténtelo nuevamente.") from None


@router.get("")
def list_users(actor: User = Depends(require_admin), session: Session = Depends(db_session)):
    return [
        user_summary(user) for user in session.scalars(select(User).order_by(User.email, User.id))
    ]


@router.patch("/{user_id}/role", dependencies=[Depends(check_origin)])
def update_role(
    user_id: UUID,
    data: RoleInput,
    actor: User = Depends(require_admin),
    session: Session = Depends(db_session),
):
    try:
        return change_role(session, actor.id, user_id, data.role, data.expected_role)
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(
            503, "No se pudo guardar el cambio de rol. Inténtelo nuevamente."
        ) from None


@router.get("/role-history")
def role_history(
    user_id: UUID | None = None,
    limit: int = Query(100, ge=1, le=100),
    actor: User = Depends(require_admin),
    session: Session = Depends(db_session),
):
    author, target = aliased(User), aliased(User)
    query = (
        select(AuditLog, author.email, target.email)
        .outerjoin(author, AuditLog.user_id == author.id)
        .outerjoin(target, AuditLog.entity_id == target.id)
        .where(AuditLog.action == ROLE_CHANGE, AuditLog.entity_type == "user")
    )
    if user_id:
        query = query.where(AuditLog.entity_id == user_id)
    return [
        {
            "id": str(event.id),
            "actor_id": str(event.user_id),
            "actor_email": actor_email,
            "user_id": str(event.entity_id),
            "user_email": target_email,
            "old_role": event.details.get("old_role"),
            "new_role": event.details.get("new_role"),
            "created_at": event.created_at.isoformat(),
        }
        for event, actor_email, target_email in session.execute(
            query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
        )
    ]
