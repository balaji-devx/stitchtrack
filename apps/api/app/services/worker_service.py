import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError, ValidationDomainError
from app.core.timezone import ensure_utc, utc_now
from app.models.auth import Manufacturer, Role, User, UserRole
from app.models.production import ProductionTask
from app.models.resources import Worker, WorkerAssignment, WorkerAvailability, WorkerSkill
from app.schemas.resources import (
    EmployeeCreateRequest,
    EmployeeDeactivateRequest,
    EmployeeOut,
    EmployeeUpdateRequest,
    WorkerAssignTaskRequest,
    WorkerAssignmentOut,
    WorkerAvailabilityIn,
    WorkerAvailabilityOut,
    WorkerOut,
    WorkerSkillOut,
    WorkerUpdateRequest,
)
from app.security.password import hash_password
from app.services.audit_service import record_audit_event


def _intervals_overlap(s1: datetime, e1: datetime, s2: datetime, e2: datetime) -> bool:
    return ensure_utc(s1) < ensure_utc(e2) and ensure_utc(s2) < ensure_utc(e1)


def _to_worker_out(db: Session, worker: Worker) -> WorkerOut:
    active_count = (
        db.query(WorkerAssignment)
        .filter(WorkerAssignment.worker_id == worker.id, WorkerAssignment.status.in_(["assigned", "in_progress"]))
        .count()
    )
    return WorkerOut(
        id=worker.id,
        user_id=worker.user_id,
        staff_code=worker.staff_code,
        full_name=worker.full_name,
        role_title=worker.role_title,
        working_hours_per_day=worker.working_hours_per_day,
        shift_start=worker.shift_start,
        shift_end=worker.shift_end,
        max_concurrent_tasks=worker.max_concurrent_tasks,
        availability_status=worker.availability_status,
        is_active=worker.is_active,
        skills=[WorkerSkillOut.model_validate(s) for s in worker.skills],
        availability_windows=[WorkerAvailabilityOut.model_validate(a) for a in worker.availability_windows],
        active_assignment_count=active_count,
    )


def list_workers(db: Session, active_only: bool = False) -> List[WorkerOut]:
    query = db.query(Worker).options(
        selectinload(Worker.skills),
        selectinload(Worker.availability_windows),
    )
    if active_only:
        query = query.filter(Worker.is_active.is_(True))
    workers = query.order_by(Worker.full_name.asc()).all()
    return [_to_worker_out(db, w) for w in workers]


def get_worker(db: Session, worker_id: uuid.UUID) -> WorkerOut:
    worker = (
        db.query(Worker)
        .options(selectinload(Worker.skills), selectinload(Worker.availability_windows))
        .filter(Worker.id == worker_id)
        .first()
    )
    if not worker:
        raise NotFoundError("Worker not found")
    return _to_worker_out(db, worker)


def update_worker(
    db: Session, actor: User, worker_id: uuid.UUID, payload: WorkerUpdateRequest
) -> WorkerOut:
    worker = db.get(Worker, worker_id)
    if not worker:
        raise NotFoundError("Worker not found")

    # Supervisors cannot deactivate workers or reactivate deactivated accounts
    if payload.is_active is not None and "owner_admin" not in actor.role_codes and "manager" not in actor.role_codes:
        raise ForbiddenError("Only Owner/Administrator or Manager can activate or deactivate employees")

    if payload.role_title is not None:
        worker.role_title = payload.role_title.strip()
    if payload.working_hours_per_day is not None:
        worker.working_hours_per_day = payload.working_hours_per_day
    if payload.shift_start is not None:
        worker.shift_start = payload.shift_start
    if payload.shift_end is not None:
        worker.shift_end = payload.shift_end
    if payload.max_concurrent_tasks is not None:
        worker.max_concurrent_tasks = payload.max_concurrent_tasks
    if payload.availability_status is not None:
        worker.availability_status = payload.availability_status
    if payload.is_active is not None:
        worker.is_active = payload.is_active

    if payload.skills is not None:
        db.query(WorkerSkill).filter(WorkerSkill.worker_id == worker.id).delete()
        db.flush()
        for sk in payload.skills:
            db.add(
                WorkerSkill(
                    worker_id=worker.id,
                    skill_code=sk.skill_code.strip().lower(),
                    skill_name=sk.skill_name.strip(),
                    skill_level=sk.skill_level,
                )
            )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="worker",
        entity_id=worker.id,
        action="worker_updated",
        summary=f"Updated worker profile for {worker.full_name} ({worker.staff_code})",
    )
    db.commit()
    return get_worker(db, worker.id)


