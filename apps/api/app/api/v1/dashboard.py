from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import User
from app.schemas.dashboard import DashboardOverviewOut
from app.security.dependencies import require_staff
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewOut)
def get_dashboard_overview(
    actor: User = Depends(require_staff),
    db: Session = Depends(get_db),
) -> DashboardOverviewOut:
    return dashboard_service.get_dashboard_overview(db, actor)
