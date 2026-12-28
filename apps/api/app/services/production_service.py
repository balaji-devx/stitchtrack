import uuid
from typing import List, Optional

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import ForbiddenError, NotFoundError, ValidationDomainError
from app.core.timezone import utc_now
from app.models.auth import User
from app.models.offerings import CompanyOffering
from app.models.orders import Order, OrderRequest, OrderSpecification
from app.models.production import (
    AllowedPhaseTransition,
    PhaseEvent,
    ProductionTask,
    ProductionTimeRecord,
    ProductionWorkflow,
    TaskEvent,
    WorkflowPhase,
)
from app.models.resources import Machine, MachineAllocation, Worker, WorkerAssignment
from app.schemas.production import (
    AllowedTransitionOut,
    PhaseEventOut,
    PhaseTransitionRequest,
    ProductionTaskOut,
    ProductionWorkflowOut,
    TaskProgressUpdateRequest,
    WorkflowConfigUpdate,
    WorkflowPhaseOut,
)
from app.services.audit_service import record_audit_event
from app.services.estimate_service import recalculate_order_estimated_completion
from app.services.notification_service import enqueue_phase_transition_notification


def get_default_workflow(db: Session) -> ProductionWorkflowOut:
    workflow = (
        db.query(ProductionWorkflow)
        .options(selectinload(ProductionWorkflow.phases))
        .filter(ProductionWorkflow.is_default.is_(True), ProductionWorkflow.is_active.is_(True))
        .first()
    )
    if not workflow:
        raise NotFoundError("Default production workflow not found")
    return _to_workflow_out(db, workflow)


def _to_workflow_out(db: Session, workflow: ProductionWorkflow) -> ProductionWorkflowOut:
    phases = sorted(workflow.phases, key=lambda p: p.sequence_order)
    phase_code_map = {p.id: p.code for p in phases}
    transitions = (
        db.query(AllowedPhaseTransition)
        .filter(AllowedPhaseTransition.workflow_id == workflow.id)
        .all()
    )
    return ProductionWorkflowOut(
        id=workflow.id,
        name=workflow.name,
        description=workflow.description,
        is_default=workflow.is_default,
        is_active=workflow.is_active,
        phases=[WorkflowPhaseOut.model_validate(p) for p in phases],
        transitions=[
            AllowedTransitionOut(
                id=t.id,
                from_phase_id=t.from_phase_id,
                to_phase_id=t.to_phase_id,
                from_phase_code=phase_code_map.get(t.from_phase_id, ""),
                to_phase_code=phase_code_map.get(t.to_phase_id, ""),
            )
            for t in transitions
            if t.from_phase_id in phase_code_map and t.to_phase_id in phase_code_map
        ],
    )


