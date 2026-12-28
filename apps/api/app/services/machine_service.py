import uuid
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.core.timezone import ensure_utc, utc_now
from app.models.auth import User
from app.models.production import ProductionTask
from app.models.resources import Machine, MachineAllocation, MachineCapability, MachineDowntime
from app.schemas.resources import (
    MachineAllocateTaskRequest,
    MachineAllocationOut,
    MachineCreateRequest,
    MachineDowntimeIn,
    MachineDowntimeOut,
    MachineOut,
    MachineUpdateRequest,
    MachineCapabilityOut,
)
from app.services.audit_service import record_audit_event


def _intervals_overlap(s1: datetime, e1: datetime, s2: datetime, e2: datetime) -> bool:
    return ensure_utc(s1) < ensure_utc(e2) and ensure_utc(s2) < ensure_utc(e1)


def _to_machine_out(db: Session, machine: Machine) -> MachineOut:
    active_count = (
        db.query(MachineAllocation)
        .filter(MachineAllocation.machine_id == machine.id, MachineAllocation.status.in_(["allocated", "in_use"]))
        .count()
    )
    return MachineOut(
        id=machine.id,
        machine_code=machine.machine_code,
        name=machine.name,
        machine_type=machine.machine_type,
        location=machine.location,
        availability_status=machine.availability_status,
        is_active=machine.is_active,
        notes=machine.notes,
        capabilities=[MachineCapabilityOut.model_validate(c) for c in machine.capabilities],
        downtimes=[MachineDowntimeOut.model_validate(d) for d in machine.downtimes],
        active_allocation_count=active_count,
    )


def list_machines(db: Session, active_only: bool = False) -> List[MachineOut]:
    query = db.query(Machine).options(
        selectinload(Machine.capabilities),
        selectinload(Machine.downtimes),
    )
    if active_only:
        query = query.filter(Machine.is_active.is_(True))
    machines = query.order_by(Machine.name.asc()).all()
    return [_to_machine_out(db, m) for m in machines]


def get_machine(db: Session, machine_id: uuid.UUID) -> MachineOut:
    machine = (
        db.query(Machine)
        .options(selectinload(Machine.capabilities), selectinload(Machine.downtimes))
        .filter(Machine.id == machine_id)
        .first()
    )
    if not machine:
        raise NotFoundError("Machine not found")
    return _to_machine_out(db, machine)


def create_machine(db: Session, actor: User, payload: MachineCreateRequest) -> MachineOut:
    code = payload.machine_code.strip().upper()
    if db.query(Machine).filter(Machine.machine_code == code).first():
        raise ConflictError(f"Machine code '{code}' already exists")

    machine = Machine(
        machine_code=code,
        name=payload.name.strip(),
        machine_type=payload.machine_type.strip().lower(),
        location=payload.location.strip() if payload.location else None,
        availability_status=payload.availability_status,
        is_active=payload.is_active,
        notes=payload.notes,
    )
    db.add(machine)
    db.flush()

    for cap in payload.capabilities:
        db.add(
            MachineCapability(
                machine_id=machine.id,
                capability_code=cap.capability_code.strip().lower(),
                capability_name=cap.capability_name.strip(),
            )
        )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="machine",
        entity_id=machine.id,
        action="machine_created",
        summary=f"Registered machine '{machine.name}' ({machine.machine_code})",
    )
    db.commit()
    return get_machine(db, machine.id)


def update_machine(
    db: Session, actor: User, machine_id: uuid.UUID, payload: MachineUpdateRequest
) -> MachineOut:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise NotFoundError("Machine not found")

    if payload.name is not None:
        machine.name = payload.name.strip()
    if payload.machine_type is not None:
        machine.machine_type = payload.machine_type.strip().lower()
    if payload.location is not None:
        machine.location = payload.location.strip() if payload.location else None
    if payload.availability_status is not None:
        machine.availability_status = payload.availability_status
    if payload.is_active is not None:
        machine.is_active = payload.is_active
    if payload.notes is not None:
        machine.notes = payload.notes

    if payload.capabilities is not None:
        db.query(MachineCapability).filter(MachineCapability.machine_id == machine.id).delete()
        db.flush()
        for cap in payload.capabilities:
            db.add(
                MachineCapability(
                    machine_id=machine.id,
                    capability_code=cap.capability_code.strip().lower(),
                    capability_name=cap.capability_name.strip(),
                )
            )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="machine",
        entity_id=machine.id,
        action="machine_updated",
        summary=f"Updated machine '{machine.name}' (status={machine.availability_status})",
    )
    db.commit()
    return get_machine(db, machine.id)


