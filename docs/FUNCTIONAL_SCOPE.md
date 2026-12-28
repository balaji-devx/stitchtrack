# StitchTrack — Functional Scope & Page Map

**Project:** StitchTrack — Intelligent Garment Production & Resource Optimisation  
**Document status:** Revised functional baseline  
**Priority:** Finalise functionality and page inventory before CSS or visual design  
**Product surfaces:** Manufacturer operations web app + customer responsive mobile web app

---

## 1. Product definition

StitchTrack coordinates garment-production orders from customer request through manufacturing phases. It has two deliberately separate experiences.

### Manufacturer operations application

Used by the manufacturer and authorised staff to manage the company's available offerings, incoming requests, customers, production phases, workers, machines, and order schedules. Its main intelligence feature recommends how to use available workers and machines to meet order deadlines.

### Customer mobile web application

Used by customers to browse a manufacturer's company list, submit an order request, and track a confirmed order. The customer-facing tracking page is intentionally limited to:
1. Current production phase and phase progress.
2. Machines allocated to that customer's order.
3. Estimated completion date.

The customer receives a push notification whenever the order enters a new customer-visible production phase.

### Pricing boundary

Pricing is discussed directly between the customer and manufacturer outside StitchTrack (for example, by phone or in person). StitchTrack does not calculate, display, negotiate, approve, or store prices. It has no quotation, invoice, payment, refund, or checkout functionality.

The customer may submit an order request in StitchTrack. The manufacturer then contacts the customer directly to discuss pricing and any final details. The manufacturer confirms the request in StitchTrack only after the parties agree to proceed.

---

## 2. User roles

| Role | Main responsibilities | Access boundary |
|---|---|---|
| Owner / Administrator | Manage staff access, company offering list, workflow configuration, and system settings | Full manufacturer workspace |
| Manager | Review requests, confirm orders, view schedules, approve optimisation recommendations | Business-wide operational access |
| Production Supervisor | Manage phases, assign work, operate production board, review scheduling recommendations | Production, worker, and machine operations |
| Worker / Operator | View assigned work and update permitted task/phase progress | Assigned work only |
| Customer | Browse company offerings, submit order requests, track own confirmed orders | Only own requests and customer-safe tracking data |

Access control must be enforced by the backend, not only by frontend navigation. Worker access should be limited to assigned work and the actions granted to that role.

---

## 3. Customer mobile web application — page inventory

The customer application is mobile-first and responsive on phone, tablet, and desktop. It is not a full manufacturer dashboard.

| Page | Purpose | Functions and visible information |
|---|---|---|
| Company offerings | Browse what the manufacturer accepts | Active company-listed garment types/services, brief descriptions, available options, specifications required for a request, and manufacturer contact details |
| Offering detail / order request | Request an order from the company list | Select offering, quantity, required specifications/options, optional reference attachment, requested completion date, customer contact details, submit request |
| Sign in / account verification | Securely identify the customer | Sign in or verify contact using the selected authentication method; link the customer to their own requests/orders |
| My requests / orders | View submissions and confirmed orders | Request state and list of active/completed orders belonging to the signed-in customer |
| Order tracking | Track one confirmed order | Customer-visible phase timeline, current phase, last phase update, allocated machine list for that order, and one estimated completion date |
| Notification permission / preferences | Enable production updates | Request browser push-notification permission and show whether notifications are enabled |

### Customer order request states

Before production tracking is available, a request can show a minimal status:
- Submitted
- Under manufacturer review / direct discussion
- Confirmed
- Not accepted

These are request/acceptance states, not production phases. The customer can access production tracking after the manufacturer confirms the order.

### Exact customer tracking scope

The order tracking page displays only:
- Order reference and the selected company offering.
- Current production phase and completed/current/upcoming customer-visible phases.
- Machines allocated to that specific order (customer-safe machine names or types).
- Estimated completion date, with a clear last-updated timestamp.

Do not show:
- Price, quote, payment, invoice, or balance information.
- Worker names, personal details, individual performance, or staff workload.
- Other customers' orders or factory-wide machine availability.
- Internal task notes, production bottlenecks, model predictions, confidence scores, or optimisation reasoning.
- Detailed production cost, material cost, or business-sensitive operational data.

