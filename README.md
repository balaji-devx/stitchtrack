# StitchTrack
## Intelligent Garment Production & Resource Optimisation

StitchTrack is a web-based garment production management system with a responsive customer-facing mobile web experience. It coordinates customer orders, measurements, production stages, workforce and machine resources, delivery commitments, and operational intelligence.

> Current project stage: functional scope definition. UI styling and visual design are intentionally deferred.

## Product surfaces

1. **Operations web application** — manufacturer/admin workspace for managing customers, orders, production, resources, scheduling, quality, inventory, and reports.
2. **Customer mobile web application** — responsive portal/PWA-style experience for customers to submit or review orders, confirm measurements/materials, track progress, and receive updates.
3. **Shared backend and data layer** — role-based API, relational data model, notifications, audit history, and analytics.

## Documentation

- [Functional requirements and page map](docs/FUNCTIONAL_SCOPE.md)

## Core workflow

Customer enquiry/order intake → measurements and material confirmation → order approval → production planning → cutting → stitching → finishing/quality check → trial/alteration (when required) → ready for delivery → delivered.

Each order has a configurable workflow history. An order may be paused, rejected, cancelled, or returned to an earlier stage with a recorded reason and authorised action.

## Guiding principles

- Track real operational events; do not fabricate progress or predictions.
- Separate customer-visible status from internal manufacturing data.
- Keep every important state transition timestamped and attributable to a user.
- Support phone-sized screens and desktop browsers from the same responsive application.
- Treat AI/optimisation as decision support with explainable inputs, measurable evaluation, and manual override—not as a substitute for operational records.

## Planned technical direction

Proposed baseline: React + TypeScript frontend, responsive/PWA-capable customer experience, FastAPI backend, PostgreSQL database, and a separately versioned analytics/ML layer. Final versions and deployment choices will be recorded during architecture setup.

## Status

The repository currently contains the approved functional baseline only. Implementation, visual design, and final technical architecture follow after requirements validation.
