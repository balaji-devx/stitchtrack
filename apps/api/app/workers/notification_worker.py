import logging
import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.timezone import utc_now
from app.db.session import SessionLocal
from app.models.notifications import (
    Notification,
    NotificationDeliveryAttempt,
    NotificationOutbox,
    PushSubscription,
)
from app.notifications.sender import send_web_push

logger = logging.getLogger(__name__)
MAX_RETRY_ATTEMPTS = 5


def process_outbox_item(db: Session, outbox_id: uuid.UUID) -> str:
    """Process one NotificationOutbox entry. Never raises to caller."""
    outbox = db.get(NotificationOutbox, outbox_id)
    if not outbox or outbox.status == "sent":
        return "skipped"

    notification = db.get(Notification, outbox.notification_id)
    if not notification:
        outbox.status = "failed"
        outbox.last_error = "Notification record missing"
        db.commit()
        return "failed"

    subscriptions = (
        db.query(PushSubscription)
        .filter(
            PushSubscription.customer_id == notification.customer_id,
            PushSubscription.is_active.is_(True),
        )
        .all()
    )
    now = utc_now()
    if not subscriptions:
        # Customer may not have granted push permission; tracking page remains authoritative
        outbox.status = "sent"
        outbox.sent_at = now
        outbox.last_error = "No active push subscriptions for customer"
        db.commit()
        return "no_subscriptions"

    outbox.attempts += 1
    any_success = False
    last_err = None

    for sub in subscriptions:
        status, http_status, err_msg = send_web_push(sub, notification)
        db.add(
            NotificationDeliveryAttempt(
                outbox_id=outbox.id,
                subscription_id=sub.id,
                attempt_number=outbox.attempts,
                status=status,
                http_status=http_status,
                error_message=err_msg,
                attempted_at=now,
            )
        )
        if status == "success":
            any_success = True
        elif status == "expired":
            sub.is_active = False
            last_err = err_msg
        else:
            last_err = err_msg

    if any_success:
        outbox.status = "sent"
        outbox.sent_at = now
        outbox.last_error = None
    elif outbox.attempts >= MAX_RETRY_ATTEMPTS:
        outbox.status = "failed"
        outbox.last_error = last_err or "Maximum retry attempts reached"
    else:
        backoff_minutes = 2 ** min(outbox.attempts, 5)
        outbox.status = "pending"
        outbox.next_retry_at = now + timedelta(minutes=backoff_minutes)
        outbox.last_error = last_err

    db.commit()
    return outbox.status


def process_outbox_item_safe(outbox_id: uuid.UUID) -> None:
    """Safely open a fresh DB session to dispatch a notification outbox item without affecting caller commits."""
    db = SessionLocal()
    try:
        process_outbox_item(db, outbox_id)
    except Exception as exc:
        logger.warning("Push notification dispatch error for outbox %s: %s", outbox_id, exc)
        db.rollback()
    finally:
        db.close()


def flush_pending_outbox(db: Session, limit: int = 50) -> int:
    """Process due pending notification outbox items."""
    now = utc_now()
    pending = (
        db.query(NotificationOutbox)
        .filter(NotificationOutbox.status == "pending", NotificationOutbox.next_retry_at <= now)
        .order_by(NotificationOutbox.next_retry_at.asc())
        .limit(limit)
        .all()
    )
    processed = 0
    for item in pending:
        process_outbox_item(db, item.id)
        processed += 1
    return processed
