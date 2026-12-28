import uuid
from typing import List

from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError, ValidationDomainError
from app.core.timezone import ensure_utc, utc_now
from app.ml.estimator import estimate_task_duration
from app.models.auth import Manufacturer, User
from app.models.offerings import CompanyOffering
from app.models.optimisation import (
    MLModelVersion,
    ScheduleAssignment,
    SchedulePlan,
    ScheduleRecommendation,
)
from app.models.orders import Order
from app.models.production import ProductionTask, WorkflowPhase
from app.models.resources import (
    Machine,
    MachineAllocation,
    Worker,
    WorkerAssignment,
)
from app.optimisation.solver import (
    SolverMachineInput,
    SolverTaskInput,
    SolverWorkerInput,
    run_schedule_optimisation,
)
from app.schemas.optimisation import (
    MLModelVersionOut,
    ModelEvaluationOut,
    ScheduleApproveWithEditsRequest,
    ScheduleAssignmentOut,
    ScheduleGenerateRequest,
    ScheduleRecommendationOut,
)
from app.services.audit_service import record_audit_event
from app.services.estimate_service import recalculate_order_estimated_completion


def _to_recommendation_out(db: Session, rec: ScheduleRecommendation) -> ScheduleRecommendationOut:
    orders = {o.id: o.order_reference for o in db.query(Order).all()}
    tasks = {t.id: t.task_name for t in db.query(ProductionTask).all()}
    workers = {w.id: w.full_name for w in db.query(Worker).all()}
    machines = {m.id: m.name for m in db.query(Machine).all()}

    return ScheduleRecommendationOut(
        id=rec.id,
        schedule_plan_id=rec.schedule_plan_id,
        target_order_ids_json=rec.target_order_ids_json,
        solver_status=rec.solver_status,
        is_deadline_feasible=rec.is_deadline_feasible,
        infeasibility_reason=rec.infeasibility_reason,
        estimated_completion_at=rec.estimated_completion_at,
        makespan_minutes=rec.makespan_minutes,
        objective_value=rec.objective_value,
        alternatives_json=rec.alternatives_json,
        status=rec.status,
        decision_reason=rec.decision_reason,
        decided_at=rec.decided_at,
        created_at=rec.created_at,
        assignments=[
            ScheduleAssignmentOut(
                id=a.id,
                order_id=a.order_id,
                order_reference=orders.get(a.order_id),
                task_id=a.task_id,
                task_name=tasks.get(a.task_id),
                worker_id=a.worker_id,
                worker_name=workers.get(a.worker_id) if a.worker_id else None,
                machine_id=a.machine_id,
                machine_name=machines.get(a.machine_id) if a.machine_id else None,
                planned_start_at=a.planned_start_at,
                planned_end_at=a.planned_end_at,
                duration_minutes=a.duration_minutes,
                estimation_source=a.estimation_source,
                is_manual_override=a.is_manual_override,
            )
            for a in rec.assignments
        ],
    )


