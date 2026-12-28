from datetime import date, datetime, timedelta, timezone
import uuid

from app.optimisation.solver import (
    SolverMachineInput,
    SolverTaskInput,
    SolverWorkerInput,
    run_schedule_optimisation,
)


def test_optimiser_respects_skills_capabilities_precedence_and_no_overlap():
    now = datetime(2026, 12, 28, 4, 0, tzinfo=timezone.utc)  # 09:30 IST
    o1 = uuid.uuid4()
    t1 = uuid.uuid4()
    t2 = uuid.uuid4()
    w_cut = uuid.uuid4()
    w_sew = uuid.uuid4()
    m_cut = uuid.uuid4()
    m_sew = uuid.uuid4()

    tasks = [
        SolverTaskInput(
            task_id=t1,
            order_id=o1,
            order_reference="ST-9001",
            task_name="Cutting",
            sequence_order=1,
            duration_minutes=120,
            estimation_source="baseline",
            required_machine_type="cutting_machine",
            required_skill_code="cutting",
            requested_completion_date=date(2026, 12, 31),
        ),
        SolverTaskInput(
            task_id=t2,
            order_id=o1,
            order_reference="ST-9001",
            task_name="Stitching",
            sequence_order=2,
            duration_minutes=180,
            estimation_source="baseline",
            required_machine_type="sewing_machine",
            required_skill_code="stitching",
            requested_completion_date=date(2026, 12, 31),
        ),
    ]
    workers = [
        SolverWorkerInput(worker_id=w_cut, full_name="Cutter", skill_codes={"cutting"}, max_concurrent_tasks=1),
        SolverWorkerInput(worker_id=w_sew, full_name="Sewer", skill_codes={"stitching"}, max_concurrent_tasks=1),
    ]
    machines = [
        SolverMachineInput(machine_id=m_cut, name="Cutter M1", machine_type="cutting_machine", capability_codes={"cutting_machine"}),
        SolverMachineInput(machine_id=m_sew, name="Sewer M1", machine_type="sewing_machine", capability_codes={"sewing_machine"}),
    ]

    result = run_schedule_optimisation(
        planning_start_utc=now,
        tasks=tasks,
        workers=workers,
        machines=machines,
        working_days=[0, 1, 2, 3, 4, 5],
        work_start_hour=9,
        work_end_hour=18,
        tz_name="Asia/Kolkata",
        include_alternatives=True,
    )
    assert result.solver_status in {"OPTIMAL", "FEASIBLE"}
    assert result.is_deadline_feasible is True
    assert len(result.assignments) == 2

    by_task = {a.task_id: a for a in result.assignments}
    assert by_task[t1].worker_id == w_cut
    assert by_task[t1].machine_id == m_cut
    assert by_task[t2].worker_id == w_sew
    assert by_task[t2].machine_id == m_sew
    # Precedence: t2 starts >= t1 ends
    assert by_task[t2].planned_start_at >= by_task[t1].planned_end_at


def test_optimiser_reports_infeasible_deadline_honestly():
    now = datetime(2026, 12, 28, 4, 0, tzinfo=timezone.utc)
    o1 = uuid.uuid4()
    t1 = uuid.uuid4()
    w1 = uuid.uuid4()
    m1 = uuid.uuid4()

    tasks = [
        SolverTaskInput(
            task_id=t1,
            order_id=o1,
            order_reference="ST-TIGHT",
            task_name="Heavy Stitching",
            sequence_order=1,
            duration_minutes=1500,  # 25 working hours > 1 day
            estimation_source="baseline",
            required_machine_type="sewing_machine",
            required_skill_code="stitching",
            requested_completion_date=date(2026, 12, 28),
        )
    ]
    workers = [SolverWorkerInput(worker_id=w1, full_name="W1", skill_codes={"stitching"}, max_concurrent_tasks=1)]
    machines = [SolverMachineInput(machine_id=m1, name="M1", machine_type="sewing_machine", capability_codes={"sewing_machine"})]

    result = run_schedule_optimisation(
        planning_start_utc=now,
        tasks=tasks,
        workers=workers,
        machines=machines,
        working_days=[0, 1, 2, 3, 4, 5],
        work_start_hour=9,
        work_end_hour=18,
        tz_name="Asia/Kolkata",
        include_alternatives=True,
    )
    assert result.is_deadline_feasible is False
    assert result.infeasibility_reason is not None
    assert "ST-TIGHT" in result.infeasibility_reason


def test_optimiser_reports_missing_compatible_machine():
    now = datetime(2026, 12, 28, 4, 0, tzinfo=timezone.utc)
    tasks = [
        SolverTaskInput(
            task_id=uuid.uuid4(),
            order_id=uuid.uuid4(),
            order_reference="ST-NOMCH",
            task_name="Cutting",
            sequence_order=1,
            duration_minutes=60,
            estimation_source="baseline",
            required_machine_type="cutting_machine",
            required_skill_code="cutting",
            requested_completion_date=date(2026, 12, 31),
        )
    ]
    workers = [SolverWorkerInput(worker_id=uuid.uuid4(), full_name="W1", skill_codes={"cutting"}, max_concurrent_tasks=1)]
    result = run_schedule_optimisation(
        planning_start_utc=now,
        tasks=tasks,
        workers=workers,
        machines=[],
        working_days=[0, 1, 2, 3, 4, 5],
        work_start_hour=9,
        work_end_hour=18,
        tz_name="Asia/Kolkata",
    )
    assert result.solver_status == "INFEASIBLE"
    assert result.is_deadline_feasible is False
    assert "cutting_machine" in (result.infeasibility_reason or "")
