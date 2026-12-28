import uuid
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import User
from app.schemas.offerings import OfferingCreateRequest, OfferingPublicOut, OfferingUpdateRequest
from app.security.dependencies import require_roles
from app.services import offering_service

router = APIRouter(tags=["Offerings"])


@router.get("/offerings", response_model=List[OfferingPublicOut])
def list_public_offerings(db: Session = Depends(get_db)) -> List[OfferingPublicOut]:
    return offering_service.list_offerings(db, active_only=True)


@router.get("/offerings/{offering_id}", response_model=OfferingPublicOut)
def get_public_offering(offering_id: uuid.UUID, db: Session = Depends(get_db)) -> OfferingPublicOut:
    return offering_service.get_offering_detail(db, offering_id, active_only=True)


@router.get(
    "/manufacturer/offerings",
    response_model=List[OfferingPublicOut],
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def list_manufacturer_offerings(db: Session = Depends(get_db)) -> List[OfferingPublicOut]:
    return offering_service.list_offerings(db, active_only=False)


@router.post("/manufacturer/offerings", response_model=OfferingPublicOut)
def create_manufacturer_offering(
    payload: OfferingCreateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> OfferingPublicOut:
    return offering_service.create_offering(db, actor, payload)


@router.patch("/manufacturer/offerings/{offering_id}", response_model=OfferingPublicOut)
def update_manufacturer_offering(
    offering_id: uuid.UUID,
    payload: OfferingUpdateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> OfferingPublicOut:
    return offering_service.update_offering(db, actor, offering_id, payload)
