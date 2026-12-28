# StitchTrack Testing Guide

## Running All Tests
From the repository root in PowerShell:
```powershell
.\scripts\test.ps1
```

## Individual Test Suites

### Backend (`apps/api/tests/`)
```powershell
cd apps\api
.\.venv\Scripts\pytest.exe -v
```
Covers:
- **Unit tests (`tests/unit/`):**
  - `test_ml.py`: Feature extraction (no leakage), baseline fallback when untrained or artifact missing, dataset validation, chronological training & evaluation metrics.
  - `test_optimisation.py`: OR-Tools CP-SAT skill/capability matching, task precedence, no-overlap constraints, deadline infeasibility reporting, missing resource diagnostics.
  - `test_domain_rules.py`: Disallowed phase transitions, repeatable rework history preservation, notification outbox idempotency, downtime validation.
- **Integration tests (`tests/integration/test_workflows.py`):**
  - Full customer request submission -> review -> confirmation -> phase progression -> customer-safe tracking.
  - Customer blocked from confirming own request or viewing another customer's tracking.
  - Push delivery failure does not roll back committed phase updates.
  - Machine & worker conflict/overlap prevention.
  - Schedule recommendation approval updates live assignments and estimates; rejection leaves live assignments unchanged.
- **Security tests (`tests/security/test_security.py`):**
  - Role-based access control across customer, worker, supervisor, manager, and owner_admin (including supervisor exclusion from offerings/customers/requests, manager exclusion from machines/optimisation/admin, and worker exclusion from the production board and unassigned orders/tasks).
  - Manager employee creation, soft deactivation with safe task reassignment, historical assignment preservation, and protection of `owner_admin` accounts.
  - Portal isolation between customer and staff logins.
  - Reference image upload MIME validation.

### Frontend (`apps/web/src/test/`)
```powershell
cd apps\web
npm test
npm run build
```
Covers customer offering catalog rendering (without pricing), responsive navigation menu toggle, route protection for unauthenticated manufacturer access, customer order request submission, customer tracking page with allocated machines & push fallback, and manufacturer request confirmation.
