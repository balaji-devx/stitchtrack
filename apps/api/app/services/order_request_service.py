import secrets
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError, NotFoundError, ValidationDomainError
from app.core.timezone import utc_now
from app.models.auth import Customer, Manufacturer, User
from app.models.offerings import CompanyOffering
from app.models.orders import Attachment, Order, OrderRequest, OrderSpecification
from app.models.production import PhaseEvent, ProductionTask, ProductionWorkflow, WorkflowPhase
from app.schemas.orders import (
    AttachmentOut,
    CustomerOrderRequestOut,
    ManufacturerOrderRequestOut,
    OrderRequestCreate,
    RequestConfirmAction,
    SpecificationEntryOut,
)
from app.services.audit_service import record_audit_event
from app.services.estimate_service import compute_order_baseline_estimate

ALLOWED_UPLOAD_MIME_TYPES = {"image/png", "image/jpeg", "image/webp"}


def _generate_ref(prefix: str) -> str:
    return f"{prefix}-{secrets.token_hex(3).upper()}"


def _to_request_out(
    req: OrderRequest,
    offering_name: str,
    manufacturer: Optional[Manufacturer],
    include_internal: bool,
) -> CustomerOrderRequestOut | ManufacturerOrderRequestOut:
    contact = (
        {
            "name": manufacturer.name,
            "phone": manufacturer.phone,
            "email": manufacturer.email,
            "address": manufacturer.address,
        }
        if manufacturer
        else None
    )
    base_data = dict(
        id=req.id,
        request_reference=req.request_reference,
        offering_id=req.offering_id,
        offering_name=offering_name,
        quantity=req.quantity,
        requested_completion_date=req.requested_completion_date,
        status=req.status,
        customer_name=req.customer_name,
        customer_phone=req.customer_phone,
        customer_email=req.customer_email,
        additional_instructions=req.additional_instructions,
        specifications=[SpecificationEntryOut.model_validate(s) for s in req.specifications],
        attachments=[AttachmentOut.model_validate(a) for a in req.attachments],
        confirmed_order_id=req.confirmed_order.id if req.confirmed_order else None,
        confirmed_order_reference=req.confirmed_order.order_reference if req.confirmed_order else None,
        manufacturer_contact=contact,
        created_at=req.created_at,
        updated_at=req.updated_at,
    )
    if include_internal:
        return ManufacturerOrderRequestOut(
            **base_data,
            customer_id=req.customer_id,
            internal_review_notes=req.internal_review_notes,
            reviewed_by_user_id=req.reviewed_by_user_id,
            reviewed_at=req.reviewed_at,
        )
    return CustomerOrderRequestOut(**base_data)


def submit_order_request(db: Session, customer: Customer, payload: OrderRequestCreate) -> CustomerOrderRequestOut:
    offering = (
        db.query(CompanyOffering)
        .options(selectinload(CompanyOffering.required_fields))
        .filter(CompanyOffering.id == payload.offering_id, CompanyOffering.is_active.is_(True))
        .first()
    )
    if not offering:
        raise NotFoundError("Selected garment offering is unavailable or inactive")

    if payload.requested_completion_date < utc_now().date():
        raise ValidationDomainError("Requested completion date cannot be in the past")

    provided_map = {s.spec_key: s.spec_value.strip() for s in payload.specifications if s.spec_value.strip()}
    for req_field in offering.required_fields:
        if req_field.is_required and req_field.field_key not in provided_map:
            raise ValidationDomainError(f"Missing required specification field: {req_field.label}")

    ref = _generate_ref("REQ")
    while db.query(OrderRequest).filter(OrderRequest.request_reference == ref).first():
        ref = _generate_ref("REQ")

    order_request = OrderRequest(
        request_reference=ref,
        customer_id=customer.id,
        offering_id=offering.id,
        quantity=payload.quantity,
        requested_completion_date=payload.requested_completion_date,
        status="submitted",
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone.strip(),
        customer_email=payload.customer_email.strip().lower(),
        additional_instructions=payload.additional_instructions.strip() if payload.additional_instructions else None,
    )
    db.add(order_request)
    db.flush()

    for spec in payload.specifications:
        db.add(
            OrderSpecification(
                order_request_id=order_request.id,
                spec_key=spec.spec_key,
                spec_label=spec.spec_label,
                spec_value=spec.spec_value.strip(),
                selected_options_json=spec.selected_options_json,
            )
        )

    record_audit_event(
        db,
        actor_user_id=customer.user_id,
        entity_type="order_request",
        entity_id=order_request.id,
        action="request_submitted",
        summary=f"Customer submitted order request {order_request.request_reference} for {offering.name}",
    )
    db.commit()
    return get_customer_request(db, customer, order_request.id)