def add_worker_availability(
    db: Session, actor: User, worker_id: uuid.UUID, payload: WorkerAvailabilityIn
) -> WorkerAvailabilityOut:
    worker = db.get(Worker, worker_id)
    if not worker:
        raise NotFoundError("Worker not found")
    if ensure_utc(payload.end_at) <= ensure_utc(payload.start_at):
        raise ValidationDomainError("Availability end time must be after start time")

    window = WorkerAvailability(
        worker_id=worker.id,
        start_at=ensure_utc(payload.start_at),
        end_at=ensure_utc(payload.end_at),
        is_available=payload.is_available,
        reason=payload.reason,
    )
    db.add(window)
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="worker_availability",
        entity_id=worker.id,
        action="worker_availability_added",
        summary=f"Added availability window for {worker.full_name} (available={payload.is_available})",
    )
    db.commit()
    db.refresh(window)
    return WorkerAvailabilityOut.model_validate(window)


def assign_worker_to_task(
    db: Session, actor: User, payload: WorkerAssignTaskRequest
) -> WorkerAssignmentOut:
    task = db.get(ProductionTask, payload.task_id)
    if not task:
        raise NotFoundError("Production task not found")

    worker = (
        db.query(Worker)
        .options(selectinload(Worker.skills), selectinload(Worker.availability_windows))
        .filter(Worker.id == payload.worker_id)
        .first()
    )
    if not worker or not worker.is_active:
        raise NotFoundError("Active worker not found")

    if worker.availability_status == "unavailable":
        raise ValidationDomainError(f"Worker {worker.full_name} is currently marked unavailable")

    if task.required_skill_code:
        skill_codes = {s.skill_code for s in worker.skills}
        if task.required_skill_code not in skill_codes:
            raise ValidationDomainError(
                f"Worker {worker.full_name} lacks required skill '{task.required_skill_code}'"
            )

    planned_start = ensure_utc(payload.planned_start_at) if payload.planned_start_at else (task.planned_start_at or utc_now())
    if payload.planned_end_at:
        planned_end = ensure_utc(payload.planned_end_at)
    else:
        from datetime import timedelta

        planned_end = planned_start + timedelta(minutes=max(15, task.planned_duration_minutes))

    if planned_end <= planned_start:
        raise ValidationDomainError("Planned end time must be after start time")

    # Check unavailable windows
    for w in worker.availability_windows:
        if not w.is_available and _intervals_overlap(planned_start, planned_end, w.start_at, w.end_at):
            raise ConflictError(
                f"Worker {worker.full_name} is marked unavailable during the requested time window"
            )

    # Check overlapping active assignments vs capacity
    active_assignments = (
        db.query(WorkerAssignment)
        .filter(
            WorkerAssignment.worker_id == worker.id,
            WorkerAssignment.status.in_(["assigned", "in_progress"]),
            WorkerAssignment.task_id != task.id,
        )
        .all()
    )
    overlapping = [
        a
        for a in active_assignments
        if a.planned_start_at and a.planned_end_at and _intervals_overlap(planned_start, planned_end, a.planned_start_at, a.planned_end_at)
    ]
    if len(overlapping) >= worker.max_concurrent_tasks:
        raise ConflictError(
            f"Worker {worker.full_name} already has {len(overlapping)} overlapping assignment(s) (capacity: {worker.max_concurrent_tasks})"
        )

    # Mark prior active assignments for this task as reassigned if assigning a new worker
    prior = (
        db.query(WorkerAssignment)
        .filter(WorkerAssignment.task_id == task.id, WorkerAssignment.status.in_(["assigned", "in_progress"]))
        .all()
    )
    for p in prior:
        p.status = "reassigned"

    assignment = WorkerAssignment(
        task_id=task.id,
        worker_id=worker.id,
        assigned_by_user_id=actor.id,
        planned_start_at=planned_start,
        planned_end_at=planned_end,
        status="assigned",
        notes=payload.notes,
    )
    db.add(assignment)
    task.planned_start_at = task.planned_start_at or planned_start
    task.planned_end_at = task.planned_end_at or planned_end

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="worker_assignment",
        entity_id=task.id,
        action="worker_assigned",
        summary=f"Assigned worker {worker.full_name} ({worker.staff_code}) to task '{task.task_name}'",
        details={"worker_id": str(worker.id), "planned_start": planned_start.isoformat(), "planned_end": planned_end.isoformat()},
    )
    db.commit()
    db.refresh(assignment)
    return WorkerAssignmentOut.model_validate(assignment)


