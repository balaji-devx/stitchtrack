import uuid
from typing import Any, List, Optional

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampUUIDMixin


class CompanyOffering(Base, TimestampUUIDMixin):
    __tablename__ = "company_offerings"

    manufacturer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("manufacturers.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    complexity_tier: Mapped[str] = mapped_column(String(30), default="medium", nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True, nullable=False)
    default_workflow_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("production_workflows.id", ondelete="SET NULL"), nullable=True
    )

    options: Mapped[List["OfferingOption"]] = relationship(
        back_populates="offering", cascade="all, delete-orphan", order_by="OfferingOption.sort_order"
    )
    required_fields: Mapped[List["RequiredOrderField"]] = relationship(
        back_populates="offering", cascade="all, delete-orphan", order_by="RequiredOrderField.sort_order"
    )


class OfferingOption(Base, TimestampUUIDMixin):
    __tablename__ = "offering_options"

    offering_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("company_offerings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    option_group: Mapped[str] = mapped_column(String(100), nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    value: Mapped[str] = mapped_column(String(150), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    offering: Mapped["CompanyOffering"] = relationship(back_populates="options")


class RequiredOrderField(Base, TimestampUUIDMixin):
    __tablename__ = "required_order_fields"

    offering_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("company_offerings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    field_key: Mapped[str] = mapped_column(String(100), nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    field_type: Mapped[str] = mapped_column(String(30), default="text", nullable=False)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    options_json: Mapped[Optional[List[Any]]] = mapped_column(JSON, nullable=True)
    help_text: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    offering: Mapped["CompanyOffering"] = relationship(back_populates="required_fields")
