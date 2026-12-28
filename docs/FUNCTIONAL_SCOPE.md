# StitchTrack — Functional Scope & Page Map

**Project:** StitchTrack — Intelligent Garment Production & Resource Optimisation  
**Document status:** Proposed baseline for review  
**Scope:** Functional behaviour, pages, navigation, roles, workflows, and responsive web/mobile-web coverage. Visual styling is out of scope for this document.

---

## 1. Product definition

StitchTrack is a production operations platform for a garment/tailoring business. It manages the complete lifecycle of an order, from customer enquiry and measurement capture through production, quality, trial/alteration, delivery, and after-sales history.

It has two primary user experiences:

- **Operations web app:** staff and management workspaces, optimised for desktop/tablet but usable on phones.
- **Customer mobile web app:** customer self-service portal, designed mobile-first and also usable on desktop.

Both experiences use the same backend, order records, workflow history, and notification system. They expose different permissions and information.

### In-scope capabilities

- Identity, authentication, roles, and permissions.
- Customer and measurement records.
- Products/services, fabric/material selection, and order creation.
- Order costing, approval, deposits/payments recording, and due dates.
- Production stages, assignments, work queues, and progress history.
- Machine, worker, and capacity records.
- Scheduling and resource allocation.
- Quality checks, trials, alterations, and rework.
- Inventory/material consumption (basic operational control).
- Delivery, collection, and order closure.
- Notifications and customer-visible tracking.
- Reports, operational analytics, and audit history.
- Predictive/optimisation features introduced only when sufficient reliable data exists.

### Explicitly out of scope for the first functional release

- CCTV-based monitoring or computer-vision worker surveillance.
- Mandatory QR-code scanning for every stage. QR/barcode labels may be an optional shortcut later; normal manual search and status updates must always work.
- Full accounting/ERP, payroll, biometric attendance, supplier marketplace, public e-commerce catalogue, and courier fleet management.
- Fully automated decisions that block staff from applying an authorised manual override.
- Claims of predictive accuracy without a trained model and evaluation dataset.

---

## 2. User roles and access boundaries

| Role | Main responsibilities | Access boundary |
|---|---|---|
| System Owner | Business configuration, users, permissions, global settings | All business data and configuration |
| Manager | Operations overview, order approvals, planning, reports, exceptions | Business-wide operational data |
| Order Desk / Receptionist | Customer records, enquiries, measurements, order intake, payments recorded | Customer and order intake; no system administration |
| Production Supervisor | Production board, stage assignment, capacity, delays, rework | Production and resource operations |
| Worker / Tailor | Assigned tasks, work status, notes, material usage, completion | Only assigned/authorised tasks |
| Quality Inspector | Inspection checklists, defect records, pass/fail, rework request | Quality tasks and relevant order details |
| Storekeeper | Material catalogue, stock, reservations, issues, returns | Inventory and material movements |
| Customer | Own profile, own orders, approvals, progress, notifications | Only their own customer-visible data |

Permissions must be enforced by the backend, not merely by hiding frontend navigation. A user may have more than one role if explicitly granted.

---

## 3. Application navigation / page inventory

## A. Operations web application

### A1. Authentication and account

| Page | Purpose | Key functions |
|---|---|---|
| Sign in | Staff authentication | Email/username + password, validation, session handling |
| Forgot password | Account recovery | Request reset and complete reset through secure token |
| Account profile | Personal account | View/update permitted profile fields, change password |
| Notifications | Operational alerts | Read, filter, mark read, open related record |
| Access denied | Permission failure | Explain lack of access; return to authorised page |

### A2. Overview and daily operations

| Page | Purpose | Key functions |
|---|---|---|
| Operations dashboard | Business snapshot | Orders by status, due/overdue orders, production load, blocked work, low stock, machine availability, recent activity |
| Activity log | Chronological operational events | Filter by date, user, order, event type; inspect event details |
| Alerts & exceptions | Work needing attention | Delays, overdue milestones, quality failures, machine downtime, material shortages |

Dashboard metrics must be derived from stored records. Empty-state values should be zero/empty, never demo-generated figures in production.

### A3. Customer and order intake

