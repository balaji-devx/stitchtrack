import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampUUIDMixin


class Worker(Base, TimestampUUIDMixin):
    __tablename__ = "workers"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    staff_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role_title: Mapped[str] = mapped_column(String(100), nullable=False)
    working_hours_per_day: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    shift_start: Mapped[str] = mapped_column(String(10), default="09:00", nullable=False)
    shift_end: Mapped[str] = mapped_column(String(10), default="18:00", nullable=False)
    max_concurrent_tasks: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)

    skills: Mapped[List["WorkerSkill"]] = relationship(back_populates="worker", cascade="all, delete-orphan")
    availability_windows: Mapped[List["WorkerAvailability"]] = relationship(
        back_populates="worker", cascade="all, delete-orphan"
    )


class WorkerSkill(Base, TimestampUUIDMixin):
    __tablename__ = "worker_skills"
    __table_args__ = (UniqueConstraint("worker_id", "skill_code", name="uq_worker_skills_worker_code"),)

    worker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_code: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    skill_name: Mapped[str] = mapped_column(String(150), nullable=False)
    skill_level: Mapped[str] = mapped_column(String(30), default="intermediate", nullable=False)

    worker: Mapped["Worker"] = relationship(back_populates="skills")


class WorkerAvailability(Base, TimestampUUIDMixin):
    __tablename__ = "worker_availability"

    worker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    worker: Mapped["Worker"] = relationship(back_populates="availability_windows")


class WorkerAssignment(Base, TimestampUUIDMixin):
    __tablename__ = "worker_assignments"

    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    worker_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    planned_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    planned_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="assigned", index=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Machine(Base, TimestampUUIDMixin):
    __tablename__ = "machines"

    machine_code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    machine_type: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    availability_status: Mapped[str] = mapped_column(String(30), default="available", index=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    capabilities: Mapped[List["MachineCapability"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )
    downtimes: Mapped[List["MachineDowntime"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )


class MachineCapability(Base, TimestampUUIDMixin):
    __tablename__ = "machine_capabilities"
    __table_args__ = (UniqueConstraint("machine_id", "capability_code", name="uq_machine_capabilities_code"),)

    machine_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    capability_code: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    capability_name: Mapped[str] = mapped_column(String(150), nullable=False)

    machine: Mapped["Machine"] = relationship(back_populates="capabilities")


class MachineAvailability(Base, TimestampUUIDMixin):
    __tablename__ = "machine_availability"

    machine_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="available", nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class MachineDowntime(Base, TimestampUUIDMixin):
    __tablename__ = "machine_downtime"

    machine_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    recorded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    machine: Mapped["Machine"] = relationship(back_populates="downtimes")


class MachineAllocation(Base, TimestampUUIDMixin):
    __tablename__ = "machine_allocations"

    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    machine_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), index=True, nullable=False
    )
    allocated_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    planned_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    planned_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="allocated", index=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