async def upload_request_attachment(
    db: Session, customer: Customer, request_id: uuid.UUID, file: UploadFile
) -> AttachmentOut:
    req = db.query(OrderRequest).filter(OrderRequest.id == request_id).first()
    if not req:
        raise NotFoundError("Order request not found")
    if req.customer_id != customer.id:
        raise ForbiddenError("You can only upload attachments to your own order requests")

    if file.content_type not in ALLOWED_UPLOAD_MIME_TYPES:
        raise ValidationDomainError("Unsupported attachment type. Only PNG, JPEG, and WEBP images are allowed.")

    settings = get_settings()
    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) == 0 or len(content) > max_bytes:
        raise ValidationDomainError(f"Attachment size must be between 1 byte and {settings.max_upload_size_mb} MB")

    upload_dir: Path = settings.upload_path
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(file.filename or "reference.png").suffix.lower() or ".png"
    stored_name = f"{req.id}_{secrets.token_hex(6)}{ext}"
    (upload_dir / stored_name).write_bytes(content)

    attachment = Attachment(
        order_request_id=req.id,
        uploaded_by_user_id=customer.user_id,
        original_filename=(file.filename or "reference")[:255],
        stored_filename=stored_name,
        content_type=file.content_type,
        size_bytes=len(content),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return AttachmentOut.model_validate(attachment)


def list_customer_requests(db: Session, customer: Customer) -> List[CustomerOrderRequestOut]:
    reqs = (
        db.query(OrderRequest)
        .options(
            selectinload(OrderRequest.specifications),
            selectinload(OrderRequest.attachments),
            selectinload(OrderRequest.confirmed_order),
        )
        .filter(OrderRequest.customer_id == customer.id)
        .order_by(OrderRequest.created_at.desc())
        .all()
    )
    offerings = {o.id: o.name for o in db.query(CompanyOffering).all()}
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    return [
        _to_request_out(r, offerings.get(r.offering_id, "Garment Offering"), manufacturer, include_internal=False)
        for r in reqs
    ]


def get_customer_request(db: Session, customer: Customer, request_id: uuid.UUID) -> CustomerOrderRequestOut:
    req = (
        db.query(OrderRequest)
        .options(
            selectinload(OrderRequest.specifications),
            selectinload(OrderRequest.attachments),
            selectinload(OrderRequest.confirmed_order),
        )
        .filter(OrderRequest.id == request_id)
        .first()
    )
    if not req:
        raise NotFoundError("Order request not found")
    if req.customer_id != customer.id:
        raise ForbiddenError("You can only view your own order requests")
    offering = db.get(CompanyOffering, req.offering_id)
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    return _to_request_out(req, offering.name if offering else "Garment Offering", manufacturer, include_internal=False)


def list_manufacturer_requests(
    db: Session, status_filter: Optional[str] = None, search: Optional[str] = None
) -> List[ManufacturerOrderRequestOut]:
    query = db.query(OrderRequest).options(
        selectinload(OrderRequest.specifications),
        selectinload(OrderRequest.attachments),
        selectinload(OrderRequest.confirmed_order),
    )
    if status_filter:
        query = query.filter(OrderRequest.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            (OrderRequest.request_reference.ilike(term))
            | (OrderRequest.customer_name.ilike(term))
            | (OrderRequest.customer_email.ilike(term))
        )
    reqs = query.order_by(OrderRequest.created_at.desc()).all()
    offerings = {o.id: o.name for o in db.query(CompanyOffering).all()}
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    return [
        _to_request_out(r, offerings.get(r.offering_id, "Garment Offering"), manufacturer, include_internal=True)
        for r in reqs
    ]


def get_manufacturer_request(db: Session, request_id: uuid.UUID) -> ManufacturerOrderRequestOut:
    req = (
        db.query(OrderRequest)
        .options(
            selectinload(OrderRequest.specifications),
            selectinload(OrderRequest.attachments),
            selectinload(OrderRequest.confirmed_order),
        )
        .filter(OrderRequest.id == request_id)
        .first()
    )
    if not req:
        raise NotFoundError("Order request not found")
    offering = db.get(CompanyOffering, req.offering_id)
    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    return _to_request_out(req, offering.name if offering else "Garment Offering", manufacturer, include_internal=True)


def mark_request_under_review(
    db: Session, actor: User, request_id: uuid.UUID, notes: Optional[str]
) -> ManufacturerOrderRequestOut:
    req = db.get(OrderRequest, request_id)
    if not req:
        raise NotFoundError("Order request not found")
    if req.status in {"confirmed", "declined"}:
        raise ValidationDomainError(f"Cannot move request from '{req.status}' to under review")

    req.status = "under_review"
    if notes is not None:
        req.internal_review_notes = notes
    req.reviewed_by_user_id = actor.id
    req.reviewed_at = utc_now()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="order_request",
        entity_id=req.id,
        action="request_under_review",
        summary=f"Order request {req.request_reference} marked under review",
    )
    db.commit()
    return get_manufacturer_request(db, req.id)