def generate_schedule_recommendation(
    db: Session, actor: User, payload: ScheduleGenerateRequest
) -> ScheduleRecommendationOut:
    orders = db.query(Order).filter(Order.id.in_(payload.order_ids), Order.status == "active").all()
    if len(orders) != len(set(payload.order_ids)):
        raise ValidationDomainError("All selected orders must exist and be in 'active' status")

    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    working_days = manufacturer.working_days_json if manufacturer else [0, 1, 2, 3, 4, 5]
    work_start = manufacturer.work_start_hour if manufacturer else 9
    work_end = manufacturer.work_end_hour if manufacturer else 18
    tz_name = manufacturer.timezone if manufacturer else "Asia/Kolkata"

    offerings = {o.id: o for o in db.query(CompanyOffering).all()}
    phases = {p.id: p for p in db.query(WorkflowPhase).all()}
    order_map = {o.id: o for o in orders}

    tasks = (
        db.query(ProductionTask)
        .filter(
            ProductionTask.order_id.in_([o.id for o in orders]),
            ProductionTask.status != "completed",
        )
        .order_by(ProductionTask.sequence_order.asc())
        .all()
    )
    if not tasks:
        raise ValidationDomainError("Selected orders have no remaining uncompleted production tasks")

    solver_tasks: List[SolverTaskInput] = []
    for t in tasks:
        order = order_map[t.order_id]
        offering = offerings.get(order.offering_id)
        phase = phases.get(t.workflow_phase_id)
        dur_min, source = estimate_task_duration(
            db=db,
            garment_category=offering.category if offering else "general",
            task_type=t.task_type,
            complexity_tier=offering.complexity_tier if offering else "medium",
            quantity=order.quantity,
            machine_type=t.required_machine_type or "manual_station",
            required_capability=t.required_machine_type or "general",
            worker_skill_band="intermediate",
            baseline_hours=phase.expected_baseline_hours if phase else 4.0,
        )
        solver_tasks.append(
            SolverTaskInput(
                task_id=t.id,
                order_id=order.id,
                order_reference=order.order_reference,
                task_name=t.task_name,
                sequence_order=t.sequence_order,
                duration_minutes=dur_min,
                estimation_source=source,
                required_machine_type=t.required_machine_type,
                required_skill_code=t.required_skill_code,
                requested_completion_date=order.requested_completion_date,
            )
        )

    target_task_ids = {t.id for t in tasks}
    db_workers = (
        db.query(Worker)
        .options(selectinload(Worker.skills), selectinload(Worker.availability_windows))
        .filter(Worker.is_active.is_(True), Worker.availability_status != "unavailable")
        .all()
    )
    solver_workers: List[SolverWorkerInput] = []
    for w in db_workers:
        blocked = [
            (av.start_at, av.end_at)
            for av in w.availability_windows
            if not av.is_available
        ]
        other_assigns = (
            db.query(WorkerAssignment)
            .filter(
                WorkerAssignment.worker_id == w.id,
                WorkerAssignment.status.in_(["assigned", "in_progress"]),
                WorkerAssignment.task_id.notin_(target_task_ids),
            )
            .all()
        )
        for oa in other_assigns:
            if oa.planned_start_at and oa.planned_end_at:
                blocked.append((oa.planned_start_at, oa.planned_end_at))
        solver_workers.append(
            SolverWorkerInput(
                worker_id=w.id,
                full_name=w.full_name,
                skill_codes={s.skill_code for s in w.skills},
                max_concurrent_tasks=w.max_concurrent_tasks,
                blocked_intervals_utc=blocked,
            )
        )

    db_machines = (
        db.query(Machine)
        .options(selectinload(Machine.capabilities), selectinload(Machine.downtimes))
        .filter(
            Machine.is_active.is_(True),
            Machine.availability_status.notin_(["unavailable", "maintenance"]),
        )
        .all()
    )
    solver_machines: List[SolverMachineInput] = []
    for m in db_machines:
        blocked = [(dt.start_at, dt.end_at) for dt in m.downtimes]
        other_allocs = (
            db.query(MachineAllocation)
            .filter(
                MachineAllocation.machine_id == m.id,
                MachineAllocation.status.in_(["allocated", "in_use"]),
                MachineAllocation.task_id.notin_(target_task_ids),
            )
            .all()
        )
        for oa in other_allocs:
            if oa.planned_start_at and oa.planned_end_at:
                blocked.append((oa.planned_start_at, oa.planned_end_at))
        solver_machines.append(
            SolverMachineInput(
                machine_id=m.id,
                name=m.name,
                machine_type=m.machine_type,
                capability_codes={c.capability_code for c in m.capabilities},
                blocked_intervals_utc=blocked,
            )
        )

    planning_start = ensure_utc(payload.planning_start_at) if payload.planning_start_at else utc_now()
    output = run_schedule_optimisation(
        planning_start_utc=planning_start,
        tasks=solver_tasks,
        workers=solver_workers,
        machines=solver_machines,
        working_days=working_days,
        work_start_hour=work_start,
        work_end_hour=work_end,
        tz_name=tz_name,
        include_alternatives=payload.include_alternatives,
    )

    rec = ScheduleRecommendation(
        created_by_user_id=actor.id,
        target_order_ids_json=[str(oid) for oid in payload.order_ids],
        solver_status=output.solver_status,
        is_deadline_feasible=output.is_deadline_feasible,
        infeasibility_reason=output.infeasibility_reason,
        estimated_completion_at=output.estimated_completion_at,
        makespan_minutes=output.makespan_minutes,
        objective_value=output.objective_value,
        alternatives_json=output.alternatives,
        status="pending_review",
    )
    db.add(rec)
    db.flush()

    for asgn in output.assignments:
        db.add(
            ScheduleAssignment(
                recommendation_id=rec.id,
                order_id=asgn.order_id,
                task_id=asgn.task_id,
                worker_id=asgn.worker_id,
                machine_id=asgn.machine_id,
                planned_start_at=asgn.planned_start_at,
                planned_end_at=asgn.planned_end_at,
                duration_minutes=asgn.duration_minutes,
                estimation_source=asgn.estimation_source,
                is_manual_override=False,
            )
        )

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="schedule_recommendation",
        entity_id=rec.id,
        action="schedule_recommended",
        summary=f"Generated schedule recommendation ({rec.solver_status}, feasible={rec.is_deadline_feasible}) for {len(orders)} order(s)",
    )
    db.commit()
    return get_recommendation(db, rec.id)