The phrase “machine list” is interpreted as the machines allocated to the customer's own order. It does not mean the customer can browse the manufacturer's entire machine register.

### Customer notifications

A push notification is generated whenever the manufacturer moves the order into a new customer-visible production phase. Each notification should contain:
- Order reference.
- New phase name.
- A short, customer-safe update.
- A deep link to that order's tracking page.

Notifications must be sent only after the phase change is committed. If push permission is denied or unavailable, the order's tracking page must still show the latest phase. Browser push requires customer permission and a supported browser/service worker; the app must clearly indicate when notifications are disabled.

---

## 4. Manufacturer operations web application — page inventory

The manufacturer application is designed for desktop/tablet productivity and remains responsive for essential use on phones.

### A. Authentication and overview

| Page | Purpose | Main functions |
|---|---|---|
| Staff sign in | Authenticate manufacturer staff | Secure login, session handling, validation |
| Forgot password | Recover staff access | Secure password reset |
| Operations dashboard | Show the current production situation | New requests, confirmed active orders, orders by phase, deadlines approaching, overdue orders, worker workload, machine availability, latest updates |
| Staff account | Personal account and access | View permitted profile fields, change password, sign out |

### B. Company list and customer/order intake

| Page | Purpose | Main functions |
|---|---|---|
| Company offerings list | Maintain what customers can request | Create, edit, activate/deactivate company-listed garment types/services; define descriptions, options, required request fields |
| Offering detail | Configure one listed offering | Define accepted specifications, variants/options, instructions, active status; no price field |
| Customer directory | Find customer records | Search by name/contact, open customer, view their own order history |
| Customer detail | Customer contact and order context | Contact details, requests, confirmed orders, internal manufacturer notes |
| Incoming requests | Review customer submissions | Filter requests, inspect requested offering/specifications, customer details, requested completion date |
| Request detail | Process one submitted request | Mark under review, record internal contact outcome, confirm or decline; internal notes; no quote or payment workflow |
| Order detail | Single source of truth for a confirmed order | Customer and offering, specifications, requested deadline, current phase, phase history, assigned workers, allocated machines, estimated completion, schedule recommendation |

The manufacturer contacts the customer directly to agree on pricing. That pricing conversation remains outside StitchTrack. The request may be confirmed in the system after the agreement; no price is entered into the application.

### C. Production phases and execution

| Page | Purpose | Main functions |
|---|---|---|
| Production board | View confirmed orders by current phase | Search/filter orders, view phase queues and deadlines, open an order, perform permitted phase transition |
| Phase/task detail | Update production progress | Start/update/complete the assigned work, record actual start/end, add internal operational note, report a blocker |
| Phase configuration | Define the production flow | Add/edit/reorder phases, configure allowed transitions, choose customer-visible phase labels, mark optional phases |
| Phase history | Audit order progress | Previous and new phase, actor, date/time, and authorised reason/note |

The exact phases are configurable by the manufacturer. A starting example is:

1. Order confirmed
2. Production planning
3. Material preparation (if required by the business workflow)
4. Cutting
5. Stitching
6. Finishing
7. Quality inspection
8. Alteration / rework (only when required)
9. Final completion

A phase transition must be recorded with order, previous phase, new phase, actor, and timestamp. Optional/repeated steps such as rework must be supported. Customer notifications are sent only for phase transitions configured as customer-visible.

### D. Worker management

| Page | Purpose | Main functions |
|---|---|---|
| Worker list | Maintain workforce records | Add/edit/deactivate worker, role, skills, working hours, availability |
| Worker detail | Inspect worker capacity and capability | Skills, machine qualifications (if applicable), availability, assigned workload, work history |
| Worker assignment | Allocate work to a person | Assign/reassign worker, check skills and availability, show workload/conflict warnings |

Worker records should contain only operational information needed for assignment, such as skills, shift/working availability, and current workload. Avoid payroll or HR functionality.

### E. Machine management

| Page | Purpose | Main functions |
|---|---|---|
| Machine list | Maintain the manufacturer's machine register | Add/edit machine, machine type, capabilities, location, active status |
| Machine detail | Inspect one machine | Capabilities, availability, planned downtime, current assignment, usage/work history |
| Machine availability | Understand usable capacity | Available, allocated/in use, unavailable, or scheduled downtime; availability calendar |
| Machine allocation | Assign a machine to production work | Select compatible available machine, record planned use, prevent overlapping allocation |

