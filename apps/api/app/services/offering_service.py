import uuid
from typing import List

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError
from app.models.auth import Manufacturer, User
from app.models.offerings import CompanyOffering, OfferingOption, RequiredOrderField
from app.schemas.offerings import (
    ManufacturerContactOut,
    OfferingCreateRequest,
    OfferingOptionOut,
    OfferingPublicOut,
    OfferingUpdateRequest,
    RequiredOrderFieldOut,
)
from app.services.audit_service import record_audit_event


def _to_offering_out(offering: CompanyOffering, manufacturer: Manufacturer | None) -> OfferingPublicOut:
    contact = (
        ManufacturerContactOut(
            name=manufacturer.name,
            phone=manufacturer.phone,
            email=manufacturer.email,
            address=manufacturer.address,
        )
        if manufacturer
        else None
    )
    return OfferingPublicOut(
        id=offering.id,
        name=offering.name,
        category=offering.category,
        description=offering.description,
        complexity_tier=offering.complexity_tier,
        instructions=offering.instructions,
        is_active=offering.is_active,
        options=[OfferingOptionOut.model_validate(o) for o in offering.options if o.is_active],
        required_fields=[RequiredOrderFieldOut.model_validate(f) for f in offering.required_fields],
        manufacturer_contact=contact,
    )


def list_offerings(db: Session, active_only: bool = True) -> List[OfferingPublicOut]:
    query = db.query(CompanyOffering).options(
        selectinload(CompanyOffering.options),
        selectinload(CompanyOffering.required_fields),
    )
    if active_only:
        query = query.filter(CompanyOffering.is_active.is_(True))
    offerings = query.order_by(CompanyOffering.name.asc()).all()
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    return [_to_offering_out(o, manufacturer) for o in offerings]


def get_offering_detail(db: Session, offering_id: uuid.UUID, active_only: bool = True) -> OfferingPublicOut:
    query = (
        db.query(CompanyOffering)
        .options(
            selectinload(CompanyOffering.options),
            selectinload(CompanyOffering.required_fields),
        )
        .filter(CompanyOffering.id == offering_id)
    )
    if active_only:
        query = query.filter(CompanyOffering.is_active.is_(True))
    offering = query.first()
    if not offering:
        raise NotFoundError("Company offering not found")
    manufacturer = db.get(Manufacturer, offering.manufacturer_id)
    return _to_offering_out(offering, manufacturer)


def create_offering(db: Session, actor: User, payload: OfferingCreateRequest) -> OfferingPublicOut:
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    if not manufacturer:
        raise NotFoundError("Manufacturer configuration not found")

    offering = CompanyOffering(
        manufacturer_id=manufacturer.id,
        name=payload.name.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        complexity_tier=payload.complexity_tier,
        instructions=payload.instructions.strip() if payload.instructions else None,
        is_active=payload.is_active,
        default_workflow_id=payload.default_workflow_id,
    )
    db.add(offering)
    db.flush()

    for opt in payload.options:
        db.add(OfferingOption(offering_id=offering.id, **opt.model_dump()))
    for field in payload.required_fields:
        db.add(RequiredOrderField(offering_id=offering.id, **field.model_dump()))

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="offering",
        entity_id=offering.id,
        action="offering_created",
        summary=f"Created offering '{offering.name}'",
    )
    db.commit()
    return get_offering_detail(db, offering.id, active_only=False)


def update_offering(
    db: Session, actor: User, offering_id: uuid.UUID, payload: OfferingUpdateRequest
) -> OfferingPublicOut:
    offering = db.get(CompanyOffering, offering_id)
    if not offering:
        raise NotFoundError("Offering not found")

    if payload.name is not None:
        offering.name = payload.name.strip()
    if payload.category is not None:
        offering.category = payload.category.strip()
    if payload.description is not None:
        offering.description = payload.description.strip()
    if payload.complexity_tier is not None:
        offering.complexity_tier = payload.complexity_tier
    if payload.instructions is not None:
        offering.instructions = payload.instructions.strip() if payload.instructions else None
    if payload.is_active is not None:
        offering.is_active = payload.is_active
    if payload.default_workflow_id is not None:
        offering.default_workflow_id = payload.default_workflow_id

    if payload.options is not None:
        db.query(OfferingOption).filter(OfferingOption.offering_id == offering.id).delete()
        db.flush()
        for opt in payload.options:
            db.add(OfferingOption(offering_id=offering.id, **opt.model_dump()))

    if payload.required_fields is not None:
        db.query(RequiredOrderField).filter(RequiredOrderField.offering_id == offering.id).delete()
        db.flush()
        for field in payload.required_fields:
            db.add(RequiredOrderField(offering_id=offering.id, **field.model_dump()))

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="offering",
        entity_id=offering.id,
        action="offering_updated",
        summary=f"Updated offering '{offering.name}' (active={offering.is_active})",
    )
    db.commit()
    return get_offering_detail(db, offering.id, active_only=False)