def list_recommendations(db: Session) -> List[ScheduleRecommendationOut]:
    recs = (
        db.query(ScheduleRecommendation)
        .options(selectinload(ScheduleRecommendation.assignments))
        .order_by(ScheduleRecommendation.created_at.desc())
        .limit(30)
        .all()
    )
    return [_to_recommendation_out(db, r) for r in recs]


def get_recommendation(db: Session, rec_id: uuid.UUID) -> ScheduleRecommendationOut:
    rec = (
        db.query(ScheduleRecommendation)
        .options(selectinload(ScheduleRecommendation.assignments))
        .filter(ScheduleRecommendation.id == rec_id)
        .first()
    )
    if not rec:
        raise NotFoundError("Schedule recommendation not found")
    return _to_recommendation_out(db, rec)


def approve_recommendation(
    db: Session,
    actor: User,
    rec_id: uuid.UUID,
    payload: ScheduleApproveWithEditsRequest,
    is_modified: bool = False,
) -> ScheduleRecommendationOut:
    rec = (
        db.query(ScheduleRecommendation)
        .options(selectinload(ScheduleRecommendation.assignments))
        .filter(ScheduleRecommendation.id == rec_id)
        .first()
    )
    if not rec:
        raise NotFoundError("Schedule recommendation not found")
    if rec.status != "pending_review":
        raise ValidationDomainError(f"Recommendation is already '{rec.status}'")
    if not rec.assignments:
        raise ValidationDomainError("Cannot approve an infeasible recommendation with no assignments")

    edits_by_id = {e.assignment_id: e for e in payload.edits}
    now = utc_now()

    latest_plan = db.query(SchedulePlan).order_by(SchedulePlan.plan_version.desc()).first()
    next_version = (latest_plan.plan_version + 1) if latest_plan else 1

    # Supersede older active plans for overlapping orders if needed, and create new approved SchedulePlan
    plan = SchedulePlan(
        plan_version=next_version,
        name=f"Approved Production Schedule v{next_version}",
        created_by_user_id=rec.created_by_user_id,
        approved_by_user_id=actor.id,
        status="approved",
        objective_summary=payload.decision_reason,
        approved_at=now,
    )
    db.add(plan)
    db.flush()

    touched_order_ids = set()
    for sa in rec.assignments:
        if sa.id in edits_by_id:
            edit = edits_by_id[sa.id]
            if edit.worker_id is not None:
                sa.worker_id = edit.worker_id
            if edit.machine_id is not None:
                sa.machine_id = edit.machine_id
            if edit.planned_start_at is not None:
                sa.planned_start_at = ensure_utc(edit.planned_start_at)
            if edit.planned_end_at is not None:
                sa.planned_end_at = ensure_utc(edit.planned_end_at)
            if sa.planned_end_at <= sa.planned_start_at:
                raise ValidationDomainError("Edited planned end time must be after planned start time")
            sa.duration_minutes = max(15, int((sa.planned_end_at - sa.planned_start_at).total_seconds() // 60))
            sa.is_manual_override = True
            is_modified = True

        task = db.get(ProductionTask, sa.task_id)
        if not task:
            continue
        touched_order_ids.add(sa.order_id)
        task.planned_start_at = sa.planned_start_at
        task.planned_end_at = sa.planned_end_at
        task.planned_duration_minutes = sa.duration_minutes
        task.duration_source = sa.estimation_source

        # Apply live worker assignment
        if sa.worker_id:
            db.query(WorkerAssignment).filter(
                WorkerAssignment.task_id == task.id,
                WorkerAssignment.status.in_(["assigned", "in_progress"]),
            ).update({"status": "reassigned"})
            db.add(
                WorkerAssignment(
                    task_id=task.id,
                    worker_id=sa.worker_id,
                    assigned_by_user_id=actor.id,
                    planned_start_at=sa.planned_start_at,
                    planned_end_at=sa.planned_end_at,
                    status="assigned",
                    notes=f"Applied from schedule plan v{next_version}",
                )
            )

        # Apply live machine allocation
        if sa.machine_id:
            db.query(MachineAllocation).filter(
                MachineAllocation.task_id == task.id,
                MachineAllocation.status.in_(["allocated", "in_use"]),
            ).update({"status": "cancelled"})
            db.add(
                MachineAllocation(
                    task_id=task.id,
                    machine_id=sa.machine_id,
                    allocated_by_user_id=actor.id,
                    planned_start_at=sa.planned_start_at,
                    planned_end_at=sa.planned_end_at,
                    status="allocated",
                    notes=f"Applied from schedule plan v{next_version}",
                )
            )

    db.flush()
    for oid in touched_order_ids:
        order = db.get(Order, oid)
        if order:
            order.approved_schedule_plan_id = plan.id
            recalculate_order_estimated_completion(db, order)

    rec.schedule_plan_id = plan.id
    rec.status = "modified_approved" if is_modified else "approved"
    rec.decision_reason = payload.decision_reason
    rec.decided_by_user_id = actor.id
    rec.decided_at = now

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="schedule_plan",
        entity_id=plan.id,
        action="schedule_approved",
        summary=f"Approved schedule plan v{next_version} ({rec.status}) for {len(touched_order_ids)} order(s)",
        details={"recommendation_id": str(rec.id), "reason": payload.decision_reason},
    )
    db.commit()
    return get_recommendation(db, rec.id)


def reject_recommendation(
    db: Session, actor: User, rec_id: uuid.UUID, reason: str | None
) -> ScheduleRecommendationOut:
    rec = db.get(ScheduleRecommendation, rec_id)
    if not rec:
        raise NotFoundError("Schedule recommendation not found")
    if rec.status != "pending_review":
        raise ValidationDomainError(f"Recommendation is already '{rec.status}'")

    rec.status = "rejected"
    rec.decision_reason = reason or "Rejected by authorised manufacturer staff"
    rec.decided_by_user_id = actor.id
    rec.decided_at = utc_now()

    record_audit_event(
        db,
        actor_user_id=actor.id,
        entity_type="schedule_recommendation",
        entity_id=rec.id,
        action="schedule_rejected",
        summary=f"Rejected schedule recommendation {rec.id}; live production assignments unchanged",
        details={"reason": rec.decision_reason},
    )
    db.commit()
    return get_recommendation(db, rec.id)


def list_ml_models(db: Session) -> List[MLModelVersionOut]:
    models = (
        db.query(MLModelVersion)
        .options(selectinload(MLModelVersion.evaluations))
        .order_by(MLModelVersion.created_at.desc())
        .all()
    )
    return [
        MLModelVersionOut(
            id=m.id,
            model_version=m.model_version,
            algorithm=m.algorithm,
            status=m.status,
            data_source=m.data_source,
            sample_count=m.sample_count,
            training_date_start=m.training_date_start,
            training_date_end=m.training_date_end,
            feature_columns_json=m.feature_columns_json,
            limitations=m.limitations,
            trained_at=m.trained_at,
            evaluations=[ModelEvaluationOut.model_validate(e) for e in m.evaluations],
        )
        for m in models
    ]