| Page | Purpose | Key functions |
|---|---|---|
| Customer list | Customer directory | Search, filter, sort, create, open customer |
| Create/edit customer | Customer record | Name, phone, email (optional), address (optional), preferences, consent |
| Customer detail | Customer 360 view | Contact details, measurement profiles, order history, notes, communication history |
| Measurement profiles | Capture reusable measurements | Measurement type, labelled values, unit, date, taken by, notes, version/history |
| Measurement detail | Inspect a measurement set | Compare versions, mark current, record corrections |
| Enquiries | Track prospective work | Enquiry source, requested service, notes, follow-up status |
| Order list | Search and manage all orders | Search by order/reference/customer; filter by stage, priority, due date, status |
| Create order wizard | Create a garment order | Select customer, item/service, quantity, measurements, fabric/material, design/specifications, attachments, due date |
| Order detail | Single source of truth for an order | Summary, items, cost, approvals, stage timeline, assignments, materials, quality, notes, files, event history |
| Order edit / revision | Controlled amendments | Revise permitted details; capture reason and revision history |
| Quote / estimate | Calculate proposed cost | Labour, material, extras, discounts, tax configuration, validity; approve/reject |
| Payment record | Record payment events | Amount, mode, reference, date, receipt; partial/final payment and refund record if permitted |

Order status and production stage are related but distinct. Commercial status (draft, awaiting approval, confirmed, cancelled, closed) must not be confused with manufacturing progress.

### A4. Production management

| Page | Purpose | Key functions |
|---|---|---|
| Production board | Visualise active work by stage | Stage columns/list, search, priority, due date, drag/drop only if transition is permitted, manual transition action |
| Work queue | Tasks needing assignment or action | Filter by stage, skill, priority, due date, assigned/unassigned |
| Task detail | Execute a production task | Start, pause, resume, complete, add notes, record actual time, attach evidence, report blocker |
| Stage configuration | Configure workflow stages | Name, sequence, allowed transitions, role permissions, customer-visible label, expected duration |
| Stage history | Audit progress | Who changed stage, when, previous/new state, reason, notes |
| Production calendar | Plan work against dates | View orders/tasks by due date, planned start/end, capacity warnings |
| Delay / blocker management | Handle at-risk work | Reason category, impact, owner, corrective action, revised estimate, resolution |

Default garment workflow (business-configurable):
1. Enquiry / order intake
2. Measurement and specification confirmation
3. Quote and customer approval
4. Material reservation / preparation
5. Cutting
6. Stitching
7. Finishing
8. Quality inspection
9. Trial / fitting (when required)
10. Alteration / rework (when required)
11. Final quality approval
12. Ready for delivery
13. Delivered / collected

Not every product requires every stage. The workflow must support optional and repeatable steps such as trial and alteration. Stage transitions require valid permissions and should capture timestamps, actor, and reason where relevant.

### A5. Worker and machine resources

| Page | Purpose | Key functions |
|---|---|---|
| Worker directory | Maintain workforce records | Worker profile, skills, active status, capacity/availability |
| Worker detail | Review worker activity | Assigned tasks, workload, completed tasks, recorded time, skill profile |
| Assignment panel | Assign work | Assign/reassign task, required skill, estimated effort, due date, workload warning |
| Machine directory | Maintain machine register | Machine type, identifier, location, capabilities, active status |
| Machine detail | Machine operational record | Current status, usage log, maintenance log, assigned tasks |
| Machine availability | See usable capacity | Available, in use, unavailable, maintenance; planned downtime |
| Maintenance work orders | Track maintenance | Issue, priority, owner, planned/actual maintenance, downtime, resolution |
| Capacity planner | Balance production load | Worker/machine capacity, conflicts, overload and bottleneck indicators |

Do not claim live machine telemetry. In the initial version, machine status and usage are entered by authorised staff. Sensors/IoT integration can be a later extension.

### A6. Quality and rework

| Page | Purpose | Key functions |
|---|---|---|
| Inspection queue | Show items awaiting quality checks | Filter by order, stage, priority, age |
| Inspection form | Record quality outcome | Configurable checklist, pass/fail, defect category, severity, notes, evidence |
| Defect detail | Track a defect | Owner, correction action, status, linked rework task |
| Rework queue | Manage failed items | Assign correction, return to relevant stage, record cause and completion |
| Trial / fitting record | Capture fitting feedback | Fit outcome, requested adjustments, customer/staff notes, next action |

