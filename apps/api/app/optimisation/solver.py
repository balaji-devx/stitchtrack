from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional, Tuple
import uuid

from ortools.sat.python import cp_model

from app.core.timezone import ensure_utc, get_business_tz
from app.services.estimate_service import add_working_minutes


@dataclass
class SolverTaskInput:
    task_id: uuid.UUID
    order_id: uuid.UUID
    order_reference: str
    task_name: str
    sequence_order: int
    duration_minutes: int
    estimation_source: str
    required_machine_type: Optional[str]
    required_skill_code: Optional[str]
    requested_completion_date: date


@dataclass
class SolverWorkerInput:
    worker_id: uuid.UUID
    full_name: str
    skill_codes: set[str]
    max_concurrent_tasks: int
    blocked_intervals_utc: List[Tuple[datetime, datetime]] = field(default_factory=list)


@dataclass
class SolverMachineInput:
    machine_id: uuid.UUID
    name: str
    machine_type: str
    capability_codes: set[str]
    blocked_intervals_utc: List[Tuple[datetime, datetime]] = field(default_factory=list)


@dataclass
class SolverAssignmentResult:
    order_id: uuid.UUID
    task_id: uuid.UUID
    worker_id: Optional[uuid.UUID]
    machine_id: Optional[uuid.UUID]
    planned_start_at: datetime
    planned_end_at: datetime
    duration_minutes: int
    estimation_source: str


@dataclass
class SolverOutput:
    solver_status: str
    is_deadline_feasible: bool
    infeasibility_reason: Optional[str]
    estimated_completion_at: Optional[datetime]
    makespan_minutes: int
    objective_value: float
    assignments: List[SolverAssignmentResult]
    alternatives: List[Dict[str, Any]]


def align_to_next_working_minute(
    dt_utc: datetime,
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
) -> datetime:
    return add_working_minutes(dt_utc, 0, working_days, work_start_hour, work_end_hour, tz_name)