Machine data is entered and maintained by authorised staff in the initial release. Do not claim automatic telemetry, CCTV monitoring, or IoT data collection.

### F. Production optimisation and deadline planning

| Page | Purpose | Main functions |
|---|---|---|
| Optimisation workspace | Generate a recommended plan for an order or set of orders | Select orders, requested deadlines, available workers/machines, run the model/optimiser |
| Schedule recommendation detail | Inspect the proposed plan | Recommended worker and machine per task/phase, work sequence, planned start/end, estimated completion date, deadline feasibility, capacity conflicts and alternatives |
| Schedule approval | Apply a recommendation | Accept, edit, or reject the proposed plan; manual override with reason; publish approved assignments to production |
| Model status / evaluation | Internal model governance | Model version, training data period/source, sample count, evaluation metrics, last training date, limitations and model status |

#### Required optimisation behaviour

The manufacturer-side system must help answer:

- Which available machine is suitable for each production task?
- Which available worker has the required skill and capacity?
- In what sequence should tasks be scheduled?
- When should each task start and finish?
- Can the requested deadline realistically be met?
- If not, what is the estimated completion date and which constraint causes the delay?
- What alternative worker/machine allocation or sequence could improve completion time?

#### ML model and optimisation engine responsibilities

These are related but distinct components:

1. **Trained ML model:** learns from historical production records to estimate task/phase duration or total production time from relevant inputs such as garment type, complexity, task type, machine capability, worker skill/experience bands, and recorded historical duration. The feature set must be based only on data available when the estimate is made.
2. **Scheduling optimiser:** uses those duration estimates together with hard operational constraints to recommend worker/machine assignments and task sequence. Constraints include worker skills, worker availability, machine compatibility, machine availability, working hours, task precedence, and target deadlines.
3. **Recommendation output:** provides the proposed allocations, planned timeline, estimated completion date, and whether the target deadline is feasible.
4. **Human approval:** manager/supervisor reviews and accepts, edits, or rejects the recommendation. The system must never silently reassign live production work.

An ML model alone should not be described as guaranteeing the mathematically best schedule. The trained model estimates durations; a constraint-based optimisation method searches for a feasible/high-quality schedule using the defined objective and constraints.

#### Cold-start and model integrity

A meaningful trained model requires reliable historical production data. During initial development, capture task, phase, machine, worker-skill, planned-time, actual-time, interruption, and completion records. If historical data is insufficient, use a clearly labelled baseline estimate for early testing and do not represent it as a validated trained model. Any academic demonstration dataset must be identified as synthetic or collected data, as applicable.

Model evaluation should use a chronological holdout to avoid training on future information. Duration estimates can be evaluated with MAE/RMSE. Report dataset size, date range, model version, and limitations. Optimisation performance should be assessed against stated objectives and operational constraints, not by model accuracy alone.

### G. Minimal administration

| Page | Purpose | Main functions |
|---|---|---|
| Staff and role management | Control staff access | Create/deactivate staff accounts, assign roles and permissions |
| Business settings | Configure business identity and working calendar | Company details, working days/hours, time zone, contact details |
| Notification settings | Configure phase update delivery | Customer-visible phase events, notification template, push delivery configuration |
| Audit history | Trace important changes | Order confirmation, phase changes, worker/machine assignments, schedule approvals, role changes |

No separate inventory, accounting, payment, payroll, procurement, customer chat, or enterprise resource planning modules are included in this version.

---

## 5. Core end-to-end workflows

### Workflow 1 — Browse and request an order
1. Manufacturer publishes active offerings in the company list.
2. Customer browses the list and opens an offering.
3. Customer enters the required order details, quantity, specifications, contact details, and requested completion date.
4. Customer submits the request.
5. Manufacturer receives the request in the incoming request queue.
6. Customer and manufacturer contact each other directly to discuss and agree on pricing outside StitchTrack.
7. Manufacturer confirms or declines the request in StitchTrack.
8. A confirmed order becomes eligible for production planning.