A failed inspection cannot silently advance to delivery-ready. It must pass through a permitted correction/reinspection path or an explicitly authorised exception.

### A7. Inventory and materials

| Page | Purpose | Key functions |
|---|---|---|
| Material catalogue | Define materials | Name, category, unit, SKU/reference, reorder threshold |
| Stock overview | Current stock | On-hand, reserved, available, low-stock indicators |
| Material detail | Inspect material | Movements, reservations, suppliers (basic), usage |
| Stock receipt | Add stock | Quantity, source/reference, date, unit cost (optional) |
| Material issue/return | Record consumption | Order/task link, quantity issued, used, returned, waste |
| Reservation list | Prevent double allocation | Reserve/release material against confirmed orders |
| Stock adjustment | Correct count | Adjustment reason, approver, audit record |

Use a stock movement ledger rather than directly overwriting quantity. Available stock = on-hand minus active reservations, subject to the chosen unit/stock rules.

### A8. Delivery and closure

| Page | Purpose | Key functions |
|---|---|---|
| Ready-for-delivery queue | Orders cleared for handover | Verify final QC, balance/payment policy, contact details |
| Delivery detail | Arrange handover | Pickup/delivery mode, planned date, handover notes |
| Delivery confirmation | Close order handover | Delivered/collected timestamp, recipient, confirmation/reference |
| Completed orders | Historical records | Search, filter, view timeline, permitted reopen/after-sales action |

### A9. Reporting and intelligence

| Page | Purpose | Key functions |
|---|---|---|
| Reports hub | Choose reports | Orders, turnaround, delays, stage throughput, worker/machine utilisation, defects, material consumption |
| Report detail | Analyse selected report | Date range, filters, table/chart data, export |
| Forecast / prediction centre | Decision support | Predicted completion range, delay risk, bottleneck signals, model version, confidence/limitations |
| Scheduling recommendations | Recommend resource allocation | Candidate assignments/sequence, constraints, estimated impact, accept/reject/manual edit |
| Model monitoring (admin/manager) | Govern ML components | Dataset window, model version, evaluation metrics, drift/quality warnings, last updated |

Intelligence must be introduced incrementally:
- Baseline release: deterministic estimates based on configured stage durations and current queue/capacity.
- Later ML release: completion-time/delay prediction trained on historical order and stage data; show evaluation metrics and prediction context.
- Later optimisation: resource scheduling recommendations with explicit constraints and human approval.
- Predictive maintenance only when sufficient reliable machine usage/failure/maintenance history exists.

### A10. Administration

| Page | Purpose | Key functions |
|---|---|---|
| User management | Staff accounts | Create, edit, deactivate, assign roles, reset access |
| Role/permission matrix | Access governance | Configure permitted actions by role |
| Business settings | Business profile | Name, address, contact, time zone, working days/hours |
| Order settings | Commercial defaults | Numbering, quote validity, deposit/payment rules, due-date rules |
| Workflow settings | Production configuration | Stages, transitions, optional stages, customer-visible names |
| Master data | Shared reference data | Garment types, services, units, defect categories, task types |
| Notification settings | Communication rules | Event subscriptions, channels, templates |
| Audit log | Accountability | Search immutable business/security events; restrict access |

---

## B. Customer mobile web application

The customer portal is a separate permission-controlled experience, not a staff dashboard squeezed onto a phone.

### B1. Entry and identity

| Page | Purpose | Key functions |
|---|---|---|
| Welcome / sign in | Customer entry | Phone/email-based sign in; password or verified OTP based on selected auth design |
| Registration / account claim | Connect customer to business record | Verify contact and safely link existing customer record; avoid duplicate profiles |
| Forgot access | Recover account | Secure reset/verification |
| Customer profile | Manage own details | Update permitted contact/address/preferences |
| Notification centre | Personal updates | View order alerts, read/unread, open related order |

### B2. Customer order experience