def list_worker_assignments(db: Session, worker_id: Optional[uuid.UUID] = None) -> List[WorkerAssignmentOut]:
    query = db.query(WorkerAssignment)
    if worker_id:
        query = query.filter(WorkerAssignment.worker_id == worker_id)
    rows = query.order_by(WorkerAssignment.created_at.desc()).all()
    return [WorkerAssignmentOut.model_validate(r) for r in rows]


def _to_employee_out(db: Session, user: User, worker: Optional[Worker]) -> EmployeeOut:
    active_count = 0
    if worker:
        active_count = (
            db.query(WorkerAssignment)
            .filter(WorkerAssignment.worker_id == worker.id, WorkerAssignment.status.in_(["assigned", "in_progress"]))
            .count()
        )
    return EmployeeOut(
        user_id=user.id,
        worker_id=worker.id if worker else None,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        staff_code=worker.staff_code if worker else None,
        roles=user.role_codes,
        role_title=worker.role_title if worker else None,
        working_hours_per_day=worker.working_hours_per_day if worker else None,
        shift_start=worker.shift_start if worker else None,
        shift_end=worker.shift_end if worker else None,
        max_concurrent_tasks=worker.max_concurrent_tasks if worker else None,
        availability_status=worker.availability_status if worker else None,
        is_active=user.is_active,
        skills=[WorkerSkillOut.model_validate(s) for s in worker.skills] if worker else [],
        active_assignment_count=active_count,
    )


def list_employees(db: Session) -> List[EmployeeOut]:
    users = db.query(User).filter(User.subject_type == "staff").order_by(User.full_name.asc()).all()
    workers_by_user = {
        w.user_id: w
        for w in db.query(Worker).options(selectinload(Worker.skills)).all()
    }
    return [_to_employee_out(db, u, workers_by_user.get(u.id)) for u in users]


