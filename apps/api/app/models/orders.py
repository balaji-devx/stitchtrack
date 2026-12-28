import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Date, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampUUIDMixin


class OrderRequest(Base, TimestampUUIDMixin):
    __tablename__ = "order_requests"

    request_reference: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    offering_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("company_offerings.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    requested_completion_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="submitted", index=True, nullable=False)
    customer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    customer_phone: Mapped[str] = mapped_column(String(50), nullable=False)
    customer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    additional_instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    internal_review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    specifications: Mapped[List["OrderSpecification"]] = relationship(
        back_populates="order_request", cascade="all, delete-orphan"
    )
    attachments: Mapped[List["Attachment"]] = relationship(
        back_populates="order_request", cascade="all, delete-orphan"
    )
    confirmed_order: Mapped[Optional["Order"]] = relationship(back_populates="order_request", uselist=False)


class Order(Base, TimestampUUIDMixin):
    __tablename__ = "orders"

    order_reference: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    order_request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("order_requests.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    offering_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("company_offerings.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_workflows.id", ondelete="RESTRICT"), nullable=False
    )
    current_phase_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workflow_phases.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active", index=True, nullable=False)
    requested_completion_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    estimated_completion_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    estimate_source: Mapped[str] = mapped_column(String(40), default="baseline", nullable=False)
    estimate_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_schedule_plan_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("schedule_plans.id", ondelete="SET NULL"), nullable=True
    )
    internal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    order_request: Mapped["OrderRequest"] = relationship(back_populates="confirmed_order")
    specifications: Mapped[List["OrderSpecification"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderSpecification(Base, TimestampUUIDMixin):
    __tablename__ = "order_specifications"

    order_request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("order_requests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    order_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE"), index=True, nullable=True
    )
    spec_key: Mapped[str] = mapped_column(String(100), nullable=False)
    spec_label: Mapped[str] = mapped_column(String(200), nullable=False)
    spec_value: Mapped[str] = mapped_column(Text, nullable=False)
    selected_options_json: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    order_request: Mapped["OrderRequest"] = relationship(back_populates="specifications")
    order: Mapped[Optional["Order"]] = relationship(back_populates="specifications")


class Attachment(Base, TimestampUUIDMixin):
    __tablename__ = "attachments"

    order_request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("order_requests.id", ondelete="CASCADE"), index=True, nullable=False
    )
    uploaded_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)

    order_request: Mapped["OrderRequest"] = relationship(back_populates="attachments")
