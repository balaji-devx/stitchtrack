from datetime import timedelta
from typing import Dict

from sqlalchemy.orm import Session

from app.core.timezone import utc_now
from app.models.auth import Customer, User
from app.models.offerings import CompanyOffering
from app.models.orders import Order, OrderRequest
from app.models.production import ProductionTask, WorkflowPhase
from app.models.resources import Machine, Worker, WorkerAssignment
from app.schemas.dashboard import DashboardOverviewOut, DeadlineOrderItem, ResourceUtilizationSummary


def get_dashboard_overview(db: Session, actor: User) -> DashboardOverviewOut:
    now = utc_now()
    today = now.date()
    soon_cutoff = today + timedelta(days=3)

    roles = set(actor.role_codes)
    is_worker_only = roles == {"worker"}
    is_supervisor_only = roles == {"supervisor"}
    is_manager_only = roles == {"manager"}

    customers = {c.id: c.full_name for c in db.query(Customer).all()}
    offerings = {o.id: o.name for o in db.query(CompanyOffering).all()}
    phases = {p.id: p.name for p in db.query(WorkflowPhase).all()}

    def _to_item(o: Order) -> DeadlineOrderItem:
        return DeadlineOrderItem(
            id=o.id,
            order_reference=o.order_reference,
            customer_name=customers.get(o.customer_id, "Customer"),
            offering_name=offerings.get(o.offering_id, "Offering"),
            current_phase_name=phases.get(o.current_phase_id, "Unknown"),
            requested_completion_date=o.requested_completion_date,
            estimated_completion_at=o.estimated_completion_at,
            is_overdue=o.status != "completed" and o.requested_completion_date < today,
        )

    if is_worker_only:
        return DashboardOverviewOut(
            incoming_requests_count=0,
            under_review_requests_count=0,
            confirmed_active_orders_count=0,
            on_hold_orders_count=0,
            completed_orders_count=0,
            overdue_orders_count=0,
            approaching_deadlines_count=0,
            orders_needing_schedule_count=0,
            orders_by_phase={},
            resources=ResourceUtilizationSummary(
                total_active_workers=0,
                available_workers=0,
                busy_workers=0,
                total_active_machines=0,
                available_machines=0,
                in_use_machines=0,
                maintenance_or_unavailable_machines=0,
            ),
            approaching_deadlines=[],
            recently_updated_orders=[],
        )

    can_see_requests = not is_supervisor_only
    incoming_count = db.query(OrderRequest).filter(OrderRequest.status == "submitted").count() if can_see_requests else 0
    under_review_count = (
        db.query(OrderRequest).filter(OrderRequest.status == "under_review").count() if can_see_requests else 0
    )

    orders = db.query(Order).all()
    active_orders = [o for o in orders if o.status == "active"]
    on_hold_count = sum(1 for o in orders if o.status == "on_hold")
    completed_count = sum(1 for o in orders if o.status == "completed")

    overdue_orders = [o for o in active_orders if o.requested_completion_date < today]
    approaching_orders = [o for o in active_orders if today <= o.requested_completion_date <= soon_cutoff]
    needing_schedule = [o for o in active_orders if o.approved_schedule_plan_id is None] if not is_manager_only else []

    orders_by_phase: Dict[str, int] = {}
    for o in active_orders:
        p_name = phases.get(o.current_phase_id, "Unknown")
        orders_by_phase[p_name] = orders_by_phase.get(p_name, 0) + 1

    workers = db.query(Worker).filter(Worker.is_active.is_(True)).all()
    machines = db.query(Machine).filter(Machine.is_active.is_(True)).all() if not is_manager_only else []

    resources = ResourceUtilizationSummary(
        total_active_workers=len(workers),
        available_workers=sum(1 for w in workers if w.availability_status == "available"),
        busy_workers=sum(1 for w in workers if w.availability_status == "busy"),
        total_active_machines=len(machines),
        available_machines=sum(1 for m in machines if m.availability_status == "available"),
        in_use_machines=sum(1 for m in machines if m.availability_status == "in_use"),
        maintenance_or_unavailable_machines=sum(
            1 for m in machines if m.availability_status in {"maintenance", "unavailable"}
        ),
    )

    deadline_sorted = sorted(active_orders, key=lambda o: o.requested_completion_date)[:8]
    recent_sorted = sorted(orders, key=lambda o: o.updated_at, reverse=True)[:8]

    return DashboardOverviewOut(
        incoming_requests_count=incoming_count,
        under_review_requests_count=under_review_count,
        confirmed_active_orders_count=len(active_orders),
        on_hold_orders_count=on_hold_count,
        completed_orders_count=completed_count,
        overdue_orders_count=len(overdue_orders),
        approaching_deadlines_count=len(approaching_orders),
        orders_needing_schedule_count=len(needing_schedule),
        orders_by_phase=orders_by_phase,
        resources=resources,
        approaching_deadlines=[_to_item(o) for o in deadline_sorted],
        recently_updated_orders=[_to_item(o) for o in recent_sorted],
    )
