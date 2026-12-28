import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import User
from app.schemas.production import (
    PhaseEventOut,
    PhaseTransitionRequest,
    ProductionTaskOut,
    ProductionWorkflowOut,
    TaskProgressUpdateRequest,
    WorkflowConfigUpdate,
    WorkflowPhaseOut,
)
from app.security.dependencies import require_roles, require_staff
from app.services import production_service

router = APIRouter(prefix="/production", tags=["Production"])


@router.get(
    "/workflows/default",
    response_model=ProductionWorkflowOut,
    dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))],
)
def get_default_workflow(db: Session = Depends(get_db)) -> ProductionWorkflowOut:
    return production_service.get_default_workflow(db)


@router.put("/workflows/{workflow_id}", response_model=ProductionWorkflowOut)
def update_workflow(
    workflow_id: uuid.UUID,
    payload: WorkflowConfigUpdate,
    actor: User = Depends(require_roles("owner_admin", "manager")),
    db: Session = Depends(get_db),
) -> ProductionWorkflowOut:
    return production_service.update_workflow_config(db, actor, workflow_id, payload)


@router.post("/orders/{order_id}/phase", response_model=PhaseEventOut)
def transition_order_phase(
    order_id: uuid.UUID,
    payload: PhaseTransitionRequest,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor", "worker")),
    db: Session = Depends(get_db),
) -> PhaseEventOut:
    return production_service.transition_order_phase(db, actor, order_id, payload)


@router.get("/orders/{order_id}/permitted-phases", response_model=List[WorkflowPhaseOut])
def get_permitted_phases(
    order_id: uuid.UUID,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> List[WorkflowPhaseOut]:
    return production_service.get_permitted_order_phases(db, order_id, actor)


@router.get(
    "/orders/{order_id}/phase-history",
    response_model=List[PhaseEventOut],
    dependencies=[Depends(require_roles("owner_admin", "manager", "supervisor"))],
)
def get_phase_history(
    order_id: uuid.UUID,
    actor: User = Depends(require_roles("owner_admin", "manager", "supervisor")),
    db: Session = Depends(get_db),
) -> List[PhaseEventOut]:
    return production_service.list_order_phase_history(db, order_id, actor=actor)


@router.get("/tasks", response_model=List[ProductionTaskOut])
def list_tasks(
    order_id: Optional[uuid.UUID] = None,
    assigned_to_me: bool = False,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> List[ProductionTaskOut]:
    return production_service.list_production_tasks(db, actor, order_id=order_id, assigned_to_me=assigned_to_me)


@router.get("/tasks/{task_id}", response_model=ProductionTaskOut)
def get_task_detail(
    task_id: uuid.UUID,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ProductionTaskOut:
    return production_service.get_production_task_detail(db, actor, task_id)


@router.patch("/tasks/{task_id}", response_model=ProductionTaskOut)
def update_task_progress(
    task_id: uuid.UUID,
    payload: TaskProgressUpdateRequest,
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> ProductionTaskOut:
    return production_service.update_task_progress(db, actor, task_id, payload)
