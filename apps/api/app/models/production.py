import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezone import utc_now
from app.db.base import Base, TimestampUUIDMixin


class ProductionWorkflow(Base, TimestampUUIDMixin):
    __tablename__ = "production_workflows"

    manufacturer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("manufacturers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    phases: Mapped[List["WorkflowPhase"]] = relationship(
        back_populates="workflow", cascade="all, delete-orphan", order_by="WorkflowPhase.sequence_order"
    )


class WorkflowPhase(Base, TimestampUUIDMixin):
    __tablename__ = "workflow_phases"
    __table_args__ = (UniqueConstraint("workflow_id", "code", name="uq_workflow_phases_workflow_code"),)

    workflow_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_workflows.id", ondelete="CASCADE"), index=True, nullable=False
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    customer_label: Mapped[str] = mapped_column(String(150), nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    is_customer_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_repeatable: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_terminal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    expected_baseline_hours: Mapped[float] = mapped_column(Float, default=4.0, nullable=False)
    requires_machine: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    required_machine_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    required_skill_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    workflow: Mapped["ProductionWorkflow"] = relationship(back_populates="phases")


class AllowedPhaseTransition(Base, TimestampUUIDMixin):
    __tablename__ = "allowed_phase_transitions"
    __table_args__ = (
        UniqueConstraint("workflow_id", "from_phase_id", "to_phase_id", name="uq_allowed_phase_transition"),
    )

    workflow_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_workflows.id", ondelete="CASCADE"), index=True, nullable=False
    )
    from_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="CASCADE"), nullable=False
    )
    to_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="CASCADE"), nullable=False
    )


class ProductionTask(Base, TimestampUUIDMixin):
    __tablename__ = "production_tasks"

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    workflow_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    task_name: Mapped[str] = mapped_column(String(200), nullable=False)
    task_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="pending", index=True, nullable=False)
    required_machine_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    required_skill_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    planned_duration_minutes: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    duration_source: Mapped[str] = mapped_column(String(30), default="baseline", nullable=False)
    planned_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    planned_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    blocker_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    rework_iteration: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class PhaseEvent(Base, TimestampUUIDMixin):
    __tablename__ = "phase_events"

    order_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=False
    )
    from_phase_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="SET NULL"), nullable=True
    )
    to_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="RESTRICT"), nullable=False
    )
    changed_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_rework: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)


class TaskEvent(Base, TimestampUUIDMixin):
    __tablename__ = "task_events"

    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class ProductionTimeRecord(Base, TimestampUUIDMixin):
    __tablename__ = "production_time_records"

    order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="SET NULL"), index=True, nullable=True
    )
    task_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_tasks.id", ondelete="SET NULL"), index=True, nullable=True
    )
    garment_category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    task_type: Mapped[str] = mapped_column(String(80), index=True, nullable=False)
    complexity_tier: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    machine_type: Mapped[str] = mapped_column(String(100), nullable=False)
    required_capability: Mapped[str] = mapped_column(String(100), nullable=False)
    worker_skill_band: Mapped[str] = mapped_column(String(30), nullable=False)
    planned_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    actual_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    interruption_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_status: Mapped[str] = mapped_column(String(30), default="completed", nullable=False)
    data_source: Mapped[str] = mapped_column(String(30), default="production", index=True, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, index=True, nullable=False)