def update_workflow_config(
    db: Session, actor: User, workflow_id: uuid.UUID, payload: WorkflowConfigUpdate
) -> ProductionWorkflowOut:
    workflow = (
        db.query(ProductionWorkflow)
        .options(selectinload(ProductionWorkflow.phases))
        .filter(ProductionWorkflow.id == workflow_id)
        .first()
    )
    if not workflow:
        raise NotFoundError("Production workflow not found")

    if payload.name is not None:
        workflow.name = payload.name.strip()
    if payload.description is not None:
        workflow.description = payload.description.strip()

    existing_by_code = {p.code: p for p in workflow.phases}
    code_to_phase: dict[str, WorkflowPhase] = {}

    for p_in in payload.phases:
        if p_in.code in existing_by_code:
            phase = existing_by_code[p_in.code]
            phase.name = p_in.name
            phase.customer_label = p_in.customer_label
            phase.sequence_order = p_in.sequence_order
            phase.is_customer_visible = p_in.is_customer_visible
            phase.is_optional = p_in.is_optional
            phase.is_repeatable = p_in.is_repeatable
            phase.is_terminal = p_in.is_terminal
            phase.expected_baseline_hours = p_in.expected_baseline_hours
            phase.requires_machine = p_in.requires_machine
            phase.required_machine_type = p_in.required_machine_type
            phase.required_skill_code = p_in.required_skill_code
            phase.is_active = p_in.is_active
        else:
            phase = WorkflowPhase(
                workflow_id=workflow.id,
                code=p_in.code,
                name=p_in.name,
                customer_label=p_in.customer_label,
                sequence_order=p_in.sequence_order,
                is_customer_visible=p_in.is_customer_visible,
                is_optional=p_in.is_optional,
                is_repeatable=p_in.is_repeatable,
                is_terminal=p_in.is_terminal,
                expected_baseline_hours=p_in.expected_baseline_hours,
                requires_machine=p_in.requires_machine,
                required_machine_type=p_in.required_machine_type,
                required_skill_code=p_in.required_skill_code,
                is_active=p_in.is_active,
            )
            db.add(phase)
        db.flush()
        code_to_phase[phase.code] = phase

    db.query(AllowedPhaseTransition).filter(AllowedPhaseTransition.workflow_id == workflow.id).delete()
    db.flush()
    for tr in payload.transitions:
        from_p = code_to_phase.get(tr.from_phase_code)
        to_p = code_to_phase.get(tr.to_phase_code)
        if not from_p or not to_p:
            raise ValidationDomainError(
                f"Invalid transition phase code: {tr.from_phase_code} -> {tr.to_phase_code}"
            )
        db.add(
            AllowedPhaseTransition(
                workflow_id=workflow.id,
                from_phase_id=from_p.id,
                to_phase_id=to_p.id,
            )
        )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="production_workflow",
        entity_id=workflow.id,
        action="workflow_updated",
        summary=f"Updated workflow '{workflow.name}' ({len(payload.phases)} phases)",
    )
    db.commit()
    db.refresh(workflow)
    return _to_workflow_out(db, workflow)


