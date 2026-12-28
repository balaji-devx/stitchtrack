import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezone import utc_now
from app.db.base import Base, TimestampUUIDMixin


class MLModelVersion(Base, TimestampUUIDMixin):
    __tablename__ = "ml_model_versions"

    model_version: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="baseline", index=True, nullable=False)
    data_source: Mapped[str] = mapped_column(String(40), default="none", nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    training_date_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    training_date_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    artifact_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    feature_columns_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    trained_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    evaluations: Mapped[List["ModelEvaluation"]] = relationship(
        back_populates="model_version", cascade="all, delete-orphan"
    )


class ModelEvaluation(Base, TimestampUUIDMixin):
    __tablename__ = "model_evaluations"

    model_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ml_model_versions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    mae_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    rmse_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    r2_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    validation_sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    split_strategy: Mapped[str] = mapped_column(String(80), default="chronological_holdout", nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    model_version: Mapped["MLModelVersion"] = relationship(back_populates="evaluations")


class SchedulePlan(Base, TimestampUUIDMixin):
    __tablename__ = "schedule_plans"

    plan_version: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    approved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True, nullable=False)
    objective_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ScheduleRecommendation(Base, TimestampUUIDMixin):
    __tablename__ = "schedule_recommendations"

    schedule_plan_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("schedule_plans.id", ondelete="SET NULL"), nullable=True
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    target_order_ids_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    solver_status: Mapped[str] = mapped_column(String(40), nullable=False)
    is_deadline_feasible: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    infeasibility_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_completion_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    makespan_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    objective_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    alternatives_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="pending_review", index=True, nullable=False)
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    assignments: Mapped[List["ScheduleAssignment"]] = relationship(
        back_populates="recommendation", cascade="all, delete-orphan", order_by="ScheduleAssignment.planned_start_at"
    )


class ScheduleAssignment(Base, TimestampUUIDMixin):
    __tablename__ = "schedule_assignments"

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("schedule_recommendations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    worker_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workers.id", ondelete="SET NULL"), nullable=True
    )
    machine_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="SET NULL"), nullable=True
    )
    planned_start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    planned_end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    estimation_source: Mapped[str] = mapped_column(String(30), default="baseline", nullable=False)
    is_manual_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    recommendation: Mapped["ScheduleRecommendation"] = relationship(back_populates="assignments")
