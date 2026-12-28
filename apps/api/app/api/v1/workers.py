import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import User
from app.schemas.resources import (
    EmployeeCreateRequest,
    EmployeeDeactivateRequest,
    EmployeeOut,
    EmployeeUpdateRequest,
    WorkerAssignTaskRequest,
    WorkerAssignmentOut,
    WorkerAvailabilityIn,
    WorkerAvailabilityOut,
    WorkerOut,
    WorkerUpdateRequest,
)
from app.security.dependencies import require_roles
from app.services import worker_service

router = APIRouter(prefix="/workers", tags=["Workers"])


@router.get(
    "/employees",
    response_model=List[EmployeeOut],
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def list_employees(db: Session = Depends(get_db)) -> List[EmployeeOut]:
    return worker_service.list_employees(db)


@router.post("/employees", response_model=EmployeeOut)
def create_employee(
    payload: EmployeeCreateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> EmployeeOut:
    return worker_service.create_employee(db, actor, payload)


@router.patch("/employees/{user_id}", response_model=EmployeeOut)
def update_employee(
    user_id: uuid.UUID,
    payload: EmployeeUpdateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> EmployeeOut:
    return worker_service.update_employee(db, actor, user_id, payload)


@router.post("/employees/{user_id}/deactivate", response_model=EmployeeOut)
def deactivate_employee(
    user_id: uuid.UUID,
    payload: EmployeeDeactivateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> EmployeeOut:
    return worker_service.deactivate_employee(db, actor, user_id, payload)


@router.get("", response_model=List[WorkerOut], dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))])
def list_workers(active_only: bool = False, db: Session = Depends(get_db)) -> List[WorkerOut]:
    return worker_service.list_workers(db, active_only=active_only)


@router.get(
    "/assignments/list",
    response_model=List[WorkerAssignmentOut],
    dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))],
)
def list_assignments(worker_id: Optional[uuid.UUID] = None, db: Session = Depends(get_db)) -> List[WorkerAssignmentOut]:
    return worker_service.list_worker_assignments(db, worker_id=worker_id)


@router.post("/assignments", response_model=WorkerAssignmentOut)
def assign_worker(
    payload: WorkerAssignTaskRequest,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> WorkerAssignmentOut:
    return worker_service.assign_worker_to_task(db, actor, payload)


@router.get("/{worker_id}", response_model=WorkerOut, dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))])
def get_worker(worker_id: uuid.UUID, db: Session = Depends(get_db)) -> WorkerOut:
    return worker_service.get_worker(db, worker_id)


@router.patch("/{worker_id}", response_model=WorkerOut)
def update_worker(
    worker_id: uuid.UUID,
    payload: WorkerUpdateRequest,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> WorkerOut:
    return worker_service.update_worker(db, actor, worker_id, payload)


@router.post("/{worker_id}/availability", response_model=WorkerAvailabilityOut)
def add_worker_availability(
    worker_id: uuid.UUID,
    payload: WorkerAvailabilityIn,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> WorkerAvailabilityOut:
    return worker_service.add_worker_availability(db, actor, worker_id, payload)
