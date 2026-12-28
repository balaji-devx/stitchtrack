import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.timezone import utc_now
from app.models.auth import Customer, User
from app.models.offerings import CompanyOffering
from app.models.orders import Order
from app.models.production import PhaseEvent, ProductionTask, ProductionWorkflow, WorkflowPhase
from app.models.resources import Machine, MachineAllocation, Worker, WorkerAssignment
from app.schemas.orders import (
    CustomerAllocatedMachineOut,
    CustomerOrderSummaryOut,
    CustomerOrderTrackingOut,
    CustomerTimelinePhaseOut,
    ManufacturerOrderDetailOut,
    ManufacturerOrderSummaryOut,
    OrderStatusUpdateRequest,
    SpecificationEntryOut,
)
from app.services.audit_service import record_audit_event


def _is_order_overdue(order: Order) -> bool:
    if order.status == "completed":
        return False
    today = utc_now().date()
    return order.requested_completion_date < today


def list_customer_orders(db: Session, customer: Customer) -> List[CustomerOrderSummaryOut]:
    orders = (
        db.query(Order)
        .filter(Order.customer_id == customer.id)
        .order_by(Order.updated_at.desc())
        .all()
    )
    offerings = {o.id: o.name for o in db.query(CompanyOffering).all()}
    phases = {p.id: p for p in db.query(WorkflowPhase).all()}
    result: List[CustomerOrderSummaryOut] = []
    for order in orders:
        phase = phases.get(order.current_phase_id)
        phase_label = phase.customer_label if (phase and phase.is_customer_visible) else "In Production"
        result.append(
            CustomerOrderSummaryOut(
                id=order.id,
                order_reference=order.order_reference,
                offering_name=offerings.get(order.offering_id, "Garment Order"),
                quantity=order.quantity,
                status=order.status,
                current_phase_name=phase_label,
                requested_completion_date=order.requested_completion_date,
                estimated_completion_at=order.estimated_completion_at,
                updated_at=order.updated_at,
            )
        )
    return result


def get_customer_order_tracking(
    db: Session, customer: Customer, order_id: uuid.UUID
) -> CustomerOrderTrackingOut:
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise NotFoundError("Order not found")
    if order.customer_id != customer.id:
        raise ForbiddenError("You can only track your own confirmed orders")

    offering = db.get(CompanyOffering, order.offering_id)
    workflow = (
        db.query(ProductionWorkflow)
        .options(selectinload(ProductionWorkflow.phases))
        .filter(ProductionWorkflow.id == order.workflow_id)
        .first()
    )
    current_phase = db.get(WorkflowPhase, order.current_phase_id)

    events = (
        db.query(PhaseEvent)
        .filter(PhaseEvent.order_id == order.id)
        .order_by(PhaseEvent.occurred_at.asc())
        .all()
    )
    phase_completed_at: dict[uuid.UUID, datetime] = {}
    for ev in events:
        phase_completed_at[ev.to_phase_id] = ev.occurred_at

    # Build customer-visible phase timeline strictly using customer-safe labels
    timeline: List[CustomerTimelinePhaseOut] = []
    if workflow:
        visible_phases = sorted(
            [p for p in workflow.phases if p.is_active and p.is_customer_visible],
            key=lambda p: p.sequence_order,
        )
        current_seq = current_phase.sequence_order if current_phase else 0
        for p in visible_phases:
            if p.id == order.current_phase_id:
                state = "completed" if p.is_terminal else "current"
            elif p.sequence_order < current_seq and not p.is_repeatable:
                state = "completed"
            elif p.id in phase_completed_at and p.sequence_order <= current_seq:
                state = "completed"
            else:
                state = "upcoming"

            # Hide optional/rework phases unless currently active or already entered
            if p.is_optional and state == "upcoming":
                continue

            timeline.append(
                CustomerTimelinePhaseOut(
                    phase_id=p.id,
                    code=p.code,
                    label=p.customer_label,
                    sequence_order=p.sequence_order,
                    state=state,
                    completed_at=phase_completed_at.get(p.id),
                )
            )

    # Fetch ONLY machines allocated to tasks of THIS specific order (customer-safe fields only)
    task_ids = [t.id for t in db.query(ProductionTask.id).filter(ProductionTask.order_id == order.id).all()]
    allocated_machines: List[CustomerAllocatedMachineOut] = []
    if task_ids:
        allocs = (
            db.query(MachineAllocation, Machine)
            .join(Machine, Machine.id == MachineAllocation.machine_id)
            .filter(
                MachineAllocation.task_id.in_(task_ids),
                MachineAllocation.status.in_(["allocated", "in_use", "released"]),
            )
            .all()
        )
        seen_machine_ids = set()
        for _alloc, machine in allocs:
            if machine.id not in seen_machine_ids:
                seen_machine_ids.add(machine.id)
                allocated_machines.append(
                    CustomerAllocatedMachineOut(
                        machine_name=machine.name,
                        machine_type=machine.machine_type,
                    )
                )

    last_updated = events[-1].occurred_at if events else order.updated_at
    current_label = (
        current_phase.customer_label
        if (current_phase and current_phase.is_customer_visible)
        else "In Production"
    )

    return CustomerOrderTrackingOut(
        id=order.id,
        order_reference=order.order_reference,
        offering_name=offering.name if offering else "Garment Order",
        quantity=order.quantity,
        status=order.status,
        current_phase_name=current_label,
        phase_timeline=timeline,
        allocated_machines=allocated_machines,
        estimated_completion_at=order.estimated_completion_at,
        last_updated_at=last_updated,
    )


