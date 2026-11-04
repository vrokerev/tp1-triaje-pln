from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.auth.roles import ROLES
from app.models import AuditLog, User

ROLE_CHANGE = "USER_ROLE_CHANGED"


def lock_user_roles(session: Session):
    # Serializa cambios, incluso en distintas instancias, sin bloquear SELECT ordinarios.
    session.execute(text("LOCK TABLE users IN SHARE ROW EXCLUSIVE MODE"))


def user_summary(user: User):
    return {
        "id": str(user.id),
        "email": user.email,
        "role": user.role,
        "role_label": ROLES[user.role],
        "is_active": user.is_active,
        "is_demo": user.is_demo,
    }


def current_admin(session: Session, actor_id: UUID):
    actor = session.get(User, actor_id, populate_existing=True)
    if actor is None or not actor.is_active or actor.role != "ADMIN":
        raise HTTPException(403, "Solo un administrador puede modificar usuarios")
    return actor


def change_role(
    session: Session, actor_id: UUID, user_id: UUID, role: str, expected_role: str | None
):
    lock_user_roles(session)
    actor = current_admin(session, actor_id)
    target = session.get(User, user_id, populate_existing=True)
    if target is None:
        raise HTTPException(404, "Usuario no encontrado")
    if target.role == role:
        return {"user": user_summary(target), "changed": False}
    if expected_role is not None and target.role != expected_role:
        raise HTTPException(
            409, "El rol cambió desde su consulta. Actualice la lista e inténtelo nuevamente."
        )
    if target.role == "ADMIN" and target.is_active and role != "ADMIN":
        count = session.scalar(
            select(func.count(User.id)).where(User.role == "ADMIN", User.is_active.is_(True))
        )
        if count <= 1:
            raise HTTPException(409, "Debe conservar al menos un administrador activo")
    # HU-04 conserva vínculos gestionados por HU-05; no los elimina al cambiar roles.
    if target.supervisor_id is not None and role != "VERIFIER":
        raise HTTPException(
            409, "El usuario tiene una relación de supervisión vigente; no se modificó su rol"
        )
    if (
        target.role == "SUPERVISOR"
        and role != "SUPERVISOR"
        and session.scalar(select(User.id).where(User.supervisor_id == target.id).limit(1))
    ):
        raise HTTPException(
            409, "El supervisor tiene verificadores asociados; no se modificó su rol"
        )
    previous = target.role
    target.role = role
    session.add(
        AuditLog(
            user_id=actor.id,
            entity_type="user",
            entity_id=target.id,
            action=ROLE_CHANGE,
            details={"old_role": previous, "new_role": role},
        )
    )
    session.flush()
    result = {"user": user_summary(target), "changed": True}
    session.commit()
    return result
