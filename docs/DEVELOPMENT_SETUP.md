# StitchTrack Windows Development Setup Guide

## Prerequisites
- **Node.js** 20+ and **npm**
- **Python** 3.11–3.13 (Python 3.12 recommended for `ortools` and `scikit-learn` wheels; `scripts/setup.ps1` uses `uv` if available)
- **PostgreSQL** 16+ (or Docker Desktop; if neither is installed, `scripts/database.ps1` automatically provisions portable PostgreSQL 16.8 binaries into `.postgres-local/`)

## Automated Setup
```powershell
.\scripts\setup.ps1
```
This script creates `.env` from `.env.example` with fresh development keys (including VAPID keys), installs backend and frontend dependencies, starts PostgreSQL, runs `alembic upgrade head`, and loads development seed data.

## Starting Development Servers
```powershell
.\scripts\dev.ps1
```
- Frontend Web App: `http://localhost:5173`
- Backend API & Swagger Docs: `http://localhost:8000/docs`

## Development Seed Accounts (Local Dev Only)
All seeded accounts share the development password `StitchTrack!Dev2026`:

| Role | Email | Portal |
|---|---|---|
| Owner / Admin | `owner@stitchtrack.dev` | `/staff/login` |
| Manager | `manager@stitchtrack.dev` | `/staff/login` |
| Production Supervisor | `supervisor@stitchtrack.dev` | `/staff/login` |
| Worker | `worker1@stitchtrack.dev` (`worker2`..`worker4`) | `/staff/login` |
| Customer 1 | `customer1@stitchtrack.dev` | `/customer/login` |
| Customer 2 | `customer2@stitchtrack.dev` | `/customer/login` |

> **Note:** Seeded `ProductionTimeRecord` entries are explicitly tagged `data_source="synthetic_demo"` for development demonstration and are never misrepresented as genuine production history.
