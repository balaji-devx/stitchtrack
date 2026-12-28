# StitchTrack Database Schema

All tables use UUID primary keys and UTC `created_at` / `updated_at` timestamps (`TimestampUUIDMixin` in `apps/api/app/db/base.py`). Migrations are managed via Alembic (`apps/api/migrations/`).

## Core Entity Groups

### Identity & Access (`app/models/auth.py`)
- `manufacturers`: Business contact details, `timezone` (`Asia/Kolkata`), `working_days_json`, `work_start_hour`, `work_end_hour`.
- `roles` & `user_roles`: Role definitions (`owner_admin`, `manager`, `supervisor`, `worker`, `customer`).
- `users`: Email (unique, indexed), Argon2 password hash, `subject_type` (`staff` | `customer`), `is_active`.
- `customers`: Customer profile linked 1-to-1 with `users`, plus manufacturer-only `internal_notes`.
- `password_reset_tokens`: Hashed single-use reset tokens with expiry.

### Offerings (`app/models/offerings.py`)
- `company_offerings`: Name, category, description, `complexity_tier`, instructions, `is_active`, `default_workflow_id`. Zero pricing columns.
- `offering_options`: Configurable option groups (e.g., collar, fit).
- `required_order_fields`: Dynamic customer specification fields (`text`, `number`, `select`, `date`, `boolean`).

### Order Intake & Orders (`app/models/orders.py`)
- `order_requests`: Unique `request_reference`, customer/offering links, quantity, `requested_completion_date`, status (`submitted` | `under_review` | `confirmed` | `declined`), internal review notes.
- `order_specifications`: Key/label/value specification records linked to `order_request` and (after confirmation) `order`.
- `attachments`: Metadata for optional reference images uploaded by customers.
- `orders`: Unique `order_reference` (`ST-...`), `workflow_id`, `current_phase_id`, `status` (`active` | `on_hold` | `completed` | `cancelled`), `requested_completion_date`, `estimated_completion_at`, `estimate_source`, `approved_schedule_plan_id`.

### Production Workflow & History (`app/models/production.py`)
- `production_workflows`, `workflow_phases`, `allowed_phase_transitions`: Configurable phase sequence, customer-visible flags/labels, repeatability (rework), baseline hours, required machine/skill types, and permitted transitions.
- `production_tasks`: Per-order phase tasks with planned/actual start/end, `planned_duration_minutes`, `duration_source`, `blocker_reason`, and `rework_iteration`.
- `phase_events`: Immutable log of every phase transition (`from_phase_id`, `to_phase_id`, `changed_by_user_id`, `reason`, `is_rework`, `occurred_at`).
- `task_events`: Audit trail of task status updates and blockers.
- `production_time_records`: Historical duration records explicitly tagged `data_source` (`production` vs `synthetic_demo`).

### Workforce & Machines (`app/models/resources.py`)
- `workers`, `worker_skills`, `worker_availability`, `worker_assignments`: Operational staffing, shift hours, `max_concurrent_tasks`, skills/skill bands, unavailability windows, and task assignments.
- `machines`, `machine_capabilities`, `machine_availability`, `machine_downtime`, `machine_allocations`: Machine register, capabilities, availability status (`available` | `in_use` | `unavailable` | `maintenance`), planned downtime intervals, and non-overlapping task allocations.

### ML, Scheduling & Notifications (`app/models/optimisation.py`, `notifications.py`, `audit.py`)
- `ml_model_versions` & `model_evaluations`: Model registry, dataset source, sample counts, limitations, and chronological MAE/RMSE/R2 evaluation metrics.
- `schedule_plans`, `schedule_recommendations`, `schedule_assignments`: OR-Tools CP-SAT recommendations, feasibility diagnostics, alternative schedules, and approved production plans.
- `push_subscriptions`, `notifications`, `notification_outbox`, `notification_delivery_attempts`: Durable idempotent Web Push outbox and delivery attempt history.
- `audit_events`: System-wide audit trail for confirmations, phase changes, assignments, schedule approvals/rejections, and role updates.
