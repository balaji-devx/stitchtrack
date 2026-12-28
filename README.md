# StitchTrack
## Intelligent Garment Production & Resource Optimisation

StitchTrack is a modular garment-production management and scheduling optimisation platform with two separate responsive web interfaces:

1. **Manufacturer Operations Application** — manages company offerings, incoming order requests, customer directory, confirmed orders, configurable production phases, production board, worker skills/availability, machine capabilities/downtime, ML task-duration estimation, and OR-Tools CP-SAT schedule optimisation with human approval.
2. **Customer Mobile Web Application** — allows customers to browse active garment offerings, submit order requests, track confirmed orders (current phase, timeline, allocated machines for their own order, and estimated completion date), and receive Web Push notifications on customer-visible phase transitions.

**Scope Boundary:** StitchTrack does not calculate, store, or process pricing, quotations, invoices, payments, inventory, payroll, CCTV, or IoT telemetry. Customers and manufacturers discuss pricing directly outside the application.

## Technology Stack

- **Frontend:** React 18, TypeScript (strict), Vite, React Router, TanStack Query, React Hook Form, Zod, Web Push API + Service Worker.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, Argon2 (`argon2-cffi`), JWT (`pyjwt`), Scikit-learn, Google OR-Tools CP-SAT, PyWebPush.
- **Database:** PostgreSQL 16 (UTC storage, `Asia/Kolkata` display timezone by default).

## Project Structure

```text
STITCHTRACK/
├── apps/
│   ├── api/          # FastAPI backend, SQLAlchemy models, Alembic migrations, ML, OR-Tools, tests
│   └── web/          # React + TypeScript PWA frontend
├── ml/               # Standalone ML dataset schemas, training, evaluation, and artifacts
├── scripts/          # PowerShell setup, dev startup, database, and test scripts
├── infra/            # Dockerfiles and Nginx configuration
└── docs/             # Architecture, schema, API, ML, optimisation, notification, setup & test docs
```

## Quick Start (Windows PowerShell)

1. Run one-time setup (creates `.env`, Python 3.12 `.venv`, installs frontend deps, starts PostgreSQL, migrates, and seeds dev data):
   ```powershell
   .\scripts\setup.ps1
   ```
2. Start PostgreSQL, FastAPI (`http://localhost:8000`), and Vite (`http://localhost:5173`):
   ```powershell
   .\scripts\dev.ps1
   ```
3. Run all backend and frontend automated tests plus production build:
   ```powershell
   .\scripts\test.ps1
   ```

## Documentation

- [Functional Scope & Page Map](docs/FUNCTIONAL_SCOPE.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [ML Duration Estimation](docs/ML_DOCUMENTATION.md)
- [Scheduling Optimisation](docs/OPTIMISATION_DOCUMENTATION.md)
- [Push Notifications](docs/NOTIFICATION_DOCUMENTATION.md)
- [Development Setup](docs/DEVELOPMENT_SETUP.md)
- [Testing Guide](docs/TESTING.md)