def create_employee(db: Session, actor: User, payload: EmployeeCreateRequest) -> EmployeeOut:
    actor_is_owner = "owner_admin" in actor.role_codes
    if not actor_is_owner and payload.role_code == "owner_admin":
        raise ForbiddenError("Managers cannot create Owner/Administrator accounts")
    if not actor_is_owner and payload.role_code == "manager":
        raise ForbiddenError("Managers cannot grant Manager or Administrator privileges")

    email_norm = payload.email.strip().lower()
    if "@" not in email_norm or "." not in email_norm.split("@")[-1]:
        raise ValidationDomainError("Provide a valid employee email address")
    if db.query(User).filter(User.email == email_norm).first():
        raise ConflictError("An account with this email already exists")

    staff_code_norm = payload.staff_code.strip().upper()
    if db.query(Worker).filter(Worker.staff_code == staff_code_norm).first():
        raise ConflictError(f"Employee reference '{staff_code_norm}' already exists")

    role = db.query(Role).filter(Role.code == payload.role_code).first()
    if not role:
        raise ValidationDomainError(f"Unknown staff role: {payload.role_code}")

    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    user = User(
        email=email_norm,
        full_name=payload.full_name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        password_hash=hash_password(payload.password),
        subject_type="staff",
        is_active=payload.is_active,
        manufacturer_id=manufacturer.id if manufacturer else None,
    )
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=role.id))

    worker = Worker(
        user_id=user.id,
        staff_code=staff_code_norm,
        full_name=payload.full_name.strip(),
        role_title=payload.role_title.strip(),
        working_hours_per_day=payload.working_hours_per_day,
        shift_start=payload.shift_start.strip(),
        shift_end=payload.shift_end.strip(),
        max_concurrent_tasks=payload.max_concurrent_tasks,
        availability_status=payload.availability_status if payload.is_active else "unavailable",
        is_active=payload.is_active,
    )
    db.add(worker)
    db.flush()

    for sk in payload.skills:
        db.add(
            WorkerSkill(
                worker_id=worker.id,
                skill_code=sk.skill_code.strip().lower(),
                skill_name=sk.skill_name.strip(),
                skill_level=sk.skill_level,
            )
        )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="employee",
        entity_id=user.id,
        action="employee_created",
        summary=f"Created employee {user.full_name} ({staff_code_norm}) with role '{payload.role_code}'",
    )
    db.commit()
    db.refresh(user)
    worker_loaded = (
        db.query(Worker).options(selectinload(Worker.skills)).filter(Worker.id == worker.id).first()
    )
    return _to_employee_out(db, user, worker_loaded)


def update_employee(
    db: Session, actor: User, target_user_id: uuid.UUID, payload: EmployeeUpdateRequest
) -> EmployeeOut:
    user = db.query(User).filter(User.id == target_user_id, User.subject_type == "staff").first()
    if not user:
        raise NotFoundError("Employee account not found")

    actor_is_owner = "owner_admin" in actor.role_codes
    target_roles = set(user.role_codes)

    if not actor_is_owner:
        if "owner_admin" in target_roles:
            raise ForbiddenError("Managers cannot modify an Owner/Administrator account")
        if user.id == actor.id and payload.role_code is not None:
            raise ForbiddenError("Managers cannot change their own role privileges")
        if payload.role_code in {"owner_admin", "manager"}:
            raise ForbiddenError("Managers cannot assign Manager or Owner/Administrator privileges")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone.strip() if payload.phone else None
    if payload.is_active is not None:
        user.is_active = payload.is_active

    if payload.role_code is not None:
        role = db.query(Role).filter(Role.code == payload.role_code).first()
        if not role:
            raise ValidationDomainError(f"Unknown role code: {payload.role_code}")
        db.query(UserRole).filter(UserRole.user_id == user.id).delete()
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=role.id))

    worker = db.query(Worker).options(selectinload(Worker.skills)).filter(Worker.user_id == user.id).first()
    if worker:
        if payload.full_name is not None:
            worker.full_name = payload.full_name.strip()
        if payload.role_title is not None:
            worker.role_title = payload.role_title.strip()
        if payload.working_hours_per_day is not None:
            worker.working_hours_per_day = payload.working_hours_per_day
        if payload.shift_start is not None:
            worker.shift_start = payload.shift_start.strip()
        if payload.shift_end is not None:
            worker.shift_end = payload.shift_end.strip()
        if payload.max_concurrent_tasks is not None:
            worker.max_concurrent_tasks = payload.max_concurrent_tasks
        if payload.availability_status is not None:
            worker.availability_status = payload.availability_status
        if payload.is_active is not None:
            worker.is_active = payload.is_active
            if not payload.is_active:
                worker.availability_status = "unavailable"
        if payload.skills is not None:
            db.query(WorkerSkill).filter(WorkerSkill.worker_id == worker.id).delete()
            db.flush()
            for sk in payload.skills:
                db.add(
                    WorkerSkill(
                        worker_id=worker.id,
                        skill_code=sk.skill_code.strip().lower(),
                        skill_name=sk.skill_name.strip(),
                        skill_level=sk.skill_level,
                    )
                )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="employee",
        entity_id=user.id,
        action="employee_updated",
        summary=f"Updated employee record for {user.full_name} ({user.email})",
    )
    db.commit()
    db.refresh(user)
    worker_loaded = (
        db.query(Worker).options(selectinload(Worker.skills)).filter(Worker.user_id == user.id).first()
    )
    return _to_employee_out(db, user, worker_loaded)