def record_machine_downtime(
    db: Session, actor: User, machine_id: uuid.UUID, payload: MachineDowntimeIn
) -> MachineDowntimeOut:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise NotFoundError("Machine not found")
    start_at = ensure_utc(payload.start_at)
    end_at = ensure_utc(payload.end_at)
    if end_at <= start_at:
        raise ValidationDomainError("Downtime end time must be after start time")

    downtime = MachineDowntime(
        machine_id=machine.id,
        start_at=start_at,
        end_at=end_at,
        reason=payload.reason.strip(),
        recorded_by_user_id=actor.id,
    )
    db.add(downtime)
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="machine_downtime",
        entity_id=machine.id,
        action="machine_downtime_recorded",
        summary=f"Recorded planned downtime for '{machine.name}': {payload.reason}",
    )
    db.commit()
    db.refresh(downtime)
    return MachineDowntimeOut.model_validate(downtime)


def allocate_machine_to_task(
    db: Session, actor: User, payload: MachineAllocateTaskRequest
) -> MachineAllocationOut:
    task = db.get(ProductionTask, payload.task_id)
    if not task:
        raise NotFoundError("Production task not found")

    machine = (
        db.query(Machine)
        .options(selectinload(Machine.capabilities), selectinload(Machine.downtimes))
        .filter(Machine.id == payload.machine_id)
        .first()
    )
    if not machine or not machine.is_active:
        raise NotFoundError("Active machine not found")

    if machine.availability_status in {"unavailable", "maintenance"}:
        raise ValidationDomainError(
            f"Machine '{machine.name}' is currently '{machine.availability_status}' and cannot be allocated"
        )

    if task.required_machine_type:
        cap_codes = {c.capability_code for c in machine.capabilities}
        if machine.machine_type != task.required_machine_type and task.required_machine_type not in cap_codes:
            raise ValidationDomainError(
                f"Machine '{machine.name}' ({machine.machine_type}) does not match required type '{task.required_machine_type}'"
            )

    planned_start = ensure_utc(payload.planned_start_at) if payload.planned_start_at else (task.planned_start_at or utc_now())
    planned_end = (
        ensure_utc(payload.planned_end_at)
        if payload.planned_end_at
        else planned_start + timedelta(minutes=max(15, task.planned_duration_minutes))
    )
    if planned_end <= planned_start:
        raise ValidationDomainError("Planned end time must be after start time")

    for dt in machine.downtimes:
        if _intervals_overlap(planned_start, planned_end, dt.start_at, dt.end_at):
            raise ConflictError(
                f"Machine '{machine.name}' has scheduled downtime ({dt.reason}) during this window"
            )

    active_allocs = (
        db.query(MachineAllocation)
        .filter(
            MachineAllocation.machine_id == machine.id,
            MachineAllocation.status.in_(["allocated", "in_use"]),
            MachineAllocation.task_id != task.id,
        )
        .all()
    )
    for alloc in active_allocs:
        if alloc.planned_start_at and alloc.planned_end_at and _intervals_overlap(
            planned_start, planned_end, alloc.planned_start_at, alloc.planned_end_at
        ):
            raise ConflictError(
                f"Machine '{machine.name}' is already allocated to an overlapping task in this time window"
            )

    # Release prior active allocations for this task if reassigning
    prior = (
        db.query(MachineAllocation)
        .filter(MachineAllocation.task_id == task.id, MachineAllocation.status.in_(["allocated", "in_use"]))
        .all()
    )
    for p in prior:
        p.status = "cancelled"

    allocation = MachineAllocation(
        task_id=task.id,
        machine_id=machine.id,
        allocated_by_user_id=actor.id,
        planned_start_at=planned_start,
        planned_end_at=planned_end,
        status="allocated",
        notes=payload.notes,
    )
    db.add(allocation)
    task.planned_start_at = task.planned_start_at or planned_start
    task.planned_end_at = task.planned_end_at or planned_end

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="machine_allocation",
        entity_id=task.id,
        action="machine_allocated",
        summary=f"Allocated machine '{machine.name}' ({machine.machine_code}) to task '{task.task_name}'",
        details={"machine_id": str(machine.id), "planned_start": planned_start.isoformat(), "planned_end": planned_end.isoformat()},
    )
    db.commit()
    db.refresh(allocation)
    return MachineAllocationOut.model_validate(allocation)


def list_machine_allocations(db: Session, machine_id: Optional[uuid.UUID] = None) -> List[MachineAllocationOut]:
    query = db.query(MachineAllocation)
    if machine_id:
        query = query.filter(MachineAllocation.machine_id == machine_id)
    rows = query.order_by(MachineAllocation.created_at.desc()).all()
    return [MachineAllocationOut.model_validate(r) for r in rows]