| Page | Purpose | Key functions |
|---|---|---|
| Home / order overview | Show own active orders | Current orders, latest update, next action, due-date summary |
| My orders | Order history | Active, completed, cancelled; search/filter if many |
| Order detail | Customer-safe order view | Item summary, approved specifications, due date/estimate, payment summary, progress timeline, next action |
| Track order | Simple progress tracking | Current customer-facing stage, last updated, completed stages, expected next milestone |
| New order request | Request service/order | Select service/item, quantity, preferences, requested date, notes, reference images |
| Measurement review | Review measurement set | View measurements, request correction/appointment; direct edits only if business policy permits |
| Material/design approval | Confirm choices | View assigned fabric/material/design details, approve or request change |
| Quote review | Approve proposed cost | View quote, validity, line items, approve/reject/request clarification |
| Payment information | View payment record | Amount due/paid, payment events, payment instructions; gateway only if integrated |
| Trial / alteration feedback | Submit fitting response | Confirm trial outcome, request adjustment, add notes |
| Delivery / collection | Understand handover | Ready status, pickup/delivery instructions, confirm receipt where enabled |
| Help / contact | Contact business | Business contact details, order-linked message/request, FAQs |

Customer views must not reveal internal worker notes, staff contact details, machine utilisation, internal defect commentary, cost margins, other customers, or unrestricted workforce data.

### B3. Mobile-web behaviours

- Responsive layout from narrow phone widths through tablet and desktop.
- Touch-friendly controls, readable form validation, and low-friction navigation.
- Persistent session with secure sign-out and session expiry.
- Uploads support camera/gallery file selection where supported by browser.
- Progress tracking remains usable without installing an app.
- PWA installation/offline shell may be added, but offline order mutations must not be promised unless conflict-safe sync is implemented.
- Important status and approval changes should be accessible and clearly timestamped.
- Accessible labels, keyboard support, and semantic form controls.

---

## 4. Shared domain objects

Core records expected in the data model:

- Business / Branch (branch support can be optional initially)
- User, Role, Permission, UserRole
- Customer, CustomerContact, CustomerPreference
- MeasurementProfile, MeasurementValue, MeasurementRevision
- Enquiry
- ProductOrService, GarmentSpecification, Order, OrderItem, OrderRevision
- Quote, QuoteLine, Approval
- Payment, Refund (recording only unless gateway integration is selected)
- ProductionWorkflow, WorkflowStage, AllowedTransition
- ProductionTask, TaskAssignment, TaskEvent, StageEvent
- Worker, WorkerSkill, WorkerAvailability, RecordedWorkTime
- Machine, MachineStatusEvent, MachineUsageEvent
- MaintenanceWorkOrder
- Material, StockLocation, StockMovement, MaterialReservation, MaterialConsumption
- QualityChecklist, Inspection, Defect, ReworkTask, TrialRecord
- Delivery, DeliveryEvent
- Attachment, Notification, NotificationPreference
- AuditEvent
- Prediction, ModelVersion, SchedulingRecommendation (later intelligence layer)

All business records should have stable IDs, created/updated timestamps, and ownership/tenant scoping. Important state changes should be append-only events or otherwise auditable.

---

## 5. Key end-to-end workflows

### Workflow 1 — Customer onboarding and measurement
1. Staff searches for an existing customer by verified contact.
2. If absent, staff creates a customer record.
3. Staff records a measurement profile with units, taken date, author, and notes.
4. A corrected measurement creates a new revision; prior measurements remain in history.
5. Customer may view the approved customer-visible measurement set and request a correction.

### Workflow 2 — Order intake and approval
1. Staff selects customer and creates one or more order items.
2. Staff captures garment/service specifications, measurements, materials, attachments, priority, and requested due date.
3. System calculates a quote from configured rates and quantities; manager may adjust with a reason.
4. Customer reviews and approves/rejects/requests clarification.
5. Confirmed order becomes eligible for planning. A deposit/payment can be recorded according to business policy.

### Workflow 3 — Production planning and execution
1. Supervisor reviews confirmed orders and outstanding work.
2. System creates required production tasks from the configured workflow.
3. Supervisor assigns tasks based on skills, worker availability, machine capability, and workload.
4. Worker sees only authorised assigned tasks.
5. Worker starts/pauses/resumes/completes work and records notes/time/material use.
6. A valid stage transition records actor, timestamp, previous state, new state, and reason if required.
7. A delay/blocker creates an exception and may trigger a customer-safe update.