def working_minutes_between(
    start_utc: datetime,
    target_utc: datetime,
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
) -> int:
    """Count working minutes between start_utc and target_utc along the business calendar."""
    s = ensure_utc(start_utc)
    t = ensure_utc(target_utc)
    if t <= s:
        return 0

    tz = get_business_tz(tz_name)
    cur = s.astimezone(tz)
    end_local = t.astimezone(tz)
    valid_days = set(working_days or [0, 1, 2, 3, 4, 5])
    total = 0
    safety = 0
    while cur < end_local and safety < 365:
        safety += 1
        if cur.weekday() not in valid_days:
            cur = (cur + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
            continue
        day_start = cur.replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
        day_end = cur.replace(hour=work_end_hour, minute=0, second=0, microsecond=0)
        if cur < day_start:
            cur = day_start
        if cur >= day_end:
            cur = (cur + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
            continue
        seg_end = min(end_local, day_end)
        if seg_end > cur:
            total += int((seg_end - cur).total_seconds() // 60)
        cur = (cur + timedelta(days=1)).replace(hour=work_start_hour, minute=0, second=0, microsecond=0)
    return total


def deadline_date_to_working_minutes(
    horizon_start_utc: datetime,
    deadline_date: date,
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
) -> int:
    tz = get_business_tz(tz_name)
    deadline_local = datetime.combine(deadline_date, time(hour=work_end_hour, minute=0), tzinfo=tz)
    return working_minutes_between(
        horizon_start_utc,
        ensure_utc(deadline_local),
        working_days,
        work_start_hour,
        work_end_hour,
        tz_name,
    )


def _solve_core(
    *,
    horizon_start_utc: datetime,
    tasks: List[SolverTaskInput],
    workers: List[SolverWorkerInput],
    machines: List[SolverMachineInput],
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
    prioritize_tightest_deadline: bool = False,
) -> SolverOutput:
    if not tasks:
        return SolverOutput(
            solver_status="FEASIBLE",
            is_deadline_feasible=True,
            infeasibility_reason=None,
            estimated_completion_at=horizon_start_utc,
            makespan_minutes=0,
            objective_value=0.0,
            assignments=[],
            alternatives=[],
        )

    # Pre-validate resource compatibility before building CP-SAT model
    task_compatible_workers: Dict[uuid.UUID, List[SolverWorkerInput]] = {}
    task_compatible_machines: Dict[uuid.UUID, List[SolverMachineInput]] = {}

    for t in tasks:
        comp_w = [
            w for w in workers
            if (not t.required_skill_code) or (t.required_skill_code in w.skill_codes)
        ]
        if not comp_w:
            return SolverOutput(
                solver_status="INFEASIBLE",
                is_deadline_feasible=False,
                infeasibility_reason=(
                    f"No active available worker holds required skill '{t.required_skill_code}' "
                    f"for task '{t.task_name}' (Order {t.order_reference})."
                ),
                estimated_completion_at=None,
                makespan_minutes=0,
                objective_value=0.0,
                assignments=[],
                alternatives=[],
            )
        task_compatible_workers[t.task_id] = comp_w

        if t.required_machine_type:
            comp_m = [
                m for m in machines
                if m.machine_type == t.required_machine_type or t.required_machine_type in m.capability_codes
            ]
            if not comp_m:
                return SolverOutput(
                    solver_status="INFEASIBLE",
                    is_deadline_feasible=False,
                    infeasibility_reason=(
                        f"No active available machine supports '{t.required_machine_type}' "
                        f"for task '{t.task_name}' (Order {t.order_reference})."
                    ),
                    estimated_completion_at=None,
                    makespan_minutes=0,
                    objective_value=0.0,
                    assignments=[],
                    alternatives=[],
                )
            task_compatible_machines[t.task_id] = comp_m
        else:
            task_compatible_machines[t.task_id] = []

    model = cp_model.CpModel()
    total_duration = sum(max(15, t.duration_minutes) for t in tasks)
    # Include generous buffer for blocked intervals and resource contention
    horizon_wm = max(total_duration * 4, 24000)

    start_vars: Dict[uuid.UUID, cp_model.IntVar] = {}
    end_vars: Dict[uuid.UUID, cp_model.IntVar] = {}
    worker_choice_vars: Dict[Tuple[uuid.UUID, uuid.UUID], cp_model.IntVar] = {}
    machine_choice_vars: Dict[Tuple[uuid.UUID, uuid.UUID], cp_model.IntVar] = {}

    worker_intervals: Dict[uuid.UUID, List[cp_model.IntervalVar]] = {w.worker_id: [] for w in workers}
    worker_demands: Dict[uuid.UUID, List[int]] = {w.worker_id: [] for w in workers}
    machine_intervals: Dict[uuid.UUID, List[cp_model.IntervalVar]] = {m.machine_id: [] for m in machines}

    # Add existing blocked intervals on working-minute axis
    for w in workers:
        for b_start, b_end in w.blocked_intervals_utc:
            s_wm = working_minutes_between(horizon_start_utc, b_start, working_days, work_start_hour, work_end_hour, tz_name)
            e_wm = working_minutes_between(horizon_start_utc, b_end, working_days, work_start_hour, work_end_hour, tz_name)
            if e_wm > s_wm and s_wm < horizon_wm:
                dur = min(e_wm - s_wm, horizon_wm - s_wm)
                iv = model.NewFixedSizeIntervalVar(s_wm, dur, f"w_block_{w.worker_id}_{s_wm}")
                worker_intervals[w.worker_id].append(iv)
                worker_demands[w.worker_id].append(w.max_concurrent_tasks)

    for m in machines:
        for b_start, b_end in m.blocked_intervals_utc:
            s_wm = working_minutes_between(horizon_start_utc, b_start, working_days, work_start_hour, work_end_hour, tz_name)
            e_wm = working_minutes_between(horizon_start_utc, b_end, working_days, work_start_hour, work_end_hour, tz_name)
            if e_wm > s_wm and s_wm < horizon_wm:
                dur = min(e_wm - s_wm, horizon_wm - s_wm)
                iv = model.NewFixedSizeIntervalVar(s_wm, dur, f"m_block_{m.machine_id}_{s_wm}")
                machine_intervals[m.machine_id].append(iv)

    for t in tasks:
        dur = max(15, t.duration_minutes)
        s_var = model.NewIntVar(0, horizon_wm, f"s_{t.task_id}")
        e_var = model.NewIntVar(0, horizon_wm, f"e_{t.task_id}")
        model.Add(e_var == s_var + dur)
        start_vars[t.task_id] = s_var
        end_vars[t.task_id] = e_var

        # Worker selection
        w_presences = []
        for w in task_compatible_workers[t.task_id]:
            pres = model.NewBoolVar(f"tw_{t.task_id}_{w.worker_id}")
            opt_iv = model.NewOptionalIntervalVar(s_var, dur, e_var, pres, f"iv_tw_{t.task_id}_{w.worker_id}")
            worker_intervals[w.worker_id].append(opt_iv)
            worker_demands[w.worker_id].append(1)
            worker_choice_vars[(t.task_id, w.worker_id)] = pres
            w_presences.append(pres)
        model.AddExactlyOne(w_presences)

        # Machine selection if required
        comp_machines = task_compatible_machines[t.task_id]
        if comp_machines:
            m_presences = []
            for m in comp_machines:
                pres = model.NewBoolVar(f"tm_{t.task_id}_{m.machine_id}")
                opt_iv = model.NewOptionalIntervalVar(s_var, dur, e_var, pres, f"iv_tm_{t.task_id}_{m.machine_id}")
                machine_intervals[m.machine_id].append(opt_iv)
                machine_choice_vars[(t.task_id, m.machine_id)] = pres
                m_presences.append(pres)
            model.AddExactlyOne(m_presences)

    # Worker capacity & no-overlap
    for w in workers:
        ivs = worker_intervals[w.worker_id]
        if not ivs:
            continue
        if w.max_concurrent_tasks <= 1:
            model.AddNoOverlap(ivs)
        else:
            model.AddCumulative(ivs, worker_demands[w.worker_id], w.max_concurrent_tasks)

    # Machine no-overlap
    for m in machines:
        ivs = machine_intervals[m.machine_id]
        if ivs:
            model.AddNoOverlap(ivs)

    # Task precedence within each order
    tasks_by_order: Dict[uuid.UUID, List[SolverTaskInput]] = {}
    for t in tasks:
        tasks_by_order.setdefault(t.order_id, []).append(t)
    for oid, o_tasks in tasks_by_order.items():
        ordered = sorted(o_tasks, key=lambda x: x.sequence_order)
        for idx in range(len(ordered) - 1):
            model.Add(end_vars[ordered[idx].task_id] <= start_vars[ordered[idx + 1].task_id])

    # Deadline tardiness + makespan objective
    makespan = model.NewIntVar(0, horizon_wm, "makespan")
    model.AddMaxEquality(makespan, list(end_vars.values()))

    order_deadlines_wm: Dict[uuid.UUID, int] = {}
    order_end_vars: Dict[uuid.UUID, cp_model.IntVar] = {}
    tardiness_terms = []

    sorted_orders = sorted(
        tasks_by_order.items(),
        key=lambda kv: kv[1][0].requested_completion_date,
    )
    for rank, (oid, o_tasks) in enumerate(sorted_orders):
        o_end = model.NewIntVar(0, horizon_wm, f"order_end_{oid}")
        model.AddMaxEquality(o_end, [end_vars[t.task_id] for t in o_tasks])
        order_end_vars[oid] = o_end
        dl_wm = deadline_date_to_working_minutes(
            horizon_start_utc,
            o_tasks[0].requested_completion_date,
            working_days,
            work_start_hour,
            work_end_hour,
            tz_name,
        )
        order_deadlines_wm[oid] = dl_wm
        tardy = model.NewIntVar(0, horizon_wm, f"tardy_{oid}")
        model.AddMaxEquality(tardy, [0, o_end - dl_wm])
        weight = (200 if (prioritize_tightest_deadline and rank == 0) else 100)
        tardiness_terms.append(weight * tardy)

    model.Minimize(sum(tardiness_terms) + 5 * makespan + sum(end_vars.values()))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 10.0
    solver.parameters.num_search_workers = 4
    status = solver.Solve(model)

    status_name = solver.StatusName(status)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return SolverOutput(
            solver_status=status_name,
            is_deadline_feasible=False,
            infeasibility_reason="No feasible schedule satisfied resource availability and precedence constraints within the planning horizon.",
            estimated_completion_at=None,
            makespan_minutes=0,
            objective_value=0.0,
            assignments=[],
            alternatives=[],
        )

    assignments: List[SolverAssignmentResult] = []
    for t in tasks:
        s_wm = solver.Value(start_vars[t.task_id])
        e_wm = solver.Value(end_vars[t.task_id])
        chosen_worker = None
        for w in task_compatible_workers[t.task_id]:
            if solver.Value(worker_choice_vars[(t.task_id, w.worker_id)]) == 1:
                chosen_worker = w.worker_id
                break
        chosen_machine = None
        for m in task_compatible_machines[t.task_id]:
            if solver.Value(machine_choice_vars[(t.task_id, m.machine_id)]) == 1:
                chosen_machine = m.machine_id
                break

        p_start = add_working_minutes(horizon_start_utc, s_wm, working_days, work_start_hour, work_end_hour, tz_name)
        p_end = add_working_minutes(horizon_start_utc, e_wm, working_days, work_start_hour, work_end_hour, tz_name)
        assignments.append(
            SolverAssignmentResult(
                order_id=t.order_id,
                task_id=t.task_id,
                worker_id=chosen_worker,
                machine_id=chosen_machine,
                planned_start_at=p_start,
                planned_end_at=p_end,
                duration_minutes=max(15, t.duration_minutes),
                estimation_source=t.estimation_source,
            )
        )

    late_orders = []
    for oid, o_end_var in order_end_vars.items():
        actual_wm = solver.Value(o_end_var)
        dl_wm = order_deadlines_wm[oid]
        if actual_wm > dl_wm:
            ref = tasks_by_order[oid][0].order_reference
            delay_hrs = round((actual_wm - dl_wm) / 60.0, 1)
            late_orders.append(f"{ref} (+{delay_hrs} working hrs past deadline)")

    is_feasible = len(late_orders) == 0
    infeasibility_reason = (
        f"Requested deadline cannot be met for: {', '.join(late_orders)} under current shift capacity and resource availability."
        if late_orders
        else None
    )
    makespan_wm = solver.Value(makespan)
    est_completion = add_working_minutes(
        horizon_start_utc, makespan_wm, working_days, work_start_hour, work_end_hour, tz_name
    )

    return SolverOutput(
        solver_status=status_name,
        is_deadline_feasible=is_feasible,
        infeasibility_reason=infeasibility_reason,
        estimated_completion_at=est_completion,
        makespan_minutes=makespan_wm,
        objective_value=float(solver.ObjectiveValue()),
        assignments=assignments,
        alternatives=[],
    )


def run_schedule_optimisation(
    *,
    planning_start_utc: datetime,
    tasks: List[SolverTaskInput],
    workers: List[SolverWorkerInput],
    machines: List[SolverMachineInput],
    working_days: list[int],
    work_start_hour: int,
    work_end_hour: int,
    tz_name: str,
    include_alternatives: bool = True,
) -> SolverOutput:
    """Run CP-SAT production schedule optimisation and optionally compute alternative options."""
    horizon_start = align_to_next_working_minute(
        planning_start_utc, working_days, work_start_hour, work_end_hour, tz_name
    )
    primary = _solve_core(
        horizon_start_utc=horizon_start,
        tasks=tasks,
        workers=workers,
        machines=machines,
        working_days=working_days,
        work_start_hour=work_start_hour,
        work_end_hour=work_end_hour,
        tz_name=tz_name,
        prioritize_tightest_deadline=False,
    )

    if include_alternatives and primary.solver_status in {"OPTIMAL", "FEASIBLE"}:
        alternatives: List[Dict[str, Any]] = []
        # Alternative 1: Extended shift (+2 working hours/day) comparison if deadline is tight or missed
        if not primary.is_deadline_feasible or len(tasks) > 0:
            ext_end = min(23, work_end_hour + 2)
            if ext_end > work_end_hour:
                alt_ext = _solve_core(
                    horizon_start_utc=horizon_start,
                    tasks=tasks,
                    workers=workers,
                    machines=machines,
                    working_days=working_days,
                    work_start_hour=work_start_hour,
                    work_end_hour=ext_end,
                    tz_name=tz_name,
                    prioritize_tightest_deadline=False,
                )
                if alt_ext.estimated_completion_at is not None:
                    alternatives.append(
                        {
                            "label": f"Extended Shift ({work_start_hour:02d}:00-{ext_end:02d}:00)",
                            "is_deadline_feasible": alt_ext.is_deadline_feasible,
                            "estimated_completion_at": alt_ext.estimated_completion_at.isoformat(),
                            "makespan_minutes": alt_ext.makespan_minutes,
                            "summary": alt_ext.infeasibility_reason or "Meets requested deadline(s) with +2h daily shift extension.",
                        }
                    )
        # Alternative 2: Earliest-deadline priority weighting when scheduling multiple orders
        if len({t.order_id for t in tasks}) > 1:
            alt_prio = _solve_core(
                horizon_start_utc=horizon_start,
                tasks=tasks,
                workers=workers,
                machines=machines,
                working_days=working_days,
                work_start_hour=work_start_hour,
                work_end_hour=work_end_hour,
                tz_name=tz_name,
                prioritize_tightest_deadline=True,
            )
            if alt_prio.estimated_completion_at is not None:
                alternatives.append(
                    {
                        "label": "Strict Earliest-Deadline Priority",
                        "is_deadline_feasible": alt_prio.is_deadline_feasible,
                        "estimated_completion_at": alt_prio.estimated_completion_at.isoformat(),
                        "makespan_minutes": alt_prio.makespan_minutes,
                        "summary": alt_prio.infeasibility_reason or "Prioritises tightest deadline order first.",
                    }
                )
        primary.alternatives = alternatives

    return primary
