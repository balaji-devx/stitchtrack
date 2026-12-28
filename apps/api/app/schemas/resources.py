import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class WorkerSkillIn(BaseModel):
    skill_code: str = Field(min_length=1, max_length=100)
    skill_name: str = Field(min_length=1, max_length=150)
    skill_level: str = Field(default="intermediate", pattern="^(junior|intermediate|senior|master)$")


class WorkerSkillOut(ORMBase):
    id: uuid.UUID
    skill_code: str
    skill_name: str
    skill_level: str


class WorkerAvailabilityIn(BaseModel):
    start_at: datetime
    end_at: datetime
    is_available: bool = True
    reason: Optional[str] = Field(default=None, max_length=255)


class WorkerAvailabilityOut(ORMBase):
    id: uuid.UUID
    start_at: datetime
    end_at: datetime
    is_available: bool
    reason: Optional[str]


class WorkerAssignmentOut(ORMBase):
    id: uuid.UUID
    task_id: uuid.UUID
    worker_id: uuid.UUID
    planned_start_at: Optional[datetime]
    planned_end_at: Optional[datetime]
    status: str
    notes: Optional[str]


class WorkerOut(ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    staff_code: str
    full_name: str
    role_title: str
    working_hours_per_day: float
    shift_start: str
    shift_end: str
    max_concurrent_tasks: int
    availability_status: str
    is_active: bool
    skills: List[WorkerSkillOut]
    availability_windows: List[WorkerAvailabilityOut] = Field(default_factory=list)
    active_assignment_count: int = 0


class WorkerUpdateRequest(BaseModel):
    role_title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    working_hours_per_day: Optional[float] = Field(default=None, gt=0, le=24)
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    max_concurrent_tasks: Optional[int] = Field(default=None, ge=1, le=10)
    availability_status: Optional[str] = Field(default=None, pattern="^(available|busy|unavailable)$")
    is_active: Optional[bool] = None
    skills: Optional[List[WorkerSkillIn]] = None


class WorkerAssignTaskRequest(BaseModel):
    task_id: uuid.UUID
    worker_id: uuid.UUID
    planned_start_at: Optional[datetime] = None
    planned_end_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class MachineCapabilityIn(BaseModel):
    capability_code: str = Field(min_length=1, max_length=100)
    capability_name: str = Field(min_length=1, max_length=150)


class MachineCapabilityOut(ORMBase):
    id: uuid.UUID
    capability_code: str
    capability_name: str


class MachineDowntimeIn(BaseModel):
    start_at: datetime
    end_at: datetime
    reason: str = Field(min_length=2, max_length=255)


class MachineDowntimeOut(ORMBase):
    id: uuid.UUID
    start_at: datetime
    end_at: datetime
    reason: str


class MachineAllocationOut(ORMBase):
    id: uuid.UUID
    task_id: uuid.UUID
    machine_id: uuid.UUID
    planned_start_at: Optional[datetime]
    planned_end_at: Optional[datetime]
    status: str
    notes: Optional[str]


class MachineCreateRequest(BaseModel):
    machine_code: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=200)
    machine_type: str = Field(min_length=2, max_length=100)
    location: Optional[str] = Field(default=None, max_length=150)
    availability_status: str = Field(default="available", pattern="^(available|in_use|unavailable|maintenance)$")
    is_active: bool = True
    notes: Optional[str] = None
    capabilities: List[MachineCapabilityIn] = Field(default_factory=list)


class MachineUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    machine_type: Optional[str] = Field(default=None, min_length=2, max_length=100)
    location: Optional[str] = None
    availability_status: Optional[str] = Field(default=None, pattern="^(available|in_use|unavailable|maintenance)$")
    is_active: Optional[bool] = None
    notes: Optional[str] = None
    capabilities: Optional[List[MachineCapabilityIn]] = None


class MachineOut(ORMBase):
    id: uuid.UUID
    machine_code: str
    name: str
    machine_type: str
    location: Optional[str]
    availability_status: str
    is_active: bool
    notes: Optional[str]
    capabilities: List[MachineCapabilityOut]
    downtimes: List[MachineDowntimeOut] = Field(default_factory=list)
    active_allocation_count: int = 0


class MachineAllocateTaskRequest(BaseModel):
    task_id: uuid.UUID
    machine_id: uuid.UUID
    planned_start_at: Optional[datetime] = None
    planned_end_at: Optional[datetime] = None
    notes: Optional[str] = Field(default=None, max_length=500)


class EmployeeCreateRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=50)
    staff_code: str = Field(min_length=2, max_length=50)
    role_code: str = Field(pattern="^(owner_admin|manager|supervisor|worker)$")
    role_title: str = Field(min_length=2, max_length=100)
    working_hours_per_day: float = Field(default=8.0, gt=0, le=24)
    shift_start: str = Field(default="09:00", max_length=10)
    shift_end: str = Field(default="18:00", max_length=10)
    max_concurrent_tasks: int = Field(default=1, ge=1, le=10)
    availability_status: str = Field(default="available", pattern="^(available|busy|unavailable)$")
    is_active: bool = True
    skills: List[WorkerSkillIn] = Field(default_factory=list)


class EmployeeUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    phone: Optional[str] = Field(default=None, max_length=50)
    role_code: Optional[str] = Field(default=None, pattern="^(owner_admin|manager|supervisor|worker)$")
    role_title: Optional[str] = Field(default=None, min_length=2, max_length=100)
    working_hours_per_day: Optional[float] = Field(default=None, gt=0, le=24)
    shift_start: Optional[str] = Field(default=None, max_length=10)
    shift_end: Optional[str] = Field(default=None, max_length=10)
    max_concurrent_tasks: Optional[int] = Field(default=None, ge=1, le=10)
    availability_status: Optional[str] = Field(default=None, pattern="^(available|busy|unavailable)$")
    is_active: Optional[bool] = None
    skills: Optional[List[WorkerSkillIn]] = None


class EmployeeDeactivateRequest(BaseModel):
    reassign_to_worker_id: Optional[uuid.UUID] = None
    reason: Optional[str] = Field(default=None, max_length=500)


class EmployeeOut(BaseModel):
    user_id: uuid.UUID
    worker_id: Optional[uuid.UUID] = None
    email: str
    full_name: str
    phone: Optional[str] = None
    staff_code: Optional[str] = None
    roles: List[str]
    role_title: Optional[str] = None
    working_hours_per_day: Optional[float] = None
    shift_start: Optional[str] = None
    shift_end: Optional[str] = None
    max_concurrent_tasks: Optional[int] = None
    availability_status: Optional[str] = None
    is_active: bool
    skills: List[WorkerSkillOut] = Field(default_factory=list)
    active_assignment_count: int = 0
