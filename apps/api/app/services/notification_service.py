from typing import List
import uuid

from sqlalchemy.orm import Session

from app.core.timezone import utc_now
from app.models.auth import Customer
from app.models.notifications import Notification, NotificationOutbox, PushSubscription
from app.models.orders import Order
from app.models.production import PhaseEvent, WorkflowPhase
from app.schemas.notifications import (
    CustomerNotificationOut,
    PushSubscriptionCreateRequest,
    PushSubscriptionOut,
)


def register_push_subscription(
    db: Session, customer: Customer, payload: PushSubscriptionCreateRequest
) -> PushSubscriptionOut:
    existing = db.query(PushSubscription).filter(PushSubscription.endpoint == payload.endpoint).first()
    if existing:
        existing.user_id = customer.user_id
        existing.customer_id = customer.id
        existing.p256dh_key = payload.keys.p256dh
        existing.auth_key = payload.keys.auth
        existing.user_agent = payload.user_agent
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return PushSubscriptionOut.model_validate(existing)

    sub = PushSubscription(
        user_id=customer.user_id,
        customer_id=customer.id,
        endpoint=payload.endpoint,
        p256dh_key=payload.keys.p256dh,
        auth_key=payload.keys.auth,
        user_agent=payload.user_agent,
        is_active=True,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return PushSubscriptionOut.model_validate(sub)


def deactivate_push_subscription(db: Session, customer: Customer, endpoint: str) -> None:
    sub = (
        db.query(PushSubscription)
        .filter(PushSubscription.customer_id == customer.id, PushSubscription.endpoint == endpoint)
        .first()
    )
    if sub:
        sub.is_active = False
        db.commit()


def list_customer_subscriptions(db: Session, customer: Customer) -> List[PushSubscriptionOut]:
    subs = (
        db.query(PushSubscription)
        .filter(PushSubscription.customer_id == customer.id, PushSubscription.is_active.is_(True))
        .all()
    )
    return [PushSubscriptionOut.model_validate(s) for s in subs]


def list_customer_notifications(db: Session, customer: Customer) -> List[CustomerNotificationOut]:
    rows = (
        db.query(Notification)
        .filter(Notification.customer_id == customer.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [CustomerNotificationOut.model_validate(n) for n in rows]


def enqueue_phase_transition_notification(
    db: Session,
    *,
    order: Order,
    phase: WorkflowPhase,
    phase_event: PhaseEvent,
) -> uuid.UUID:
    """Create a durable customer-safe notification and outbox record inside the phase transaction."""
    idempotency_key = f"phase_event:{phase_event.id}"
    existing = db.query(NotificationOutbox).filter(NotificationOutbox.idempotency_key == idempotency_key).first()
    if existing:
        return existing.id

    phase_label = phase.customer_label or phase.name
    notification = Notification(
        customer_id=order.customer_id,
        order_id=order.id,
        phase_event_id=phase_event.id,
        order_reference=order.order_reference,
        phase_name=phase_label,
        title=f"Order {order.order_reference} update",
        body=f"Your StitchTrack order {order.order_reference} has moved to the {phase_label} phase.",
        target_url=f"/customer/orders/{order.id}",
    )
    db.add(notification)
    db.flush()

    outbox = NotificationOutbox(
        notification_id=notification.id,
        idempotency_key=idempotency_key,
        status="pending",
        attempts=0,
        next_retry_at=utc_now(),
    )
    db.add(outbox)
    db.flush()
    return outbox.id
