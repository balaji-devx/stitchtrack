import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import User
from app.schemas.resources import (
    MachineAllocateTaskRequest,
    MachineAllocationOut,
    MachineCreateRequest,
    MachineDowntimeIn,
    MachineDowntimeOut,
    MachineOut,
    MachineUpdateRequest,
)
from app.security.dependencies import require_roles
from app.services import machine_service

router = APIRouter(prefix="/machines", tags=["Machines"])


@router.get("", response_model=List[MachineOut], dependencies=[Depends(require_roles("owner_admin", "supervisor"))])
def list_machines(active_only: bool = False, db: Session = Depends(get_db)) -> List[MachineOut]:
    return machine_service.list_machines(db, active_only=active_only)


@router.post("", response_model=MachineOut)
def create_machine(
    payload: MachineCreateRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> MachineOut:
    return machine_service.create_machine(db, actor, payload)


@router.get(
    "/allocations/list",
    response_model=List[MachineAllocationOut],
    dependencies=[Depends(require_roles("owner_admin", "supervisor"))],
)
def list_allocations(machine_id: Optional[uuid.UUID] = None, db: Session = Depends(get_db)) -> List[MachineAllocationOut]:
    return machine_service.list_machine_allocations(db, machine_id=machine_id)


@router.post("/allocations", response_model=MachineAllocationOut)
def allocate_machine(
    payload: MachineAllocateTaskRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> MachineAllocationOut:
    return machine_service.allocate_machine_to_task(db, actor, payload)


@router.get("/{machine_id}", response_model=MachineOut, dependencies=[Depends(require_roles("owner_admin", "supervisor"))])
def get_machine(machine_id: uuid.UUID, db: Session = Depends(get_db)) -> MachineOut:
    return machine_service.get_machine(db, machine_id)


@router.patch("/{machine_id}", response_model=MachineOut)
def update_machine(
    machine_id: uuid.UUID,
    payload: MachineUpdateRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> MachineOut:
    return machine_service.update_machine(db, actor, machine_id, payload)


@router.post("/{machine_id}/downtime", response_model=MachineDowntimeOut)
def record_downtime(
    machine_id: uuid.UUID,
    payload: MachineDowntimeIn,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> MachineDowntimeOut:
    return machine_service.record_machine_downtime(db, actor, machine_id, payload)
