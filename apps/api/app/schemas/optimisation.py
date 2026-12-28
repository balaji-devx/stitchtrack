import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class ScheduleGenerateRequest(BaseModel):
    order_ids: List[uuid.UUID] = Field(min_length=1)
    include_alternatives: bool = True
    planning_start_at: Optional[datetime] = None


class ScheduleAssignmentOut(ORMBase):
    id: uuid.UUID
    order_id: uuid.UUID
    order_reference: Optional[str] = None
    task_id: uuid.UUID
    task_name: Optional[str] = None
    worker_id: Optional[uuid.UUID]
    worker_name: Optional[str] = None
    machine_id: Optional[uuid.UUID]
    machine_name: Optional[str] = None
    planned_start_at: datetime
    planned_end_at: datetime
    duration_minutes: int
    estimation_source: str
    is_manual_override: bool


class ScheduleRecommendationOut(ORMBase):
    id: uuid.UUID
    schedule_plan_id: Optional[uuid.UUID]
    target_order_ids_json: List[str]
    solver_status: str
    is_deadline_feasible: bool
    infeasibility_reason: Optional[str]
    estimated_completion_at: Optional[datetime]
    makespan_minutes: int
    objective_value: float
    alternatives_json: List[Dict[str, Any]]
    status: str
    decision_reason: Optional[str]
    decided_at: Optional[datetime]
    created_at: datetime
    assignments: List[ScheduleAssignmentOut]


class ScheduleDecisionRequest(BaseModel):
    decision_reason: Optional[str] = Field(default=None, max_length=500)


class ScheduleAssignmentEditItem(BaseModel):
    assignment_id: uuid.UUID
    worker_id: Optional[uuid.UUID] = None
    machine_id: Optional[uuid.UUID] = None
    planned_start_at: Optional[datetime] = None
    planned_end_at: Optional[datetime] = None


class ScheduleApproveWithEditsRequest(BaseModel):
    decision_reason: str = Field(min_length=3, max_length=500)
    edits: List[ScheduleAssignmentEditItem] = Field(default_factory=list)


class ModelEvaluationOut(ORMBase):
    id: uuid.UUID
    mae_minutes: float
    rmse_minutes: float
    r2_score: Optional[float]
    validation_sample_count: int
    split_strategy: str
    evaluated_at: datetime
    notes: Optional[str]


class MLModelVersionOut(ORMBase):
    id: uuid.UUID
    model_version: str
    algorithm: str
    status: str
    data_source: str
    sample_count: int
    training_date_start: Optional[datetime]
    training_date_end: Optional[datetime]
    feature_columns_json: List[str]
    limitations: Optional[str]
    trained_at: Optional[datetime]
    evaluations: List[ModelEvaluationOut] = Field(default_factory=list)
