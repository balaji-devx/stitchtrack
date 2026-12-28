from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.auth import Customer
from app.notifications.vapid import get_vapid_keys
from app.schemas.common import MessageResponse
from app.schemas.notifications import (
    CustomerNotificationOut,
    PushSubscriptionCreateRequest,
    PushSubscriptionDeleteRequest,
    PushSubscriptionOut,
    VapidPublicKeyOut,
)
from app.security.dependencies import require_customer, require_roles
from app.services import notification_service
from app.workers.notification_worker import flush_pending_outbox

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/vapid-public-key", response_model=VapidPublicKeyOut)
def get_vapid_public_key() -> VapidPublicKeyOut:
    pub_key, _priv_key, configured = get_vapid_keys()
    return VapidPublicKeyOut(public_key=pub_key, configured=configured)


@router.post("/subscriptions", response_model=PushSubscriptionOut)
def register_subscription(
    payload: PushSubscriptionCreateRequest,
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> PushSubscriptionOut:
    return notification_service.register_push_subscription(db, customer, payload)


@router.delete("/subscriptions", response_model=MessageResponse)
def delete_subscription(
    payload: PushSubscriptionDeleteRequest,
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> MessageResponse:
    notification_service.deactivate_push_subscription(db, customer, payload.endpoint)
    return MessageResponse(message="Push subscription removed")


@router.get("/subscriptions", response_model=List[PushSubscriptionOut])
def list_subscriptions(
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> List[PushSubscriptionOut]:
    return notification_service.list_customer_subscriptions(db, customer)


@router.get("/history", response_model=List[CustomerNotificationOut])
def list_notification_history(
    customer: Customer = Depends(require_customer),
    db: Session = Depends(get_db),
) -> List[CustomerNotificationOut]:
    return notification_service.list_customer_notifications(db, customer)


@router.post(
    "/outbox/flush",
    dependencies=[Depends(require_roles("owner_admin", "manager"))],
)
def flush_outbox(db: Session = Depends(get_db)) -> dict:
    processed = flush_pending_outbox(db)
    return {"processed": processed}