def deactivate_employee(
    db: Session, actor: User, target_user_id: uuid.UUID, payload: EmployeeDeactivateRequest
) -> EmployeeOut:
    user = db.query(User).filter(User.id == target_user_id, User.subject_type == "staff").first()
    if not user:
        raise NotFoundError("Employee account not found")

    actor_is_owner = "owner_admin" in actor.role_codes
    if not actor_is_owner and "owner_admin" in user.role_codes:
        raise ForbiddenError("Managers cannot deactivate an Owner/Administrator account")
    if user.id == actor.id:
        raise ValidationDomainError("You cannot deactivate your own active account")

    worker = db.query(Worker).options(selectinload(Worker.skills)).filter(Worker.user_id == user.id).first()
    if worker:
        open_assignments = (
            db.query(WorkerAssignment)
            .filter(
                WorkerAssignment.worker_id == worker.id,
                WorkerAssignment.status.in_(["assigned", "in_progress"]),
            )
            .all()
        )
        if open_assignments:
            if not payload.reassign_to_worker_id:
                raise ConflictError(
                    f"Employee {user.full_name} has {len(open_assignments)} outstanding task assignment(s). "
                    "Reassign them to another active worker before deactivation."
                )
            if payload.reassign_to_worker_id == worker.id:
                raise ValidationDomainError("Cannot reassign tasks to the employee being deactivated")

            replacement = (
                db.query(Worker)
                .options(selectinload(Worker.skills))
                .filter(Worker.id == payload.reassign_to_worker_id, Worker.is_active.is_(True))
                .first()
            )
            if not replacement:
                raise NotFoundError("Replacement active worker not found")
            if replacement.availability_status == "unavailable":
                raise ValidationDomainError(f"Replacement worker {replacement.full_name} is marked unavailable")

            rep_skills = {s.skill_code for s in replacement.skills}
            for old_assign in open_assignments:
                task = db.get(ProductionTask, old_assign.task_id)
                if task and task.required_skill_code and task.required_skill_code not in rep_skills:
                    raise ValidationDomainError(
                        f"Replacement worker {replacement.full_name} lacks required skill '{task.required_skill_code}' for task '{task.task_name}'"
                    )
                old_assign.status = "reassigned"
                db.add(
                    WorkerAssignment(
                        task_id=old_assign.task_id,
                        worker_id=replacement.id,
                        assigned_by_user_id=actor.id,
                        planned_start_at=old_assign.planned_start_at,
                        planned_end_at=old_assign.planned_end_at,
                        status="assigned",
                        notes=f"Reassigned upon deactivation of {user.full_name}",
                    )
                )

        worker.is_active = False
        worker.availability_status = "unavailable"

    user.is_active = False
    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="employee",
        entity_id=user.id,
        action="employee_deactivated",
        summary=f"Deactivated employee {user.full_name} ({user.email}) without deleting production history",
        details={
            "reason": payload.reason,
            "reassign_to_worker_id": str(payload.reassign_to_worker_id) if payload.reassign_to_worker_id else None,
        },
    )
    db.commit()
    db.refresh(user)
    worker_loaded = (
        db.query(Worker).options(selectinload(Worker.skills)).filter(Worker.user_id == user.id).first()
    )
    return _to_employee_out(db, user, worker_loaded)
