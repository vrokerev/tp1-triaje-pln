"""Jerarquía entre personas HU-05; nunca asigna ni modifica análisis."""

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.admin.service import current_admin, lock_user_roles, user_summary
from app.models import AuditLog, User


def supervision_summary(user: User, users: dict):
    supervisor = users.get(user.supervisor_id)
    return {
        **user_summary(user),
        "supervisor_id": str(user.supervisor_id) if user.supervisor_id else None,
        "supervisor_email": supervisor.email if supervisor else None,
    }


def list_supervision(session: Session):
    # Una sola lectura da un snapshot coherente de roles y relaciones.
    users = list(session.scalars(select(User).order_by(User.email, User.id)))
    by_id = {user.id: user for user in users}
    return {
        "verifiers": [supervision_summary(u, by_id) for u in users if u.role == "VERIFIER"],
        "supervisors": [user_summary(u) for u in users if u.role == "SUPERVISOR"],
    }


def assign_supervisor(
    session: Session,
    actor_id: UUID,
    verifier_id: UUID,
    supervisor_id: UUID,
    expected_supervisor_id: UUID | None,
):
    lock_user_roles(session)
    actor = current_admin(session, actor_id)
    verifier = session.get(User, verifier_id, populate_existing=True)
    if verifier is None:
        raise HTTPException(404, "Verificador no encontrado")
    if verifier.role != "VERIFIER":
        raise HTTPException(422, "Solo se puede asignar supervisor a un Verificador")
    supervisor = session.get(User, supervisor_id, populate_existing=True)
    if supervisor is None:
        raise HTTPException(404, "Supervisor no encontrado")
    if supervisor.id == verifier.id or supervisor.role != "SUPERVISOR":
        raise HTTPException(422, "El supervisor debe tener rol Supervisor/Editor")
    if verifier.supervisor_id == supervisor.id:
        return {
            "verifier": supervision_summary(verifier, {supervisor.id: supervisor}),
            "changed": False,
        }
    if verifier.supervisor_id != expected_supervisor_id:
        raise HTTPException(
            409,
            "La relación cambió desde su consulta. Actualice la jerarquía e inténtelo nuevamente.",
        )
    previous = verifier.supervisor_id
    verifier.supervisor_id = supervisor.id
    session.add(
        AuditLog(
            user_id=actor.id,
            entity_type="user",
            entity_id=verifier.id,
            action="USER_SUPERVISOR_CHANGED",
            details={
                "old_supervisor_id": str(previous) if previous else None,
                "new_supervisor_id": str(supervisor.id),
            },
        )
    )
    session.flush()
    result = {
        "verifier": supervision_summary(verifier, {supervisor.id: supervisor}),
        "changed": True,
    }
    session.commit()
    return result