def transition_order_phase(
    db: Session, actor: User, order_id: uuid.UUID, payload: PhaseTransitionRequest
) -> PhaseEventOut:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order not found")
    if order.status == "on_hold":
        raise ValidationDomainError("Cannot advance phase while order is on hold")
    if order.status == "cancelled":
        raise ValidationDomainError("Cannot change phase of a cancelled order")

    from_phase = db.get(WorkflowPhase, order.current_phase_id)
    to_phase = db.get(WorkflowPhase, payload.to_phase_id)
    if not to_phase or not to_phase.is_active or to_phase.workflow_id != order.workflow_id:
        raise ValidationDomainError("Target phase is invalid or inactive for this order's workflow")

    if from_phase and from_phase.id == to_phase.id and not to_phase.is_repeatable:
        raise ValidationDomainError("Order is already in the selected phase")

    # Enforce configured AllowedPhaseTransition rules
    allowed = (
        db.query(AllowedPhaseTransition)
        .filter(
            AllowedPhaseTransition.workflow_id == order.workflow_id,
            AllowedPhaseTransition.from_phase_id == order.current_phase_id,
            AllowedPhaseTransition.to_phase_id == to_phase.id,
        )
        .first()
    )
    if not allowed:
        raise ValidationDomainError(
            f"Transition from '{from_phase.name if from_phase else 'Unknown'}' to '{to_phase.name}' is not permitted"
        )

    # Workers can only transition orders on which they have an active assignment
    if set(actor.role_codes) == {"worker"}:
        worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
        if not worker:
            raise ForbiddenError("Worker profile not found")
        task_ids = [t.id for t in db.query(ProductionTask.id).filter(ProductionTask.order_id == order.id).all()]
        assigned = (
            db.query(WorkerAssignment)
            .filter(
                WorkerAssignment.worker_id == worker.id,
                WorkerAssignment.task_id.in_(task_ids),
                WorkerAssignment.status.in_(["assigned", "in_progress"]),
            )
            .first()
        )
        if not assigned:
            raise ForbiddenError("Workers can only update orders assigned to them")

    now = utc_now()
    is_rework = bool(to_phase.is_repeatable or (from_phase and to_phase.sequence_order < from_phase.sequence_order))

    order.current_phase_id = to_phase.id
    if to_phase.is_terminal:
        order.status = "completed"

    # Mark matching task ready/in_progress or spawn a repeatable rework task without erasing history
    existing_phase_tasks = (
        db.query(ProductionTask)
        .filter(ProductionTask.order_id == order.id, ProductionTask.workflow_phase_id == to_phase.id)
        .order_by(ProductionTask.rework_iteration.desc())
        .all()
    )
    if is_rework and to_phase.is_repeatable:
        offering = db.get(CompanyOffering, order.offering_id)
        next_iter = (existing_phase_tasks[0].rework_iteration + 1) if existing_phase_tasks else 1
        db.add(
            ProductionTask(
                order_id=order.id,
                workflow_phase_id=to_phase.id,
                task_name=f"{offering.name if offering else 'Order'} — {to_phase.name} (#{next_iter})",
                task_type=to_phase.code,
                sequence_order=to_phase.sequence_order,
                status="in_progress",
                required_machine_type=to_phase.required_machine_type,
                required_skill_code=to_phase.required_skill_code,
                planned_duration_minutes=int(round(to_phase.expected_baseline_hours * 60)),
                duration_source="baseline",
                actual_start_at=now,
                rework_iteration=next_iter,
            )
        )
    elif existing_phase_tasks:
        latest_task = existing_phase_tasks[0]
        if to_phase.is_terminal:
            latest_task.status = "completed"
            latest_task.actual_start_at = latest_task.actual_start_at or now
            latest_task.actual_end_at = now
        elif latest_task.status == "pending":
            latest_task.status = "ready"

    phase_event = PhaseEvent(
        order_id=order.id,
        from_phase_id=from_phase.id if from_phase else None,
        to_phase_id=to_phase.id,
        changed_by_user_id=actor.id,
        reason=payload.reason.strip() if payload.reason else None,
        is_rework=is_rework,
        occurred_at=now,
    )
    db.add(phase_event)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="order",
        entity_id=order.id,
        action="phase_transitioned",
        summary=(
            f"Order {order.order_reference} moved from "
            f"'{from_phase.name if from_phase else 'None'}' to '{to_phase.name}'"
        ),
        details={
            "from_phase_id": str(from_phase.id) if from_phase else None,
            "to_phase_id": str(to_phase.id),
            "is_rework": is_rework,
            "reason": payload.reason,
        },
    )

    recalculate_order_estimated_completion(db, order)

    # Enqueue customer push notification inside the same durable transaction when customer-visible
    outbox_id = None
    if to_phase.is_customer_visible:
        outbox_id = enqueue_phase_transition_notification(db, order=order, phase=to_phase, phase_event=phase_event)

    db.commit()

    # Best-effort immediate push dispatch after commit; push failures NEVER affect the committed phase update
    if outbox_id is not None:
        from app.workers.notification_worker import process_outbox_item_safe

        process_outbox_item_safe(outbox_id)

    return PhaseEventOut(
        id=phase_event.id,
        order_id=order.id,
        from_phase_id=phase_event.from_phase_id,
        from_phase_name=from_phase.name if from_phase else None,
        to_phase_id=to_phase.id,
        to_phase_name=to_phase.name,
        changed_by_user_id=actor.id,
        changed_by_name=actor.full_name,
        reason=phase_event.reason,
        is_rework=phase_event.is_rework,
        occurred_at=phase_event.occurred_at,
    )