### Workflow 4 — Quality, trial, and alteration
1. Completed production task enters inspection queue.
2. Inspector completes checklist and records pass/fail plus defects.
3. Failure creates rework with a linked correction task and reason.
4. Rework is completed and reinspected.
5. Trial is scheduled/recorded when applicable.
6. Customer fitting feedback can create alteration work.
7. Only a passed final inspection can move to ready-for-delivery, unless an authorised, audited exception is defined.

### Workflow 5 — Materials and stock
1. Confirmed order needs material quantities.
2. Storekeeper checks available stock and reserves material.
3. Material is issued to the relevant order/task.
4. Actual consumption, return, and waste are recorded.
5. Stock ledger updates and low-stock warnings are generated.

### Workflow 6 — Delivery and closure
1. Cleared order appears in ready queue.
2. Staff checks handover and payment policy.
3. Delivery/collection is arranged.
4. Handover is confirmed with date, recipient, and reference.
5. Order closes and remains searchable in history.

### Workflow 7 — Customer tracking and notifications
1. Customer signs in and sees only linked orders.
2. Order detail presents customer-safe stages and milestones.
3. Relevant events trigger notifications according to preferences and channel availability.
4. Customer approval or response is linked to the exact order/revision.
5. Customer can raise a question or correction request linked to the order.

---

## 6. State model and business rules

### Commercial order status
- Draft
- Awaiting customer approval
- Confirmed
- On hold
- Cancelled
- Completed / closed

### Production status
- Not planned
- Planned
- In progress
- Blocked
- Awaiting quality
- Rework required
- Ready for delivery
- Delivered

Production stage is a separate field/relationship and follows configurable stage transitions. A confirmed order may have multiple items or task branches, so order-level progress must be calculated from item/task states rather than assuming one linear task.

### Mandatory rules
1. Every order belongs to one customer and has a unique human-readable reference.
2. Every order revision records who changed it, when, and why.
3. A customer can only access their own linked customer profile and orders.
4. A worker can only update tasks allowed by their role and assignment.
5. A task cannot be completed without required fields/checklist data.
6. A stage transition must be valid for the configured workflow.
7. A quality failure creates a tracked corrective path; no silent progression.
8. Material stock changes are recorded as movements, not untraceable overwrites.
9. Estimates and predictions show their basis and last-updated time.
10. Manual overrides require permission and a reason.
11. Notifications are generated from committed events; failed delivery must not roll back the underlying order update.
12. Soft deletion/deactivation is preferred for business records needed by order history and audit.

---

## 7. Responsive and device coverage

| Surface | Desktop | Tablet | Phone |
|---|---|---|---|
| Operations app | Full navigation, dashboards, boards, detailed tables | Condensed navigation, responsive tables/boards | Core task actions and lookup; tables convert to compact lists |
| Customer portal | Full customer portal | Responsive customer portal | Primary target; single-column forms and order tracking |
| Worker task view | Available | Available | High-priority workflow: view task, update status, notes, blocker, completion |

Responsive is a functional requirement: all page actions must remain possible at supported widths, not merely render without overflow. Dense admin operations may be more efficient on desktop, but critical lookups and task updates must remain usable on phone.

---

## 8. Notifications and event triggers

Initial event catalogue:
- Order request received
- Quote issued, approved, rejected, or revised
- Order confirmed or put on hold
- Material/design approval requested or completed
- Production started
- Customer-visible milestone completed
- Delay / revised expected completion date
- Trial appointment or fitting action required
- Alteration requested/completed
- Order ready for pickup/delivery
- Order delivered/collected
- Payment recorded (receipt/record update)

Channels: in-app first; email/SMS/WhatsApp only after provider, consent, cost, and delivery behaviour are selected. Never expose internal operational details in customer notifications.

---

## 9. Analytics and intelligence plan

### Release 1 — Rules-based operational intelligence
- Expected completion from configured stage durations and current queue.
- Due-date risk from remaining work, capacity, and available material.
- Basic bottleneck identification from queue length and stage wait time.
- Workload/capacity summaries.
These are transparent calculations, not machine learning.

