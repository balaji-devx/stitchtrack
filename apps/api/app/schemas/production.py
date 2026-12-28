import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class WorkflowPhaseIn(BaseModel):
    id: Optional[uuid.UUID] = None
    code: str = Field(min_length=2, max_length=64, pattern="^[a-z0-9_]+$")
    name: str = Field(min_length=2, max_length=150)
    customer_label: str = Field(min_length=2, max_length=150)
    sequence_order: int = Field(ge=1)
    is_customer_visible: bool = True
    is_optional: bool = False
    is_repeatable: bool = False
    is_terminal: bool = False
    expected_baseline_hours: float = Field(default=4.0, gt=0)
    requires_machine: bool = False
    required_machine_type: Optional[str] = None
    required_skill_code: Optional[str] = None
    is_active: bool = True


class WorkflowPhaseOut(ORMBase):
    id: uuid.UUID
    workflow_id: uuid.UUID
    code: str
    name: str
    customer_label: str
    sequence_order: int
    is_customer_visible: bool
    is_optional: bool
    is_repeatable: bool
    is_terminal: bool
    expected_baseline_hours: float
    requires_machine: bool
    required_machine_type: Optional[str]
    required_skill_code: Optional[str]
    is_active: bool


class AllowedTransitionIn(BaseModel):
    from_phase_code: str
    to_phase_code: str


class AllowedTransitionOut(BaseModel):
    id: uuid.UUID
    from_phase_id: uuid.UUID
    to_phase_id: uuid.UUID
    from_phase_code: str
    to_phase_code: str


class ProductionWorkflowOut(ORMBase):
    id: uuid.UUID
    name: str
    description: Optional[str]
    is_default: bool
    is_active: bool
    phases: List[WorkflowPhaseOut]
    transitions: List[AllowedTransitionOut]


class WorkflowConfigUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    description: Optional[str] = None
    phases: List[WorkflowPhaseIn]
    transitions: List[AllowedTransitionIn]


class PhaseTransitionRequest(BaseModel):
    to_phase_id: uuid.UUID
    reason: Optional[str] = Field(default=None, max_length=500)


class PhaseEventOut(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    from_phase_id: Optional[uuid.UUID]
    from_phase_name: Optional[str]
    to_phase_id: uuid.UUID
    to_phase_name: str
    changed_by_user_id: uuid.UUID
    changed_by_name: str
    reason: Optional[str]
    is_rework: bool
    occurred_at: datetime


class ProductionTaskOut(ORMBase):
    id: uuid.UUID
    order_id: uuid.UUID
    order_reference: Optional[str] = None
    workflow_phase_id: uuid.UUID
    phase_name: Optional[str] = None
    offering_name: Optional[str] = None
    order_quantity: Optional[int] = None
    order_status: Optional[str] = None
    work_instructions: Optional[str] = None
    specifications: List[dict] = Field(default_factory=list)
    task_name: str
    task_type: str
    sequence_order: int
    status: str
    required_machine_type: Optional[str]
    required_skill_code: Optional[str]
    planned_duration_minutes: int
    duration_source: str
    planned_start_at: Optional[datetime]
    planned_end_at: Optional[datetime]
    actual_start_at: Optional[datetime]
    actual_end_at: Optional[datetime]
    blocker_reason: Optional[str]
    rework_iteration: int
    assigned_worker_names: List[str] = Field(default_factory=list)
    allocated_machine_names: List[str] = Field(default_factory=list)


class TaskProgressUpdateRequest(BaseModel):
    status: str = Field(pattern="^(pending|ready|in_progress|blocked|completed)$")
    blocker_reason: Optional[str] = Field(default=None, max_length=500)
    note: Optional[str] = Field(default=None, max_length=500)
    interruption_minutes: int = Field(default=0, ge=0, le=10000)