def _worker_assigned_order_ids(db: Session, actor: User) -> set[uuid.UUID]:
    worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
    if not worker:
        return set()
    rows = (
        db.query(ProductionTask.order_id)
        .join(WorkerAssignment, WorkerAssignment.task_id == ProductionTask.id)
        .filter(
            WorkerAssignment.worker_id == worker.id,
            WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]),
        )
        .distinct()
        .all()
    )
    return {row[0] for row in rows}


def list_manufacturer_orders(
    db: Session,
    actor: User,
    phase_id: Optional[uuid.UUID] = None,
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
) -> List[ManufacturerOrderSummaryOut]:
    query = db.query(Order)
    if set(actor.role_codes) == {"worker"}:
        assigned_ids = _worker_assigned_order_ids(db, actor)
        if not assigned_ids:
            return []
        query = query.filter(Order.id.in_(assigned_ids))
    if phase_id:
        query = query.filter(Order.current_phase_id == phase_id)
    if status_filter:
        query = query.filter(Order.status == status_filter)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(Order.order_reference.ilike(term))
    orders = query.order_by(Order.requested_completion_date.asc(), Order.created_at.desc()).all()

    customers = {c.id: c.full_name for c in db.query(Customer).all()}
    offerings = {o.id: o.name for o in db.query(CompanyOffering).all()}
    phases = {p.id: p.name for p in db.query(WorkflowPhase).all()}

    return [
        ManufacturerOrderSummaryOut(
            id=o.id,
            order_reference=o.order_reference,
            customer_id=o.customer_id,
            customer_name=customers.get(o.customer_id, "Customer"),
            offering_id=o.offering_id,
            offering_name=offerings.get(o.offering_id, "Offering"),
            quantity=o.quantity,
            status=o.status,
            current_phase_id=o.current_phase_id,
            current_phase_name=phases.get(o.current_phase_id, "Unknown"),
            requested_completion_date=o.requested_completion_date,
            estimated_completion_at=o.estimated_completion_at,
            estimate_source=o.estimate_source,
            is_overdue=_is_order_overdue(o),
            created_at=o.created_at,
            updated_at=o.updated_at,
        )
        for o in orders
    ]


def get_manufacturer_order_detail(
    db: Session, order_id: uuid.UUID, actor: Optional[User] = None
) -> ManufacturerOrderDetailOut:
    order = (
        db.query(Order)
        .options(selectinload(Order.specifications))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise NotFoundError("Order not found")

    if actor and set(actor.role_codes) == {"worker"}:
        if order.id not in _worker_assigned_order_ids(db, actor):
            raise ForbiddenError("Workers can only view orders assigned to them")

    customer = db.get(Customer, order.customer_id)
    offering = db.get(CompanyOffering, order.offering_id)
    phase = db.get(WorkflowPhase, order.current_phase_id)

    return ManufacturerOrderDetailOut(
        id=order.id,
        order_reference=order.order_reference,
        customer_id=order.customer_id,
        customer_name=customer.full_name if customer else "Customer",
        offering_id=order.offering_id,
        offering_name=offering.name if offering else "Offering",
        quantity=order.quantity,
        status=order.status,
        current_phase_id=order.current_phase_id,
        current_phase_name=phase.name if phase else "Unknown",
        requested_completion_date=order.requested_completion_date,
        estimated_completion_at=order.estimated_completion_at,
        estimate_source=order.estimate_source,
        is_overdue=_is_order_overdue(order),
        created_at=order.created_at,
        updated_at=order.updated_at,
        workflow_id=order.workflow_id,
        internal_notes=order.internal_notes,
        specifications=[SpecificationEntryOut.model_validate(s) for s in order.specifications],
        estimate_updated_at=order.estimate_updated_at,
        approved_schedule_plan_id=order.approved_schedule_plan_id,
    )


def update_order_status(
    db: Session, actor: User, order_id: uuid.UUID, payload: OrderStatusUpdateRequest
) -> ManufacturerOrderDetailOut:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order not found")

    previous_status = order.status
    order.status = payload.status
    if payload.internal_notes is not None:
        order.internal_notes = payload.internal_notes

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="order",
        entity_id=order.id,
        action="order_status_updated",
        summary=f"Order {order.order_reference} status changed from '{previous_status}' to '{payload.status}'",
    )
    db.commit()
    return get_manufacturer_order_detail(db, order.id)
