# StitchTrack Architecture

## 1. High-Level Overview

StitchTrack is structured as a modular monorepo separating the React/TypeScript frontend (`apps/web`), the FastAPI backend (`apps/api`), standalone ML training utilities (`ml/`), and PostgreSQL operational storage.

```text
Customer Browser / PWA ──┐
                         ├── HTTPS/JSON (/api/v1) ──▶ FastAPI API Routers
Staff Browser ───────────┘                              ├── Security & RBAC Middleware
                                                        ├── Service Layer (Transactional)
                                                        ├── ML Estimator & Trainer
                                                        ├── OR-Tools CP-SAT Optimiser
                                                        ├── Notification Outbox & Web Push
                                                        └── SQLAlchemy 2 ORM ──▶ PostgreSQL 16
```

## 2. Frontend / Backend Communication

- All API communication is centralized in `apps/web/src/services/` (`apiClient.ts`, `authService.ts`, `customerService.ts`, `manufacturerService.ts`, `pushService.ts`).
- State synchronization uses TanStack Query (`@tanstack/react-query`) with invalidation upon mutations.
- All timestamps are persisted in UTC in PostgreSQL and formatted into the configured business timezone (`Asia/Kolkata` by default) in `apps/web/src/utils/date.ts`.

## 3. Authentication & Authorisation Flow

- Passwords are hashed using Argon2id (`apps/api/app/security/password.py`).
- Separate login endpoints (`/api/v1/auth/customer/login` and `/api/v1/auth/staff/login`) enforce `subject_type` isolation.
- JWT access tokens encode `sub`, `roles`, and `subject_type`.
- Backend dependencies (`require_roles`, `require_staff`, `require_customer`) enforce RBAC and customer-to-order ownership on every protected endpoint.
- Sensitive auth endpoints are protected by sliding-window rate limiting (`apps/api/app/core/rate_limit.py`).

### Staff Role Permission Matrix

| Functionality | Owner / Admin | Manager | Supervisor | Worker |
|---|---|---|---|---|
| Operations dashboard | Yes | Yes | Yes | Limited (assigned scope) |
| Company offerings | Yes | Yes | No | No |
| Customer management | Yes | Yes | No | No |
| Incoming requests & confirm | Yes | Yes | No | No |
| Order management | Yes | Yes | Operational scope | No (task context only) |
| Production board | Yes | Yes | Yes | No |
| Production phase updates | Yes | Yes | Yes | Assigned work only |
| Worker management | Yes | Yes | Operational scope | No |
| Add / deactivate employees | Yes | Yes (non-admin only) | No | No |
| Machine management | Yes | No | Yes | No |
| Production optimisation | Yes | No | Yes | No |
| System administration | Yes | No | No | No |

## 4. Strict Application Boundaries

- **Customer Isolation:** Customer endpoints return `CustomerOrderTrackingOut`, which projects only order reference, offering name, quantity, current phase label, customer-visible phase timeline, machines allocated to that specific order, estimated completion date, and last-updated timestamp.
- **Zero Pricing Boundary:** No pricing, quotation, invoice, payment, refund, or checkout entities or UI controls exist anywhere in the system.
- **Human-in-the-Loop Scheduling:** Schedule recommendations never modify live `WorkerAssignment` or `MachineAllocation` records until an authorised staff member explicitly approves them.
