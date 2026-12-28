import uuid
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.timezone import utc_now
from app.models.audit import AuditEvent


def record_audit_event(
    db: Session,
    *,
    actor_user_id: Optional[uuid.UUID],
    entity_type: str,
    entity_id: str | uuid.UUID,
    action: str,
    summary: str,
    details: Optional[Dict[str, Any]] = None,
) -> AuditEvent:
    """Append an immutable audit event within the caller's database transaction."""
    event = AuditEvent(
        actor_user_id=actor_user_id,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        summary=summary,
        details_json=details,
        occurred_at=utc_now(),
    )
    db.add(event)
    return event
