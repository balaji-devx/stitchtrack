from datetime import date, datetime
from typing import Dict, List, Optional
import uuid

from pydantic import BaseModel


class DeadlineOrderItem(BaseModel):
    id: uuid.UUID
    order_reference: str
    customer_name: str
    offering_name: str
    current_phase_name: str
    requested_completion_date: date
    estimated_completion_at: Optional[datetime]
    is_overdue: bool


class ResourceUtilizationSummary(BaseModel):
    total_active_workers: int
    available_workers: int
    busy_workers: int
    total_active_machines: int
    available_machines: int
    in_use_machines: int
    maintenance_or_unavailable_machines: int


class DashboardOverviewOut(BaseModel):
    incoming_requests_count: int
    under_review_requests_count: int
    confirmed_active_orders_count: int
    on_hold_orders_count: int
    completed_orders_count: int
    overdue_orders_count: int
    approaching_deadlines_count: int
    orders_needing_schedule_count: int
    orders_by_phase: Dict[str, int]
    resources: ResourceUtilizationSummary
    approaching_deadlines: List[DeadlineOrderItem]
    recently_updated_orders: List[DeadlineOrderItem]
