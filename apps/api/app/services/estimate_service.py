from datetime import datetime, timedelta
from typing import Tuple

from sqlalchemy.orm import Session

from app.core.timezone import ensure_utc, get_business_tz, utc_now
from app.models.auth import Manufacturer
from app.models.orders import Order
from app.models.production import ProductionTask, WorkflowPhase


def compute_order_baseline_estimate(
    db: Session,
    *,
    garment_category: str,
    complexity_tier: str,
    quantity: int,
    phase: WorkflowPhase,
    worker_skill_band: str = "intermediate",
) -> Tuple[int, str]:
    """Estimate task duration in minutes via the ML estimator service with baseline fallback."""
    from app.ml.estimator import estimate_task_duration

    return estimate_task_duration(
        db=db,
        garment_category=garment_category,
        task_type=phase.code,
        complexity_tier=complexity_tier,
        quantity=quantity,
        machine_type=phase.required_machine_type or "manual_station",
        required_capability=phase.required_machine_type or "general",
        worker_skill_band=worker_skill_band,
        baseline_hours=phase.expected_baseline_hours,
    )


def add_working_minutes(
    start_utc: datetime,
    duration_minutes: int,
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
) -> datetime:
    """Project working duration minutes forward onto the manufacturer's business calendar."""
    if duration_minutes <= 0:
        return ensure_utc(start_utc)

    tz = get_business_tz(tz_name)
    local = ensure_utc(start_utc).astimezone(tz)
    valid_days = set(working_days or [0, 1, 2, 3, 4, 5])
    remaining = duration_minutes

    safety = 0
    while remaining > 0 and safety < 365:
        safety += 1
        if local.weekday() not in valid_days:
            local = (local + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
            continue

        day_start = local.replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
        day_end = local.replace(hour=work_end_hour, minute=0, second=0, microsecond=0)

        if local < day_start:
            local = day_start
        if local >= day_end:
            local = (local + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
            continue

        available_today = int((day_end - local).total_seconds() // 60)
        if remaining <= available_today:
            local = local + timedelta(minutes=remaining)
            remaining = 0
        else:
            remaining -= available_today
            local = (local + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)

    return ensure_utc(local)


def recalculate_order_estimated_completion(db: Session, order: Order) -> datetime:
    """Recalculate an order's estimated completion date from remaining tasks or approved schedule."""
    now = utc_now()
    tasks = (
        db.query(ProductionTask)
        .filter(ProductionTask.order_id == order.id)
        .order_by(ProductionTask.sequence_order.asc())
        .all()
    )

    remaining_tasks = [t for t in tasks if t.status != "completed"]
    if not remaining_tasks:
        order.estimated_completion_at = now
        order.estimate_updated_at = now
        return now

    scheduled_ends = [t.planned_end_at for t in remaining_tasks if t.planned_end_at is not None]
    if order.approved_schedule_plan_id and len(scheduled_ends) == len(remaining_tasks):
        est = max(ensure_utc(dt) for dt in scheduled_ends)
        order.estimated_completion_at = est
        order.estimate_source = "approved_schedule"
        order.estimate_updated_at = now
        return est

    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    working_days = manufacturer.working_days_json if manufacturer else [0, 1, 2, 3, 4, 5]
    work_start = manufacturer.work_start_hour if manufacturer else 9
    work_end = manufacturer.work_end_hour if manufacturer else 18
    tz_name = manufacturer.timezone if manufacturer else "Asia/Kolkata"

    total_remaining_minutes = sum(max(15, t.planned_duration_minutes) for t in remaining_tasks)
    est = add_working_minutes(now, total_remaining_minutes, working_days, work_start, work_end, tz_name)
    sources = {t.duration_source for t in remaining_tasks}
    order.estimated_completion_at = est
    order.estimate_source = "ml_model" if sources == {"ml_model"} else "baseline"
    order.estimate_updated_at = now
    return est