### Workflow 2 — Plan production and allocate resources
1. Supervisor selects confirmed orders and their requested deadlines.
2. System obtains required production phases/tasks for each order.
3. Trained model estimates task/phase durations using available historical data.
4. Scheduling optimiser checks machine compatibility, worker skills, capacity, availability, working hours, task sequence, and deadlines.
5. System proposes worker/machine allocations and a planned schedule.
6. Manager/supervisor accepts, edits, or rejects the recommendation.
7. Approved assignments appear on the production board and worker work queues.

### Workflow 3 — Execute production
1. Worker views assigned work.
2. Worker starts or updates the task and records actual progress.
3. Staff completes the phase and moves the order to the next permitted phase.
4. The system records who changed the phase and when.
5. If the next phase requires different resources, supervisor can rerun or edit the schedule.
6. Customer-facing phase notification is triggered after a customer-visible transition is committed.

### Workflow 4 — Customer tracking
1. Customer signs in and opens their confirmed order.
2. Customer sees the current phase and phase timeline.
3. Customer sees only machines allocated to that order.
4. Customer sees the estimated completion date.
5. Every configured customer-visible phase transition triggers a push notification when permission and browser support are available.
6. The tracking page always shows the latest committed information even when push delivery is unavailable.

---

## 6. Core data entities

Minimum expected domain records:

- Manufacturer / Business
- User, Role, Permission, UserRole
- Customer
- CompanyOffering, OfferingOption, RequiredOrderField
- OrderRequest, Order, OrderItem / OrderSpecification
- ProductionWorkflow, WorkflowPhase, AllowedPhaseTransition
- ProductionTask, TaskEvent, PhaseEvent
- Worker, WorkerSkill, WorkerAvailability, WorkerAssignment
- Machine, MachineCapability, MachineAvailability, MachineAllocation, MachineDowntime
- ProductionTimeRecord (planned and actual duration)
- SchedulePlan, ScheduleRecommendation, ScheduleAssignment
- MLModelVersion, ModelEvaluation
- CustomerDeviceSubscription / PushSubscription
- Notification, NotificationDeliveryAttempt
- AuditEvent, Attachment (only where an offering/request requires it)

No pricing, quote, invoice, payment, refund, stock, or payroll entities are required.

All order, phase, assignment, and schedule records must be linked with stable IDs and timestamps. Important state changes must be auditable.

---

## 7. Key business rules

1. Customers can browse only active offerings published by the manufacturer.
2. Customers can submit an order request using the fields configured for the selected offering.
3. Price discussions happen directly between customer and manufacturer and are not stored in StitchTrack.
4. A submitted request is not a confirmed production order until authorised manufacturer staff confirm it.
5. Only the relevant customer can access their own request and confirmed order tracking.
6. Customers see only customer-visible phases and machines allocated to their own order.
7. Customers never see worker names, worker workload, machine availability outside their own order, or internal optimisation details.
8. Every phase transition records order, previous phase, new phase, user, and timestamp.
9. Push notifications are triggered after a committed customer-visible phase transition; retrying notification delivery must not duplicate the phase event.
10. The estimated completion date is generated from the current approved production plan and is updated when the plan materially changes.
11. A manager/supervisor must approve an optimisation recommendation before it changes live assignments.
12. Manual assignment and schedule override remain available and require an audit record.
13. A machine cannot be double-booked for overlapping work when the machine is marked as unavailable for that period.
14. A worker cannot be allocated to overlapping work beyond their defined availability/capacity.
15. When there is insufficient training data, the interface must label duration estimates as baseline estimates rather than validated ML predictions.

---

## 8. Responsive and device coverage

| Experience | Desktop | Tablet | Phone |
|---|---|---|---|
| Manufacturer app | Full operations dashboard, production board, worker/machine records, optimisation workspace | Responsive management pages and schedule review | Essential order lookup, phase update, and task actions |
| Customer app | Full responsive customer journey | Responsive customer journey | Primary target: offering list, order request, order tracking, push notifications |
| Worker task view | Available within manufacturer app | Available | Must support checking assigned work and updating progress |

Responsive behaviour is functional, not just visual: forms, order lookup, phase updates, and customer tracking must work at narrow screen widths without horizontal overflow. Detailed schedule comparison may be most practical on desktop/tablet but should remain readable on phones.

