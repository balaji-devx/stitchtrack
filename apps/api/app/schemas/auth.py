from datetime import datetime
from typing import List, Optional
import uuid

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMBase


class CustomerRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    phone: str = Field(min_length=6, max_length=50)
    company_name: Optional[str] = Field(default=None, max_length=200)
    address: Optional[str] = Field(default=None, max_length=500)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class UserSummary(ORMBase):
    id: uuid.UUID
    email: str
    full_name: str
    phone: Optional[str]
    subject_type: str
    roles: List[str]
    is_active: bool


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserSummary


class StaffCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=50)
    role_code: str = Field(pattern="^(owner_admin|manager|supervisor|worker)$")


class StaffUpdateRolesRequest(BaseModel):
    role_codes: List[str] = Field(min_length=1)
    is_active: Optional[bool] = None


class ManufacturerSettingsOut(ORMBase):
    id: uuid.UUID
    name: str
    phone: str
    email: str
    address: Optional[str]
    timezone: str
    working_days_json: List[int]
    work_start_hour: int
    work_end_hour: int


class ManufacturerSettingsUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    phone: Optional[str] = Field(default=None, min_length=5, max_length=50)
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    timezone: Optional[str] = None
    working_days_json: Optional[List[int]] = None
    work_start_hour: Optional[int] = Field(default=None, ge=0, le=23)
    work_end_hour: Optional[int] = Field(default=None, ge=1, le=24)


class CustomerDirectoryOut(ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    company_name: Optional[str]
    phone: str
    email: str
    address: Optional[str]
    internal_notes: Optional[str]
    is_active: bool
    created_at: datetime


class CustomerNotesUpdate(BaseModel):
    internal_notes: Optional[str] = None
    company_name: Optional[str] = None
    address: Optional[str] = None
