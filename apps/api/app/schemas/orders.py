import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMBase


class SpecificationEntryIn(BaseModel):
    spec_key: str = Field(min_length=1, max_length=100)
    spec_label: str = Field(min_length=1, max_length=200)
    spec_value: str = Field(min_length=1, max_length=1000)
    selected_options_json: Optional[Dict[str, Any]] = None


class SpecificationEntryOut(ORMBase):
    id: uuid.UUID
    spec_key: str
    spec_label: str
    spec_value: str
    selected_options_json: Optional[Dict[str, Any]]


class AttachmentOut(ORMBase):
    id: uuid.UUID
    original_filename: str
    content_type: str
    size_bytes: int
    created_at: datetime


class OrderRequestCreate(BaseModel):
    offering_id: uuid.UUID
    quantity: int = Field(ge=1, le=100000)
    requested_completion_date: date
    customer_name: str = Field(min_length=2, max_length=200)
    customer_phone: str = Field(min_length=6, max_length=50)
    customer_email: EmailStr
    additional_instructions: Optional[str] = Field(default=None, max_length=2000)
    specifications: List[SpecificationEntryIn] = Field(default_factory=list)


class CustomerOrderRequestOut(ORMBase):
    id: uuid.UUID
    request_reference: str
    offering_id: uuid.UUID
    offering_name: str
    quantity: int
    requested_completion_date: date
    status: str
    customer_name: str
    customer_phone: str
    customer_email: str
    additional_instructions: Optional[str]
    specifications: List[SpecificationEntryOut]
    attachments: List[AttachmentOut]
    confirmed_order_id: Optional[uuid.UUID] = None
    confirmed_order_reference: Optional[str] = None
    manufacturer_contact: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime


class ManufacturerOrderRequestOut(CustomerOrderRequestOut):
    customer_id: uuid.UUID
    internal_review_notes: Optional[str]
    reviewed_by_user_id: Optional[uuid.UUID]
    reviewed_at: Optional[datetime]


class RequestReviewAction(BaseModel):
    internal_review_notes: Optional[str] = Field(default=None, max_length=2000)


class RequestConfirmAction(BaseModel):
    internal_review_notes: Optional[str] = Field(default=None, max_length=2000)
    workflow_id: Optional[uuid.UUID] = None


class CustomerTimelinePhaseOut(BaseModel):
    phase_id: uuid.UUID
    code: str
    label: str
    sequence_order: int
    state: str  # completed | current | upcoming
    completed_at: Optional[datetime] = None


class CustomerAllocatedMachineOut(BaseModel):
    machine_name: str
    machine_type: str


class CustomerOrderSummaryOut(BaseModel):
    id: uuid.UUID
    order_reference: str
    offering_name: str
    quantity: int
    status: str
    current_phase_name: str
    requested_completion_date: date
    estimated_completion_at: Optional[datetime]
    updated_at: datetime


class CustomerOrderTrackingOut(BaseModel):
    """Strictly customer-safe order tracking projection.
    Never includes worker details, internal notes, ML confidence/diagnostics, or factory machine lists.
    """

    id: uuid.UUID
    order_reference: str
    offering_name: str
    quantity: int
    status: str
    current_phase_name: str
    phase_timeline: List[CustomerTimelinePhaseOut]
    allocated_machines: List[CustomerAllocatedMachineOut]
    estimated_completion_at: Optional[datetime]
    last_updated_at: datetime


class ManufacturerOrderSummaryOut(BaseModel):
    id: uuid.UUID
    order_reference: str
    customer_id: uuid.UUID
    customer_name: str
    offering_id: uuid.UUID
    offering_name: str
    quantity: int
    status: str
    current_phase_id: uuid.UUID
    current_phase_name: str
    requested_completion_date: date
    estimated_completion_at: Optional[datetime]
    estimate_source: str
    is_overdue: bool
    created_at: datetime
    updated_at: datetime


class ManufacturerOrderDetailOut(ManufacturerOrderSummaryOut):
    workflow_id: uuid.UUID
    internal_notes: Optional[str]
    specifications: List[SpecificationEntryOut]
    estimate_updated_at: Optional[datetime]
    approved_schedule_plan_id: Optional[uuid.UUID]


class OrderStatusUpdateRequest(BaseModel):
    status: str = Field(pattern="^(active|on_hold|completed|cancelled)$")
    internal_notes: Optional[str] = Field(default=None, max_length=2000)
