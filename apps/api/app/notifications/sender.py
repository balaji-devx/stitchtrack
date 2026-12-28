import json
from typing import Tuple

from pywebpush import WebPushException, webpush

from app.core.config import get_settings
from app.models.notifications import Notification, PushSubscription
from app.notifications.vapid import get_vapid_keys


def send_web_push(
    subscription: PushSubscription,
    notification: Notification,
) -> Tuple[str, int | None, str | None]:
    """Dispatch a single Web Push payload via pywebpush.

    Returns (status, http_status, error_message) where status is 'success', 'expired', or 'failed'.
    """
    pub_key, priv_key, configured = get_vapid_keys()
    if not configured or not pub_key or not priv_key:
        return "failed", None, "VAPID keys are not configured"

    settings = get_settings()
    payload = json.dumps(
        {
            "title": notification.title,
            "body": notification.body,
            "order_reference": notification.order_reference,
            "phase_name": notification.phase_name,
            "url": notification.target_url,
        }
    )

    try:
        resp = webpush(
            subscription_info={
                "endpoint": subscription.endpoint,
                "keys": {
                    "p256dh": subscription.p256dh_key,
                    "auth": subscription.auth_key,
                },
            },
            data=payload,
            vapid_private_key=priv_key,
            vapid_claims={"sub": settings.vapid_subject},
            timeout=10,
        )
        status_code = getattr(resp, "status_code", 201)
        return "success", status_code, None
    except WebPushException as exc:
        http_status = getattr(getattr(exc, "response", None), "status_code", None)
        if http_status in {404, 410}:
            return "expired", http_status, "Push subscription expired or unsubscribed"
        return "failed", http_status, str(exc)[:400]
    except Exception as exc:
        return "failed", None, str(exc)[:400]