def _assert_worker_order_access(db: Session, actor: User, order_id: uuid.UUID) -> None:
    if set(actor.role_codes) != {"worker"}:
        return
    worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
    if not worker:
        raise ForbiddenError("Worker profile not found")
    has_order = (
        db.query(WorkerAssignment.id)
        .join(ProductionTask, ProductionTask.id == WorkerAssignment.task_id)
        .filter(
            ProductionTask.order_id == order_id,
            WorkerAssignment.worker_id == worker.id,
            WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]),
        )
        .first()
    )
    if not has_order:
        raise ForbiddenError("Workers can only access orders assigned to them")


def list_order_phase_history(db: Session, order_id: uuid.UUID, actor: Optional[User] = None) -> List[PhaseEventOut]:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order not found")
    if actor:
        _assert_worker_order_access(db, actor, order.id)

    events = (
        db.query(PhaseEvent)
        .filter(PhaseEvent.order_id == order_id)
        .order_by(PhaseEvent.occurred_at.asc())
        .all()
    )
    phases = {p.id: p.name for p in db.query(WorkflowPhase).all()}
    users = {u.id: u.full_name for u in db.query(User).all()}
    return [
        PhaseEventOut(
            id=ev.id,
            order_id=ev.order_id,
            from_phase_id=ev.from_phase_id,
            from_phase_name=phases.get(ev.from_phase_id) if ev.from_phase_id else None,
            to_phase_id=ev.to_phase_id,
            to_phase_name=phases.get(ev.to_phase_id, "Unknown"),
            changed_by_user_id=ev.changed_by_user_id,
            changed_by_name=users.get(ev.changed_by_user_id, "Staff"),
            reason=ev.reason,
            is_rework=ev.is_rework,
            occurred_at=ev.occurred_at,
        )
        for ev in events
    ]


def get_permitted_order_phases(db: Session, order_id: uuid.UUID, actor: User) -> List[WorkflowPhaseOut]:
    order = db.get(Order, order_id)
    if not order:
        raise NotFoundError("Order not found")
    _assert_worker_order_access(db, actor, order.id)
    transitions = (
        db.query(AllowedPhaseTransition)
        .filter(
            AllowedPhaseTransition.workflow_id == order.workflow_id,
            AllowedPhaseTransition.from_phase_id == order.current_phase_id,
        )
        .all()
    )
    target_ids = [t.to_phase_id for t in transitions]
    if not target_ids:
        return []
    phases = (
        db.query(WorkflowPhase)
        .filter(WorkflowPhase.id.in_(target_ids), WorkflowPhase.is_active.is_(True))
        .order_by(WorkflowPhase.sequence_order.asc())
        .all()
    )
    return [WorkflowPhaseOut.model_validate(p) for p in phases]


def get_production_task_detail(db: Session, actor: User, task_id: uuid.UUID) -> ProductionTaskOut:
    task = db.get(ProductionTask, task_id)
    if not task:
        raise NotFoundError("Production task not found")
    if set(actor.role_codes) == {"worker"}:
        worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
        if not worker:
            raise ForbiddenError("Worker profile not found")
        assigned = (
            db.query(WorkerAssignment)
            .filter(
                WorkerAssignment.task_id == task.id,
                WorkerAssignment.worker_id == worker.id,
                WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]),
            )
            .first()
        )
        if not assigned:
            raise ForbiddenError("Workers can only view tasks assigned to them")
    items = list_production_tasks(db, actor, order_id=task.order_id)
    for item in items:
        if item.id == task.id:
            return item
    raise NotFoundError("Production task not found")


