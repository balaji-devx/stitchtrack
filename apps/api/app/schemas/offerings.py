import uuid
from typing import Any, List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class OfferingOptionIn(BaseModel):
    option_group: str = Field(min_length=1, max_length=100)
    label: str = Field(min_length=1, max_length=150)
    value: str = Field(min_length=1, max_length=150)
    sort_order: int = 0
    is_active: bool = True


class OfferingOptionOut(ORMBase):
    id: uuid.UUID
    option_group: str
    label: str
    value: str
    sort_order: int
    is_active: bool


class RequiredOrderFieldIn(BaseModel):
    field_key: str = Field(min_length=1, max_length=100, pattern="^[a-z0-9_]+$")
    label: str = Field(min_length=1, max_length=200)
    field_type: str = Field(default="text", pattern="^(text|number|select|date|boolean)$")
    is_required: bool = True
    options_json: Optional[List[Any]] = None
    help_text: Optional[str] = Field(default=None, max_length=300)
    sort_order: int = 0


class RequiredOrderFieldOut(ORMBase):
    id: uuid.UUID
    field_key: str
    label: str
    field_type: str
    is_required: bool
    options_json: Optional[List[Any]]
    help_text: Optional[str]
    sort_order: int


class ManufacturerContactOut(BaseModel):
    name: str
    phone: str
    email: str
    address: Optional[str] = None


class OfferingPublicOut(ORMBase):
    id: uuid.UUID
    name: str
    category: str
    description: str
    complexity_tier: str
    instructions: Optional[str]
    is_active: bool
    options: List[OfferingOptionOut]
    required_fields: List[RequiredOrderFieldOut]
    manufacturer_contact: Optional[ManufacturerContactOut] = None


class OfferingCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5, max_length=2000)
    complexity_tier: str = Field(default="medium", pattern="^(low|medium|high)$")
    instructions: Optional[str] = None
    is_active: bool = True
    default_workflow_id: Optional[uuid.UUID] = None
    options: List[OfferingOptionIn] = Field(default_factory=list)
    required_fields: List[RequiredOrderFieldIn] = Field(default_factory=list)


class OfferingUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    complexity_tier: Optional[str] = Field(default=None, pattern="^(low|medium|high)$")
    instructions: Optional[str] = None
    is_active: Optional[bool] = None
    default_workflow_id: Optional[uuid.UUID] = None
    options: Optional[List[OfferingOptionIn]] = None
    required_fields: Optional[List[RequiredOrderFieldIn]] = None
