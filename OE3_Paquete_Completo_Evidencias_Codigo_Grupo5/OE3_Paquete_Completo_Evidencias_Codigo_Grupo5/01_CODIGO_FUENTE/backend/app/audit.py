from uuid import UUID

from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit(session: Session, *, action: str, entity_type: str, entity_id: UUID | None = None, user_id: UUID | None = None, details: dict | None = None):
    row = AuditLog(user_id=user_id, entity_type=entity_type, entity_id=entity_id, action=action, details=details or {})
    session.add(row)
    return row