def list_production_tasks(
    db: Session,
    actor: User,
    order_id: Optional[uuid.UUID] = None,
    assigned_to_me: bool = False,
) -> List[ProductionTaskOut]:
    query = db.query(ProductionTask)
    if set(actor.role_codes) == {"worker"} and order_id:
        _assert_worker_order_access(db, actor, order_id)
    if order_id:
        query = query.filter(ProductionTask.order_id == order_id)

    is_worker_only = set(actor.role_codes) == {"worker"}
    current_worker_id = None
    if assigned_to_me or is_worker_only:
        worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
        if not worker:
            return []
        current_worker_id = worker.id
        assigned_task_ids = [
            wa.task_id
            for wa in db.query(WorkerAssignment)
            .filter(WorkerAssignment.worker_id == worker.id, WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]))
            .all()
        ]
        if not assigned_task_ids:
            return []
        query = query.filter(ProductionTask.id.in_(assigned_task_ids))

    tasks = query.order_by(ProductionTask.sequence_order.asc(), ProductionTask.created_at.asc()).all()
    order_ids = list({t.order_id for t in tasks})
    orders_map = {o.id: o for o in db.query(Order).filter(Order.id.in_(order_ids)).all()} if order_ids else {}
    offerings_map = {o.id: o for o in db.query(CompanyOffering).all()}
    phases_map = {p.id: p.name for p in db.query(WorkflowPhase).all()}
    req_ids = [o.order_request_id for o in orders_map.values()]
    requests_map = (
        {r.id: r for r in db.query(OrderRequest).filter(OrderRequest.id.in_(req_ids)).all()}
        if req_ids
        else {}
    )
    specs_by_order: dict[uuid.UUID, list[dict]] = {}
    if order_ids:
        for sp in db.query(OrderSpecification).filter(OrderSpecification.order_id.in_(order_ids)).all():
            if sp.order_id:
                specs_by_order.setdefault(sp.order_id, []).append(
                    {"label": sp.spec_label, "value": sp.spec_value}
                )

    workers = {w.id: w.full_name for w in db.query(Worker).all()}
    machines = {m.id: m.name for m in db.query(Machine).all()}

    task_ids = [t.id for t in tasks]
    w_assigns = (
        db.query(WorkerAssignment)
        .filter(WorkerAssignment.task_id.in_(task_ids), WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]))
        .all()
        if task_ids
        else []
    )
    m_allocs = (
        db.query(MachineAllocation)
        .filter(MachineAllocation.task_id.in_(task_ids), MachineAllocation.status.in_(["allocated", "in_use", "released"]))
        .all()
        if task_ids
        else []
    )

    w_by_task: dict[uuid.UUID, list[str]] = {}
    for wa in w_assigns:
        if is_worker_only and wa.worker_id != current_worker_id:
            continue
        w_by_task.setdefault(wa.task_id, []).append(workers.get(wa.worker_id, "Worker"))

    m_by_task: dict[uuid.UUID, list[str]] = {}
    for ma in m_allocs:
        m_by_task.setdefault(ma.task_id, []).append(machines.get(ma.machine_id, "Machine"))

    result: List[ProductionTaskOut] = []
    for t in tasks:
        order = orders_map.get(t.order_id)
        offering = offerings_map.get(order.offering_id) if order else None
        req = requests_map.get(order.order_request_id) if order else None
        instr_parts = [p for p in [offering.instructions if offering else None, req.additional_instructions if req else None] if p]

        result.append(
            ProductionTaskOut(
                id=t.id,
                order_id=t.order_id,
                order_reference=order.order_reference if order else None,
                workflow_phase_id=t.workflow_phase_id,
                phase_name=phases_map.get(t.workflow_phase_id),
                offering_name=offering.name if offering else None,
                order_quantity=order.quantity if order else None,
                order_status=order.status if order else None,
                work_instructions=" | ".join(instr_parts) if instr_parts else None,
                specifications=specs_by_order.get(t.order_id, []),
                task_name=t.task_name,
                task_type=t.task_type,
                sequence_order=t.sequence_order,
                status=t.status,
                required_machine_type=t.required_machine_type,
                required_skill_code=t.required_skill_code,
                planned_duration_minutes=t.planned_duration_minutes,
                duration_source=t.duration_source,
                planned_start_at=t.planned_start_at,
                planned_end_at=t.planned_end_at,
                actual_start_at=t.actual_start_at,
                actual_end_at=t.actual_end_at,
                blocker_reason=t.blocker_reason,
                rework_iteration=t.rework_iteration,
                assigned_worker_names=w_by_task.get(t.id, []),
                allocated_machine_names=m_by_task.get(t.id, []),
            )
        )
    return result


