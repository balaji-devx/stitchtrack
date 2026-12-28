# AGENTS.md — StitchTrack Development Guidelines

## Project Identity
StitchTrack is an Intelligent Garment Production & Resource Optimisation platform with two separate responsive web interfaces:
1. **Manufacturer Operations Application** — offerings, customer directory, order requests, confirmed orders, configurable production phases, production board, worker/machine management, ML duration estimation, and OR-Tools CP-SAT schedule optimisation with human approval.
2. **Customer Mobile Web Application** — browse active offerings, submit order requests, track confirmed orders (current phase, phase timeline, allocated machines for that order, estimated completion date), and receive Web Push notifications on customer-visible phase transitions.

## Frozen Functional Boundaries (Strictly Enforced)
- **NO pricing, quotations, invoices, payments, refunds, or checkout** anywhere in database schemas, API payloads, or UI.
- **NO customer chat/messaging, inventory/fabric stock, supplier management, payroll, HR, CCTV, computer vision, or IoT telemetry**.
- **Customer isolation**: customers may only view active offerings, their own requests/orders, customer-visible phases, machines allocated to their own order, and one estimated completion date. Never expose worker identities, internal notes, ML diagnostics, confidence scores, or factory-wide machine lists to customers.
- **Human-in-the-loop scheduling**: ML estimates durations (with transparent baseline fallback when real historical data is insufficient); OR-Tools CP-SAT recommends schedules; authorised manufacturer staff must explicitly accept, edit, or reject before live assignments change.

## Architecture Conventions
- `apps/api`: FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL + Pydantic v2 + Argon2 + JWT + Scikit-learn + OR-Tools + PyWebPush.
- `apps/web`: React + TypeScript (strict) + Vite + React Router + TanStack Query + React Hook Form + Zod + PWA Service Worker.
- `ml/`: Standalone training, evaluation, validation, and schema utilities; models saved in `ml/artifacts/` with metadata and evaluation metrics.
- All timestamps stored in UTC in PostgreSQL and formatted for `APP_TIMEZONE` (`Asia/Kolkata` by default) in UI/display contexts.