### Release 2 — Predictive models (after sufficient data)
- Order completion-time regression.
- Delay-risk classification.
- Stage duration estimates by garment/service and complexity.
- Optional worker/machine workload recommendations, with fairness and skill constraints.

Model features must use data available at prediction time to avoid leakage. Evaluation should use chronological train/validation/test splits and appropriate metrics (for example MAE/RMSE for duration and precision/recall/F1/ROC-AUC for risk classification). Show model version, evaluation period, sample size, and limitations.

### Release 3 — Scheduling optimisation
- Allocate tasks subject to skill, availability, machine compatibility, due dates, precedence, and working hours.
- Produce recommendations and trade-offs.
- Require supervisor approval; log accepted, edited, and rejected recommendations.

### Predictive maintenance
Defer until machine usage, downtime, faults, and maintenance events are recorded consistently. With sparse or synthetic data, present a maintenance log and threshold-based reminders instead of claiming predictive failure detection.

---

## 10. Non-functional requirements

- Security: hashed passwords, secure session/token handling, server-side authorisation, rate limiting, safe upload validation, secret management, TLS in deployment.
- Privacy: least-privilege access, customer data isolation, data minimisation, consent for communication, retention policy.
- Integrity: database constraints, transactions for order/payment/stock updates, idempotency for repeated requests.
- Auditability: traceable changes for orders, measurements, stage transitions, stock, quality, and permissions.
- Reliability: graceful empty/error/loading states, structured logs, backups, error handling.
- Performance: server-side pagination/filtering for large lists; indexed customer/order/stage/date fields.
- Accessibility: semantic HTML, keyboard operation, form labels, validation messages, sufficient contrast when visual design is applied.
- Maintainability: modular frontend/backend, API schema/versioning, migrations, automated tests.
- Responsive support: current evergreen desktop/mobile browsers; confirm exact browser support during implementation.

---

## 11. Proposed release boundaries

### MVP — Must work end-to-end
1. Authentication and role permissions.
2. Customer records and measurements.
3. Order creation, specifications, quote, and approval.
4. Configurable production stages and complete stage history.
5. Worker assignment and task status updates.
6. Quality inspection and rework.
7. Customer mobile portal with own-order tracking and approvals.
8. In-app notifications.
9. Basic delivery closure and reports.
10. Responsive operation on desktop and phone.

### Operational enhancement
- Machine register and usage/downtime recording.
- Worker capacity and production calendar.
- Material catalogue, stock ledger, reservation, consumption.
- Delay/blocker dashboard and richer reporting.

### Intelligence enhancement
- Completion estimate and delay-risk model after adequate event history.
- Explainable resource scheduling recommendations.
- Predictive maintenance only after enough reliable machine history.

---

## 12. Acceptance criteria for the functional baseline

The project is functionally ready to move into architecture and implementation when:
- Every role has a defined page access and action permission.
- The manufacturer and customer page inventories are reviewed.
- The order lifecycle, optional stages, rework loops, and cancellation/hold behaviour are agreed.
- Customer-visible fields are separated from internal staff fields.
- The MVP scope is fixed and future enhancements are clearly labelled.
- Every MVP page has inputs, actions, validation, states, and expected outcomes documented.
- Responsive requirements are accepted for the operations app and customer portal.

---

## 13. Decisions still to confirm with the business/guide

These are policy/configuration decisions, not blockers to the page map:
1. Is the target business a single tailoring shop, a garment production unit, or both? The current scope supports both through configurable services/workflows.
2. Can customers place confirmed orders directly, or only submit requests for staff approval? Proposed default: customer request → staff review/quote → customer approval → confirmed.
3. Which authentication channel is feasible: password, OTP, or both? Proposed default: staff password; customer verified phone/email with the simplest reliable provider.
4. Is payment online in scope, or only manual payment recording? Proposed MVP: record payments; gateway integration later.
5. Which communication channel is available and approved? Proposed MVP: in-app notifications; external channels later.
6. Are branches required? Proposed MVP supports one business with branch-ready data design, but no complex multi-branch UI initially.
7. Which garment types, measurement templates, quality checklists, and stage names should be seeded for demonstration?

Until confirmed, these defaults should be treated as provisional and configurable.
