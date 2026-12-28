import uuid
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.ml.trainer import train_model_from_db
from app.models.auth import User
from app.schemas.optimisation import (
    MLModelVersionOut,
    ScheduleApproveWithEditsRequest,
    ScheduleDecisionRequest,
    ScheduleGenerateRequest,
    ScheduleRecommendationOut,
)
from app.security.dependencies import require_roles
from app.services import optimisation_service

router = APIRouter(prefix="/optimisation", tags=["Optimisation & ML"])


@router.post("/recommendations", response_model=ScheduleRecommendationOut)
def generate_recommendation(
    payload: ScheduleGenerateRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> ScheduleRecommendationOut:
    return optimisation_service.generate_schedule_recommendation(db, actor, payload)


@router.get(
    "/recommendations",
    response_model=List[ScheduleRecommendationOut],
    dependencies=[Depends(require_roles("owner_admin", "supervisor"))],
)
def list_recommendations(db: Session = Depends(get_db)) -> List[ScheduleRecommendationOut]:
    return optimisation_service.list_recommendations(db)


@router.get(
    "/recommendations/{rec_id}",
    response_model=ScheduleRecommendationOut,
    dependencies=[Depends(require_roles("owner_admin", "supervisor"))],
)
def get_recommendation(rec_id: uuid.UUID, db: Session = Depends(get_db)) -> ScheduleRecommendationOut:
    return optimisation_service.get_recommendation(db, rec_id)


@router.post("/recommendations/{rec_id}/approve", response_model=ScheduleRecommendationOut)
def approve_recommendation(
    rec_id: uuid.UUID,
    payload: ScheduleApproveWithEditsRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> ScheduleRecommendationOut:
    return optimisation_service.approve_recommendation(db, actor, rec_id, payload)


@router.post("/recommendations/{rec_id}/reject", response_model=ScheduleRecommendationOut)
def reject_recommendation(
    rec_id: uuid.UUID,
    payload: ScheduleDecisionRequest,
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> ScheduleRecommendationOut:
    return optimisation_service.reject_recommendation(db, actor, rec_id, payload.decision_reason)


@router.get(
    "/models",
    response_model=List[MLModelVersionOut],
    dependencies=[Depends(require_roles("owner_admin", "supervisor"))],
)
def list_models(db: Session = Depends(get_db)) -> List[MLModelVersionOut]:
    return optimisation_service.list_ml_models(db)


@router.post("/models/train", response_model=MLModelVersionOut)
def train_model(
    include_synthetic_demo: bool = Query(default=False),
    actor: User = Depends(require_roles("owner_admin", "supervisor")),
    db: Session = Depends(get_db),
) -> MLModelVersionOut:
    model_rec = train_model_from_db(db, include_synthetic_demo=include_synthetic_demo)
    models = optimisation_service.list_ml_models(db)
    for m in models:
        if m.id == model_rec.id:
            return m
    raise RuntimeError("Trained model missing after commit")
