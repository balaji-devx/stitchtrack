import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.auth import User
from app.schemas.auth import (
    ManufacturerSettingsOut,
    ManufacturerSettingsUpdate,
    StaffCreateRequest,
    StaffUpdateRolesRequest,
    UserSummary,
)
from app.schemas.common import AuditEventOut
from app.security.dependencies import require_roles
from app.services import auth_service

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/staff", response_model=List[UserSummary], dependencies=[Depends(require_roles("owner_admin"))])
def list_staff(db: Session = Depends(get_db)) -> List[UserSummary]:
    return auth_service.list_staff_users(db)


@router.post("/staff", response_model=UserSummary)
def create_staff(
    payload: StaffCreateRequest,
    actor: User = Depends(require_roles("owner_admin")),
    db: Session = Depends(get_db),
) -> UserSummary:
    return auth_service.create_staff_user(db, actor, payload)


@router.patch("/staff/{user_id}/roles", response_model=UserSummary)
def update_staff_roles(
    user_id: uuid.UUID,
    payload: StaffUpdateRolesRequest,
    actor: User = Depends(require_roles("owner_admin")),
    db: Session = Depends(get_db),
) -> UserSummary:
    return auth_service.update_staff_roles(db, actor, user_id, payload.role_codes, payload.is_active)


@router.get("/settings", response_model=ManufacturerSettingsOut, dependencies=[Depends(require_roles("owner_admin"))])
def get_settings(db: Session = Depends(get_db)) -> ManufacturerSettingsOut:
    return ManufacturerSettingsOut.model_validate(auth_service.get_manufacturer_settings(db))


@router.patch("/settings", response_model=ManufacturerSettingsOut)
def update_settings(
    payload: ManufacturerSettingsUpdate,
    actor: User = Depends(require_roles("owner_admin")),
    db: Session = Depends(get_db),
) -> ManufacturerSettingsOut:
    m = auth_service.update_manufacturer_settings(db, actor, payload)
    return ManufacturerSettingsOut.model_validate(m)


@router.get(
    "/audit-events",
    response_model=List[AuditEventOut],
    dependencies=[Depends(require_roles("owner_admin"))],
)
def list_audit_events(limit: int = 100, db: Session = Depends(get_db)) -> List[AuditEventOut]:
    events = db.query(AuditEvent).order_by(AuditEvent.occurred_at.desc()).limit(min(limit, 300)).all()
    return [
        AuditEventOut(
            id=str(e.id),
            actor_user_id=str(e.actor_user_id) if e.actor_user_id else None,
            entity_type=e.entity_type,
            entity_id=e.entity_id,
            action=e.action,
            summary=e.summary,
            details_json=e.details_json,
            occurred_at=e.occurred_at,
        )
        for e in events
    ]