def update_task_progress(
    db: Session, actor: User, task_id: uuid.UUID, payload: TaskProgressUpdateRequest
) -> ProductionTaskOut:
    task = db.get(ProductionTask, task_id)
    if not task:
        raise NotFoundError("Production task not found")

    if set(actor.role_codes) == {"worker"}:
        worker = db.query(Worker).filter(Worker.user_id == actor.id).first()
        if not worker:
            raise ForbiddenError("Worker profile not found")
        has_assignment = (
            db.query(WorkerAssignment)
            .filter(
                WorkerAssignment.task_id == task.id,
                WorkerAssignment.worker_id == worker.id,
                WorkerAssignment.status.in_(["assigned", "in_progress"]),
            )
            .first()
        )
        if not has_assignment:
            raise ForbiddenError("Workers can only update tasks assigned to them")

    now = utc_now()
    task.status = payload.status
    task.blocker_reason = payload.blocker_reason if payload.status == "blocked" else None

    if payload.status == "in_progress" and not task.actual_start_at:
        task.actual_start_at = now
    elif payload.status == "completed":
        if not task.actual_start_at:
            task.actual_start_at = now
        task.actual_end_at = now

        # Capture real historical production time record for future ML training
        order = db.get(Order, task.order_id)
        offering = db.get(CompanyOffering, order.offering_id) if order else None
        actual_minutes = max(
            15,
            int(round((task.actual_end_at - task.actual_start_at).total_seconds() / 60.0))
            or task.planned_duration_minutes,
        )
        # Resolve assigned worker skill band & machine type if available
        wa = (
            db.query(WorkerAssignment)
            .filter(WorkerAssignment.task_id == task.id, WorkerAssignment.status.in_(["assigned", "in_progress", "completed"]))
            .first()
        )
        skill_band = "intermediate"
        if wa:
            wa.status = "completed"
            w = db.get(Worker, wa.worker_id)
            if w and w.skills:
                matching = [s for s in w.skills if s.skill_code == task.required_skill_code]
                skill_band = (matching[0] if matching else w.skills[0]).skill_level

        ma = (
            db.query(MachineAllocation)
            .filter(MachineAllocation.task_id == task.id, MachineAllocation.status.in_(["allocated", "in_use"]))
            .first()
        )
        machine_type = task.required_machine_type or "manual_station"
        if ma:
            ma.status = "released"
            m = db.get(Machine, ma.machine_id)
            if m:
                machine_type = m.machine_type

        db.add(
            ProductionTimeRecord(
                order_id=order.id if order else None,
                task_id=task.id,
                garment_category=offering.category if offering else "general",
                task_type=task.task_type,
                complexity_tier=offering.complexity_tier if offering else "medium",
                quantity=order.quantity if order else 1,
                machine_type=machine_type,
                required_capability=task.required_machine_type or "general",
                worker_skill_band=skill_band,
                planned_duration_minutes=task.planned_duration_minutes,
                actual_duration_minutes=actual_minutes,
                interruption_minutes=payload.interruption_minutes,
                completion_status="completed",
                data_source="production",
                recorded_at=now,
            )
        )

    db.add(
        TaskEvent(
            task_id=task.id,
            actor_user_id=actor.id,
            event_type=f"status_{payload.status}",
            note=payload.note or payload.blocker_reason,
            occurred_at=now,
        )
    )

    order = db.get(Order, task.order_id)
    if order:
        recalculate_order_estimated_completion(db, order)

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="production_task",
        entity_id=task.id,
        action="task_progress_updated",
        summary=f"Task '{task.task_name}' marked '{payload.status}'",
    )
    db.commit()

    items = list_production_tasks(db, actor, order_id=task.order_id)
    for item in items:
        if item.id == task.id:
            return item
    raise NotFoundError("Updated task not found")