def decline_order_request(
    db: Session, actor: User, request_id: uuid.UUID, notes: Optional[str]
) -> ManufacturerOrderRequestOut:
    req = db.get(OrderRequest, request_id)
    if not req:
        raise NotFoundError("Order request not found")
    if req.status == "confirmed":
        raise ValidationDomainError("Confirmed order requests cannot be declined")

    req.status = "declined"
    if notes is not None:
        req.internal_review_notes = notes
    req.reviewed_by_user_id = actor.id
    req.reviewed_at = utc_now()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="order_request",
        entity_id=req.id,
        action="request_declined",
        summary=f"Order request {req.request_reference} declined",
    )
    db.commit()
    return get_manufacturer_request(db, req.id)


def confirm_order_request(
    db: Session, actor: User, request_id: uuid.UUID, payload: RequestConfirmAction
) -> ManufacturerOrderRequestOut:
    req = (
        db.query(OrderRequest)
        .options(selectinload(OrderRequest.specifications))
        .filter(OrderRequest.id == request_id)
        .first()
    )
    if not req:
        raise NotFoundError("Order request not found")
    if req.status == "confirmed":
        raise ValidationDomainError("Order request is already confirmed")
    if req.status == "declined":
        raise ValidationDomainError("Declined requests cannot be confirmed")

    offering = db.get(CompanyOffering, req.offering_id)
    if not offering:
        raise NotFoundError("Offering not found")

    workflow_id = payload.workflow_id or offering.default_workflow_id
    workflow = (
        db.query(ProductionWorkflow)
        .options(selectinload(ProductionWorkflow.phases))
        .filter(ProductionWorkflow.id == workflow_id)
        .first()
        if workflow_id
        else db.query(ProductionWorkflow)
        .options(selectinload(ProductionWorkflow.phases))
        .filter(ProductionWorkflow.is_default.is_(True), ProductionWorkflow.is_active.is_(True))
        .first()
    )
    if not workflow or not workflow.phases:
        raise ValidationDomainError("No active production workflow configured")

    active_phases = sorted([p for p in workflow.phases if p.is_active], key=lambda p: p.sequence_order)
    if not active_phases:
        raise ValidationDomainError("Production workflow has no active phases")

    first_phase = active_phases[0]
    order_ref = _generate_ref("ST")
    while db.query(Order).filter(Order.order_reference == order_ref).first():
        order_ref = _generate_ref("ST")

    now = utc_now()
    req.status = "confirmed"
    if payload.internal_review_notes is not None:
        req.internal_review_notes = payload.internal_review_notes
    req.reviewed_by_user_id = actor.id
    req.reviewed_at = now

    order = Order(
        order_reference=order_ref,
        order_request_id=req.id,
        customer_id=req.customer_id,
        offering_id=req.offering_id,
        workflow_id=workflow.id,
        current_phase_id=first_phase.id,
        quantity=req.quantity,
        status="active",
        requested_completion_date=req.requested_completion_date,
        estimate_source="baseline",
        estimate_updated_at=now,
        internal_notes=payload.internal_review_notes,
    )
    db.add(order)
    db.flush()

    for spec in req.specifications:
        spec.order_id = order.id

    # Create initial production tasks for non-rework, non-terminal phases
    for phase in active_phases:
        if phase.is_repeatable:
            continue
        est_minutes, est_source = compute_order_baseline_estimate(
            db=db,
            garment_category=offering.category,
            complexity_tier=offering.complexity_tier,
            quantity=req.quantity,
            phase=phase,
        )
        task_status = "completed" if phase.id == first_phase.id else "pending"
        db.add(
            ProductionTask(
                order_id=order.id,
                workflow_phase_id=phase.id,
                task_name=f"{offering.name} — {phase.name}",
                task_type=phase.code,
                sequence_order=phase.sequence_order,
                status=task_status,
                required_machine_type=phase.required_machine_type,
                required_skill_code=phase.required_skill_code,
                planned_duration_minutes=est_minutes,
                duration_source=est_source,
                actual_start_at=now if task_status == "completed" else None,
                actual_end_at=now if task_status == "completed" else None,
            )
        )
    db.flush()

    # Initial phase event & estimate
    db.add(
        PhaseEvent(
            order_id=order.id,
            from_phase_id=None,
            to_phase_id=first_phase.id,
            changed_by_user_id=actor.id,
            reason="Order confirmed after direct customer discussion",
            is_rework=False,
            occurred_at=now,
        )
    )
    from app.services.estimate_service import recalculate_order_estimated_completion

    recalculate_order_estimated_completion(db, order)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="order",
        entity_id=order.id,
        action="order_confirmed",
        summary=f"Confirmed request {req.request_reference} as production order {order.order_reference}",
    )
    db.commit()
    return get_manufacturer_request(db, req.id)
