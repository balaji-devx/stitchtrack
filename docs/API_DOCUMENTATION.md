# StitchTrack API Documentation (`/api/v1`)

Interactive OpenAPI documentation is available at `http://localhost:8000/docs` when the backend server is running.

## Health
- `GET /api/v1/health` — Database connectivity and UTC timestamp check.

## Authentication (`/api/v1/auth`)
- `POST /auth/customer/register` — Register a customer account and issue JWT.
- `POST /auth/customer/login` — Authenticate customer (`subject_type=customer`).
- `POST /auth/staff/login` — Authenticate manufacturer staff (`subject_type=staff`).
- `POST /auth/forgot-password` — Issue password reset token (rate-limited).
- `POST /auth/reset-password` — Consume reset token and update password.
- `POST /auth/change-password` — Change password for authenticated user.
- `POST /auth/logout` — Audit sign-out event.
- `GET /auth/me` — Return authenticated user summary and roles.

## Offerings (`/api/v1`)
- `GET /offerings` — Public list of active offerings with manufacturer contact info (no prices).
- `GET /offerings/{offering_id}` — Public offering detail with options and required fields.
- `GET /manufacturer/offerings` — Staff list of all offerings (`owner_admin`, `manager`).
- `POST /manufacturer/offerings` — Create offering (`owner_admin`, `manager`).
- `PATCH /manufacturer/offerings/{offering_id}` — Update or toggle active status (`owner_admin`, `manager`).

## Order Requests & Orders (`/api/v1`)
- `POST /customer/requests` — Submit order request (`customer` only).
- `POST /customer/requests/{request_id}/attachments` — Upload PNG/JPEG/WEBP reference image (`customer` owner only).
- `GET /customer/requests` & `GET /customer/requests/{request_id}` — Customer's own requests.
- `GET /customer/orders` & `GET /customer/orders/{order_id}/tracking` — Customer-safe order tracking (`CustomerOrderTrackingOut`).
- `GET /manufacturer/requests`, `GET /manufacturer/requests/{request_id}` — Staff request queue (`owner_admin`, `manager`).
- `POST /manufacturer/requests/{request_id}/review|confirm|decline` — Request review workflow (`owner_admin`, `manager`).
- `GET /manufacturer/orders`, `GET /manufacturer/orders/{order_id}`, `PATCH /manufacturer/orders/{order_id}/status` — Confirmed order management (`owner_admin`, `manager`, `supervisor`; workers blocked with 403).

## Production, Workers, Machines (`/api/v1`)
- `GET /production/workflows/default`, `PUT /production/workflows/{workflow_id}` — Workflow & phase configuration (`owner_admin`, `manager`, `supervisor` read; `owner_admin`, `manager` edit).
- `POST /production/orders/{order_id}/phase` — Validated, audited phase transition (triggers customer-visible notification outbox; workers restricted to assigned orders).
- `GET /production/orders/{order_id}/permitted-phases` — Permitted next transitions for a specific order (workers restricted to assigned orders).
- `GET /production/orders/{order_id}/phase-history` — Audited phase event history (workers restricted to assigned orders).
- `GET /production/tasks`, `GET /production/tasks/{task_id}`, `PATCH /production/tasks/{task_id}` — Task queue, detail, and progress updates (workers see and update only assigned tasks).
- `GET /workers`, `GET /workers/{worker_id}`, `PATCH /workers/{worker_id}`, `POST /workers/{worker_id}/availability`, `POST /workers/assignments` — Workforce management & conflict-checked assignment (`owner_admin`, `manager`, `supervisor`).
- `GET /workers/employees`, `POST /workers/employees`, `PATCH /workers/employees/{user_id}`, `POST /workers/employees/{user_id}/deactivate` — Employee account creation, profile/skill updates, and soft deactivation with task reassignment (`owner_admin`, `manager`; managers cannot modify or deactivate `owner_admin`).
- `GET /machines`, `POST /machines`, `GET /machines/{machine_id}`, `PATCH /machines/{machine_id}`, `POST /machines/{machine_id}/downtime`, `POST /machines/allocations` — Machine management & conflict-checked allocation (`owner_admin`, `supervisor`).

## Optimisation & ML (`/api/v1/optimisation`) — `owner_admin`, `supervisor`
- `POST /optimisation/recommendations` — Generate OR-Tools CP-SAT schedule recommendation.
- `GET /optimisation/recommendations`, `GET /optimisation/recommendations/{rec_id}` — Inspect recommendations.
- `POST /optimisation/recommendations/{rec_id}/approve` — Approve (optionally with manual edits) and apply to live assignments.
- `POST /optimisation/recommendations/{rec_id}/reject` — Reject without altering live assignments.
- `GET /optimisation/models`, `POST /optimisation/models/train` — View model evaluations and trigger training.

## Push Notifications & Dashboard (`/api/v1`)
- `GET /notifications/vapid-public-key` — Public VAPID key only.
- `POST /notifications/subscriptions`, `DELETE /notifications/subscriptions`, `GET /notifications/subscriptions`, `GET /notifications/history` — Customer push subscription & history.
- `POST /notifications/outbox/flush` — Staff trigger to process pending retry items.
- `GET /dashboard/overview` — Real-time database-backed operational metrics.
- `GET /admin/staff`, `POST /admin/staff`, `PATCH /admin/staff/{user_id}/roles`, `GET /admin/settings`, `PATCH /admin/settings`, `GET /admin/audit-events` — Administration & audit logs (`owner_admin` only).
