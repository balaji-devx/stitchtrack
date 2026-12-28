# StitchTrack Production Scheduling Optimisation Documentation

## 1. Engine
Implemented with **Google OR-Tools CP-SAT** in `apps/api/app/optimisation/solver.py`.

## 2. Constraints Enforced
1. **Worker Skill Compatibility:** Each task may only be assigned to an active, available worker holding `required_skill_code`.
2. **Machine Capability Compatibility:** Tasks requiring a machine may only be assigned to an active machine (not `unavailable` or `maintenance`) matching `required_machine_type` or holding the matching capability code.
3. **No Overlapping Machine Allocations:** `AddNoOverlap` over proposed task intervals plus existing active `MachineAllocation` and `MachineDowntime` windows.
4. **Worker Capacity & Unavailability:** `AddNoOverlap` (or `AddCumulative` when `max_concurrent_tasks > 1`) over proposed intervals plus existing `WorkerAssignment` and `WorkerAvailability` unavailable windows.
5. **Working Calendar:** Planning time is mapped onto the manufacturer's configured `working_days_json`, `work_start_hour`, and `work_end_hour` in `APP_TIMEZONE` (`Asia/Kolkata`).
6. **Phase Precedence:** Tasks within each order execute in ascending `sequence_order`.

## 3. Objective Function
Minimises a weighted sum of:
- Deadline tardiness (`100 * sum(tardiness_minutes)` per order)
- Overall makespan (`5 * makespan_minutes`)
- Total task completion times (`sum(task_end_minutes)`)

## 4. Feasibility & Human Approval
- If no compatible worker or machine exists, or if constraints cannot be satisfied, the solver reports `INFEASIBLE` with an explicit diagnostic reason.
- If a schedule is feasible on resources but misses a requested deadline, `is_deadline_feasible` is `False` and `infeasibility_reason` identifies the late order(s) and working-hour shortfall.
- Alternative schedules (such as +2h extended shift or strict earliest-deadline priority) are generated for comparison.
- **No automatic reassignment:** Recommendations enter `pending_review` and only update live `WorkerAssignment`, `MachineAllocation`, and `Order.estimated_completion_at` after an authorised Manager, Supervisor, or Owner explicitly approves (with optional audited manual edits).
