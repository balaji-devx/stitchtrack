# StitchTrack Customer Push Notification Documentation

## 1. Architecture & Components
- **Service Worker:** `apps/web/public/sw.js` handles `push` and `notificationclick` events, opening the exact `/customer/orders/:orderId` tracking route.
- **Frontend Subscription Flow:** `apps/web/src/services/pushService.ts` checks runtime browser support (`Notification`, `serviceWorker`, `PushManager`) and requests permission contextually from the order tracking or notifications page.
- **VAPID Keys:** Managed in `apps/api/app/notifications/vapid.py`. Public key is served via `GET /api/v1/notifications/vapid-public-key`; private key never leaves the backend.
- **Durable Outbox:** When a manufacturer transitions an order into a `customer_visible` phase (`app/services/production_service.py`), a `Notification` and `NotificationOutbox` row (keyed by `idempotency_key = "phase_event:<id>"`) are committed in the same database transaction as the `PhaseEvent`.
- **Delivery & Retries:** `app/workers/notification_worker.py` dispatches payloads via `pywebpush`, logs each attempt in `notification_delivery_attempts`, marks HTTP 404/410 subscriptions inactive, and schedules exponential-backoff retries up to 5 attempts.

## 2. Failure & Privacy Guarantees
- Push delivery failures never roll back a production phase transition.
- Customers who deny permission or use unsupported browsers continue to see live phase updates on the tracking page.
- Notification payloads contain only order reference, new customer-visible phase name, a short status update, and tracking link — never worker identities, internal notes, or pricing.
