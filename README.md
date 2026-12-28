# StitchTrack
## Intelligent Garment Production & Resource Optimisation

StitchTrack is a garment-production coordination system with two responsive web experiences:

1. **Manufacturer operations app** — manages company offerings, customer order requests, production phases, workers, machines, and deadline-focused production scheduling.
2. **Customer mobile web app** — lets customers browse a manufacturer's listed offerings, submit an order request, and track an accepted order through production.

The central technical capability is a manufacturer-side intelligence engine that learns production-time patterns and recommends how to allocate machines and workers so orders can meet their deadlines.

> Current stage: functional scope definition. Functionality and page structure are being finalised before CSS, visual design, and detailed UI implementation.

## Customer experience

- Browse the manufacturer's active product/service list.
- Submit an order request using the information required for that offering.
- Contact the manufacturer directly, outside StitchTrack, to discuss and agree on pricing.
- Once the manufacturer confirms the order, track its current production phase.
- See the machines allocated to that order and its estimated completion date.
- Receive a push notification whenever the order moves to another customer-visible production phase.

**StitchTrack does not handle pricing, quotations, invoices, or payments.** It is not an e-commerce checkout application.

## Manufacturer experience

- Maintain the company's list of available garment types/services and request requirements.
- Review customer order requests and manage customer/order records.
- Configure production phases and move orders through those phases.
- Maintain worker skills, availability, and workload.
- Maintain machine capabilities, availability, and downtime.
- Use the trained production model and scheduling optimiser to estimate work duration and recommend worker/machine allocations and a production sequence against a target deadline.
- Review, edit, approve, or reject optimisation recommendations.

## Core order flow

Customer browses company list → submits order request → customer and manufacturer discuss pricing directly outside the system → manufacturer confirms the order → manufacturer plans production → work moves through configured phases → customer receives a push notification at every phase transition → customer sees current phase, allocated machines, and estimated completion.

## Documentation

- [Functional scope and page map](docs/FUNCTIONAL_SCOPE.md)

## Technology direction (provisional)

Proposed baseline: React + TypeScript for the responsive web application, PWA capabilities and Web Push for customer notifications, FastAPI for the backend, PostgreSQL for operational data, a trained ML model for production-time estimation, and a constraint-based optimisation engine for worker/machine scheduling. Final libraries, model choice, hosting, and deployment will be recorded during architecture setup.

## Scope boundaries

No in-app pricing or payments, inventory management, CCTV, machine sensors/IoT, payroll, customer chat, customer-visible worker details, or unrelated ERP features in the current scope. Machine and worker operational data is maintained by manufacturer staff; the customer sees only the machine allocation for their own confirmed order.

## Status

The repository contains the functional baseline. Implementation begins after this scope is reviewed and frozen.