---

## 9. Push notification requirements

- Use Web Push with a service worker for supported browsers.
- Ask permission in context after explaining that notifications are for production-phase updates.
- Store each customer's authorised push subscription securely.
- Send a notification only when an order enters a configured customer-visible phase.
- Include order reference, phase name, and a link to the order tracking page.
- Do not include prices, worker personal data, internal notes, or sensitive production details.
- Track delivery attempts and handle expired/invalid subscriptions.
- Push failure must not affect the production phase update.
- The tracking page remains the authoritative source of current status.

---

## 10. Non-functional requirements

- **Security:** password hashing, secure authentication/session handling, server-side authorisation, rate limiting, TLS, secret management, secure push-subscription storage.
- **Privacy:** strict customer-to-order access control; manufacturer-only worker, machine, and optimisation data.
- **Integrity:** transactional phase changes and assignments; stable IDs; duplicate-safe notification event handling.
- **Auditability:** order confirmation, phase changes, resource assignments, schedule approvals, and manual overrides must be traceable.
- **Reliability:** clear loading, empty, and error states; push failures do not roll back production updates.
- **Performance:** paginate/search large order and worker/machine lists; index order, phase, date, and assignment fields.
- **Maintainability:** modular frontend/backend, API contracts, database migrations, tests, model versioning.
- **Responsive support:** current evergreen desktop and mobile browsers, with Web Push support detected at runtime.

---

## 11. Release boundary

### MVP — required

1. Staff authentication and role permissions.
2. Manufacturer company offerings list.
3. Customer sign-in and order request submission.
4. Manufacturer request review and confirm/decline actions.
5. Customer records and order details.
6. Configurable production phases and phase history.
7. Worker and machine records, skills/capabilities, and availability.
8. Manual worker/machine assignment.
9. Customer tracking page showing phase, allocated machines, and estimated completion date.
10. Push notifications on customer-visible phase changes.
11. Manufacturer optimisation workspace that estimates durations and recommends a deadline-oriented schedule, with human approval.
12. Responsive web and mobile-web behaviour.

### Explicitly excluded from current scope

- Pricing, quotes, invoices, payments, refunds, and checkout.
- Customer messaging/chat or pricing negotiation inside the application.
- Customer measurement-management portal unless a specific offering later makes a required field necessary.
- Inventory, fabric stock, supplier procurement, payroll, and HR.
- CCTV, computer vision, machine sensors, and IoT telemetry.
- Customer view of worker identities, factory-wide machine lists, internal analytics, or model diagnostics.
- Predictive maintenance and unrelated ERP features.

---

## 12. Functional baseline acceptance checklist

- [ ] Manufacturer can manage the list of offerings customers may request.
- [ ] Customer can submit a request from an active offering.
- [ ] No price or payment field/page/action exists in the application.
- [ ] Manufacturer can review, confirm, or decline a request after direct external discussion with the customer.
- [ ] Manufacturer can configure phases and move confirmed orders through them.
- [ ] Manufacturer can maintain workers, skills, machines, capabilities, and availability.
- [ ] Manufacturer can manually allocate workers and machines.
- [ ] Optimisation workspace can produce an explainable worker/machine schedule against a target deadline.
- [ ] A manager/supervisor must approve recommendations before live assignments change.
- [ ] Customer sees only their order's phase, allocated machine list, and estimated completion date.
- [ ] Customer receives a push notification for every configured customer-visible phase transition when push is enabled.
- [ ] Both applications work responsively on desktop, tablet, and phone.

---

## 13. Assumptions recorded for this baseline

1. “Customer machine list” means the machines allocated to that customer's own confirmed order, not the complete factory machine register.
2. Customers submit an order request in StitchTrack. Pricing is agreed directly outside the application; the manufacturer then confirms the order in the system.
3. Estimated completion is a single current date (and time if the business chooses to calculate it), not a customer-facing analytics dashboard or confidence report.
4. The trained model estimates production duration from historical data; a constraint-based optimiser uses those estimates to recommend allocations and schedule. The recommendation is not automatically applied.
5. Company offerings, production phases, worker skills, machine capabilities, and working calendars are maintained by manufacturer staff.
