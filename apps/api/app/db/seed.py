"""Controlled development-only seed data for StitchTrack.

Creates representative staff, workers, machines, offerings, configurable workflow phases,
example customers, order requests, confirmed orders, and explicitly tagged synthetic
demonstration historical time records.
"""

from datetime import timedelta
import random

from sqlalchemy.orm import Session

from app.core.timezone import utc_now
from app.db.session import SessionLocal
from app.models.auth import Customer, Manufacturer, Role, User, UserRole
from app.models.offerings import CompanyOffering, OfferingOption, RequiredOrderField
from app.models.optimisation import MLModelVersion
from app.models.orders import Order, OrderRequest, OrderSpecification
from app.models.production import (
    AllowedPhaseTransition,
    PhaseEvent,
    ProductionTask,
    ProductionTimeRecord,
    ProductionWorkflow,
    WorkflowPhase,
)
from app.models.resources import (
    Machine,
    MachineAllocation,
    MachineCapability,
    Worker,
    WorkerAssignment,
    WorkerSkill,
)
from app.security.password import hash_password
from app.services.estimate_service import compute_order_baseline_estimate, recalculate_order_estimated_completion


DEV_PASSWORD = "StitchTrack!Dev2026"


def ensure_roles_and_workflow(db: Session) -> tuple[Manufacturer, ProductionWorkflow]:
    """Ensure base roles, manufacturer, and default workflow exist (idempotent)."""
    role_defs = [
        ("owner_admin", "Owner / Administrator", "Full manufacturer workspace and administration"),
        ("manager", "Manager", "Business-wide operations, request confirmation, and schedule approval"),
        ("supervisor", "Production Supervisor", "Production board, worker/machine assignments, and scheduling"),
        ("worker", "Worker / Operator", "Assigned tasks and permitted progress updates"),
        ("customer", "Customer", "Browse offerings, submit requests, and track own orders"),
    ]
    for code, name, desc in role_defs:
        if not db.query(Role).filter(Role.code == code).first():
            db.add(Role(code=code, name=name, description=desc))
    db.flush()

    manufacturer = db.query(Manufacturer).filter(Manufacturer.is_active.is_(True)).first()
    if not manufacturer:
        manufacturer = Manufacturer(
            name="Atelier Loom & Stitch",
            phone="+91-80-4000-1122",
            email="orders@atelierloom.dev",
            address="Plot 42, Peenya Industrial Area, Bengaluru 560058",
            timezone="Asia/Kolkata",
            working_days_json=[0, 1, 2, 3, 4, 5],
            work_start_hour=9,
            work_end_hour=18,
            is_active=True,
        )
        db.add(manufacturer)
        db.flush()

    workflow = (
        db.query(ProductionWorkflow)
        .filter(ProductionWorkflow.manufacturer_id == manufacturer.id, ProductionWorkflow.is_default.is_(True))
        .first()
    )
    if not workflow:
        workflow = ProductionWorkflow(
            manufacturer_id=manufacturer.id,
            name="Standard Garment Production Workflow",
            description="Configurable 9-stage garment manufacturing pipeline with optional material prep and repeatable rework.",
            is_default=True,
            is_active=True,
        )
        db.add(workflow)
        db.flush()

        phase_specs = [
            ("order_confirmed", "Order Confirmed", "Order Confirmed", 1, True, False, False, False, 1.0, False, None, None),
            ("production_planning", "Production Planning", "Production Planning", 2, True, False, False, False, 2.0, False, None, "planning"),
            ("material_preparation", "Material Preparation", "Material Preparation", 3, True, True, False, False, 3.5, False, None, "cutting"),
            ("cutting", "Cutting", "Cutting", 4, True, False, False, False, 5.0, True, "cutting_machine", "cutting"),
            ("stitching", "Stitching", "Stitching", 5, True, False, False, False, 10.0, True, "sewing_machine", "stitching"),
            ("finishing", "Finishing", "Finishing", 6, True, False, False, False, 4.0, True, "finishing_press", "finishing"),
            ("quality_inspection", "Quality Inspection", "Quality Inspection", 7, True, False, False, False, 2.5, False, None, "quality_check"),
            ("alteration_rework", "Alteration / Rework", "Alteration / Rework", 8, True, True, True, False, 4.0, True, "sewing_machine", "stitching"),
            ("final_completion", "Final Completion", "Completed", 9, True, False, False, True, 1.0, False, None, None),
        ]
        phases_by_code: dict[str, WorkflowPhase] = {}
        for (
            code,
            name,
            c_label,
            seq,
            vis,
            opt,
            rep,
            term,
            hrs,
            req_m,
            m_type,
            skill,
        ) in phase_specs:
            p = WorkflowPhase(
                workflow_id=workflow.id,
                code=code,
                name=name,
                customer_label=c_label,
                sequence_order=seq,
                is_customer_visible=vis,
                is_optional=opt,
                is_repeatable=rep,
                is_terminal=term,
                expected_baseline_hours=hrs,
                requires_machine=req_m,
                required_machine_type=m_type,
                required_skill_code=skill,
                is_active=True,
            )
            db.add(p)
            db.flush()
            phases_by_code[code] = p

        transitions = [
            ("order_confirmed", "production_planning"),
            ("production_planning", "material_preparation"),
            ("production_planning", "cutting"),
            ("material_preparation", "cutting"),
            ("cutting", "stitching"),
            ("stitching", "finishing"),
            ("finishing", "quality_inspection"),
            ("quality_inspection", "final_completion"),
            ("quality_inspection", "alteration_rework"),
            ("alteration_rework", "quality_inspection"),
            ("alteration_rework", "stitching"),
            ("alteration_rework", "finishing"),
            ("alteration_rework", "final_completion"),
        ]
        for f_code, t_code in transitions:
            db.add(
                AllowedPhaseTransition(
                    workflow_id=workflow.id,
                    from_phase_id=phases_by_code[f_code].id,
                    to_phase_id=phases_by_code[t_code].id,
                )
            )
    db.flush()
    return manufacturer, workflow


def seed_development_data(db: Session) -> None:
    manufacturer, workflow = ensure_roles_and_workflow(db)
    phases = {
        p.code: p
        for p in db.query(WorkflowPhase).filter(WorkflowPhase.workflow_id == workflow.id).all()
    }

    # Skip full re-seed if demo owner already exists
    if db.query(User).filter(User.email == "owner@stitchtrack.dev").first():
        return

    roles = {r.code: r for r in db.query(Role).all()}
    pw_hash = hash_password(DEV_PASSWORD)

    def _create_user(email: str, full_name: str, phone: str, subject_type: str, role_code: str) -> User:
        u = User(
            email=email,
            full_name=full_name,
            phone=phone,
            password_hash=pw_hash,
            subject_type=subject_type,
            is_active=True,
            manufacturer_id=manufacturer.id if subject_type == "staff" else None,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role_id=roles[role_code].id))
        return u

    owner_user = _create_user("owner@stitchtrack.dev", "Aarav Mehta", "+91-98450-10001", "staff", "owner_admin")
    _manager_user = _create_user("manager@stitchtrack.dev", "Priya Nair", "+91-98450-10002", "staff", "manager")
    supervisor_user = _create_user("supervisor@stitchtrack.dev", "Karthik Rao", "+91-98450-10003", "staff", "supervisor")

    worker_defs = [
        ("worker1@stitchtrack.dev", "Ramesh Kumar", "WRK-01", "Master Cutter", [("cutting", "Pattern & Fabric Cutting", "master"), ("planning", "Production Planning", "senior")]),
        ("worker2@stitchtrack.dev", "Lakshmi Devi", "WRK-02", "Senior Tailor", [("stitching", "Industrial Stitching", "senior"), ("finishing", "Garment Finishing", "intermediate")]),
        ("worker3@stitchtrack.dev", "Suresh Babu", "WRK-03", "Stitching Operator", [("stitching", "Industrial Stitching", "intermediate"), ("cutting", "Pattern & Fabric Cutting", "junior")]),
        ("worker4@stitchtrack.dev", "Anitha Sharma", "WRK-04", "Finishing & QC Specialist", [("finishing", "Garment Finishing", "senior"), ("quality_check", "Quality Inspection", "master"), ("planning", "Production Planning", "intermediate")]),
    ]
    workers_list: list[Worker] = []
    for email, name, code, title, skills in worker_defs:
        wu = _create_user(email, name, "+91-98450-10010", "staff", "worker")
        w = Worker(
            user_id=wu.id,
            staff_code=code,
            full_name=name,
            role_title=title,
            working_hours_per_day=8.0,
            shift_start="09:00",
            shift_end="18:00",
            max_concurrent_tasks=1,
            availability_status="available",
            is_active=True,
        )
        db.add(w)
        db.flush()
        for sk_code, sk_name, sk_level in skills:
            db.add(WorkerSkill(worker_id=w.id, skill_code=sk_code, skill_name=sk_name, skill_level=sk_level))
        workers_list.append(w)

    # Machines
    machine_defs = [
        ("MCH-CUT-01", "Eastman Straight-Knife Cutter #1", "cutting_machine", "Bay A - Cutting", [("cutting_machine", "Heavy & Light Fabric Cutting")]),
        ("MCH-SEW-01", "Juki DDL-8700 Lockstitch #1", "sewing_machine", "Line 1 - Stitching", [("sewing_machine", "Single-Needle Lockstitch")]),
        ("MCH-SEW-02", "Brother S-7250A Lockstitch #2", "sewing_machine", "Line 1 - Stitching", [("sewing_machine", "High-Speed Lockstitch")]),
        ("MCH-SEW-03", "Pegasus EX5214 Overlock #3", "sewing_machine", "Line 2 - Stitching", [("sewing_machine", "4-Thread Overlock")]),
        ("MCH-FIN-01", "Veit Steam Press Station #1", "finishing_press", "Bay C - Finishing", [("finishing_press", "Steam Ironing & Pressing")]),
    ]
    machines_list: list[Machine] = []
    for m_code, m_name, m_type, loc, caps in machine_defs:
        m = Machine(
            machine_code=m_code,
            name=m_name,
            machine_type=m_type,
            location=loc,
            availability_status="available",
            is_active=True,
        )
        db.add(m)
        db.flush()
        for c_code, c_name in caps:
            db.add(MachineCapability(machine_id=m.id, capability_code=c_code, capability_name=c_name))
        machines_list.append(m)

    # Offerings (NO pricing fields)
    offering_defs = [
        (
            "Classic Cotton Dress Shirt",
            "shirts",
            "Tailored long-sleeve or half-sleeve woven cotton dress shirts with collar and cuff options.",
            "medium",
            "Specify fabric weight, collar style, and size breakdown. Contact us directly to discuss pricing.",
            [("collar", "Spread Collar", "spread"), ("collar", "Button-Down Collar", "button_down"), ("sleeve", "Full Sleeve", "full"), ("sleeve", "Half Sleeve", "half")],
            [("fabric_type", "Fabric Type", "select", True, ["Poplin", "Oxford", "Twill"]), ("size_breakdown", "Size Breakdown (e.g. S:20, M:40)", "text", True, None), ("collar_style", "Collar Preference", "select", True, ["Spread Collar", "Button-Down Collar"])],
        ),
        (
            "Corporate Polo Uniforms",
            "knitwear",
            "Breathable pique knit polo shirts suitable for corporate teams and hospitality uniforms.",
            "low",
            "Upload logo or reference image if embroidery placement is required.",
            [("knit", "220 GSM Pique", "220_pique"), ("knit", "240 GSM Combed Cotton", "240_combed")],
            [("color_shade", "Primary Garment Colour", "text", True, None), ("size_breakdown", "Size Breakdown", "text", True, None)],
        ),
        (
            "Tailored Chino Trousers",
            "trousers",
            "Structured twill chino trousers with reinforced waistband and bar-tack pocket stitching.",
            "high",
            "Include waist/inseam size ratio and pocket styling notes.",
            [("fit", "Slim Tapered", "slim"), ("fit", "Classic Straight", "classic")],
            [("fabric_weight", "Twill Weight (GSM)", "number", True, None), ("waist_ratio", "Waist Size Ratio", "text", True, None)],
        ),
        (
            "Embroidered Kurta Tunic Set",
            "ethnic_wear",
            "Custom ethnic kurta garments with precision neckline placket and finishing.",
            "high",
            "Provide neckline style and fabric weave details.",
            [("placket", "Mandarin Collar Placket", "mandarin"), ("placket", "Round Neck Keyhole", "round")],
            [("fabric_weave", "Fabric Weave", "text", True, None), ("size_breakdown", "Size Breakdown", "text", True, None)],
        ),
    ]
    offerings_list: list[CompanyOffering] = []
    for name, cat, desc, comp, instr, opts, req_fields in offering_defs:
        off = CompanyOffering(
            manufacturer_id=manufacturer.id,
            name=name,
            category=cat,
            description=desc,
            complexity_tier=comp,
            instructions=instr,
            is_active=True,
            default_workflow_id=workflow.id,
        )
        db.add(off)
        db.flush()
        for idx, (grp, lbl, val) in enumerate(opts):
            db.add(OfferingOption(offering_id=off.id, option_group=grp, label=lbl, value=val, sort_order=idx))
        for idx, (fk, flbl, ftype, freq, fopts) in enumerate(req_fields):
            db.add(
                RequiredOrderField(
                    offering_id=off.id,
                    field_key=fk,
                    label=flbl,
                    field_type=ftype,
                    is_required=freq,
                    options_json=fopts,
                    sort_order=idx,
                )
            )
        offerings_list.append(off)

    # Customers
    c1_user = _create_user("customer1@stitchtrack.dev", "Neha Verma", "+91-99001-22334", "customer", "customer")
    c1 = Customer(
        user_id=c1_user.id,
        full_name="Neha Verma",
        company_name="Verma Retail Boutique",
        phone="+91-99001-22334",
        email="customer1@stitchtrack.dev",
        address="Indiranagar, Bengaluru",
    )
    db.add(c1)

    c2_user = _create_user("customer2@stitchtrack.dev", "Vikramaditya Singh", "+91-99001-55667", "customer", "customer")
    c2 = Customer(
        user_id=c2_user.id,
        full_name="Vikramaditya Singh",
        company_name="Horizon Hospitality Group",
        phone="+91-99001-55667",
        email="customer2@stitchtrack.dev",
        address="MG Road, Bengaluru",
    )
    db.add(c2)
    db.flush()

    now = utc_now()
    today = now.date()

    # Order Request 1 -> Confirmed Order ST-1001 (in Stitching phase)
    req1 = OrderRequest(
        request_reference="REQ-1001",
        customer_id=c1.id,
        offering_id=offerings_list[0].id,
        quantity=120,
        requested_completion_date=today + timedelta(days=7),
        status="confirmed",
        customer_name=c1.full_name,
        customer_phone=c1.phone,
        customer_email=c1.email,
        additional_instructions="Pack individually in polybags with size stickers.",
        internal_review_notes="Discussed directly via phone; confirmed delivery timeline.",
        reviewed_by_user_id=owner_user.id,
        reviewed_at=now - timedelta(days=2),
    )
    db.add(req1)
    db.flush()
    db.add(OrderSpecification(order_request_id=req1.id, spec_key="fabric_type", spec_label="Fabric Type", spec_value="Poplin"))
    db.add(OrderSpecification(order_request_id=req1.id, spec_key="size_breakdown", spec_label="Size Breakdown", spec_value="S:30, M:50, L:40"))

    order1 = Order(
        order_reference="ST-1001",
        order_request_id=req1.id,
        customer_id=c1.id,
        offering_id=offerings_list[0].id,
        workflow_id=workflow.id,
        current_phase_id=phases["stitching"].id,
        quantity=120,
        status="active",
        requested_completion_date=req1.requested_completion_date,
        estimate_source="baseline",
        estimate_updated_at=now,
    )
    db.add(order1)
    db.flush()

    for p_code in ["order_confirmed", "production_planning", "cutting", "stitching", "finishing", "quality_inspection", "final_completion"]:
        ph = phases[p_code]
        dur, src = compute_order_baseline_estimate(
            db, garment_category=offerings_list[0].category, complexity_tier=offerings_list[0].complexity_tier, quantity=120, phase=ph
        )
        t_status = "completed" if ph.sequence_order < phases["stitching"].sequence_order else ("in_progress" if p_code == "stitching" else "pending")
        task = ProductionTask(
            order_id=order1.id,
            workflow_phase_id=ph.id,
            task_name=f"{offerings_list[0].name} — {ph.name}",
            task_type=ph.code,
            sequence_order=ph.sequence_order,
            status=t_status,
            required_machine_type=ph.required_machine_type,
            required_skill_code=ph.required_skill_code,
            planned_duration_minutes=dur,
            duration_source=src,
            actual_start_at=now - timedelta(hours=3) if t_status in {"completed", "in_progress"} else None,
            actual_end_at=now - timedelta(hours=1) if t_status == "completed" else None,
        )
        db.add(task)
        db.flush()
        if p_code == "stitching":
            db.add(
                WorkerAssignment(
                    task_id=task.id,
                    worker_id=workers_list[1].id,
                    assigned_by_user_id=supervisor_user.id,
                    planned_start_at=now,
                    planned_end_at=now + timedelta(minutes=dur),
                    status="in_progress",
                )
            )
            db.add(
                MachineAllocation(
                    task_id=task.id,
                    machine_id=machines_list[1].id,
                    allocated_by_user_id=supervisor_user.id,
                    planned_start_at=now,
                    planned_end_at=now + timedelta(minutes=dur),
                    status="in_use",
                )
            )
            machines_list[1].availability_status = "in_use"

    for idx, p_code in enumerate(["order_confirmed", "production_planning", "cutting", "stitching"]):
        prev_id = None if idx == 0 else phases[["order_confirmed", "production_planning", "cutting", "stitching"][idx - 1]].id
        db.add(
            PhaseEvent(
                order_id=order1.id,
                from_phase_id=prev_id,
                to_phase_id=phases[p_code].id,
                changed_by_user_id=supervisor_user.id,
                reason="Standard production progression",
                occurred_at=now - timedelta(hours=(4 - idx) * 6),
            )
        )
    recalculate_order_estimated_completion(db, order1)

    # Order Request 2 -> Confirmed Order ST-1002 (in Production Planning, awaiting schedule optimisation)
    req2 = OrderRequest(
        request_reference="REQ-1002",
        customer_id=c2.id,
        offering_id=offerings_list[1].id,
        quantity=80,
        requested_completion_date=today + timedelta(days=5),
        status="confirmed",
        customer_name=c2.full_name,
        customer_phone=c2.phone,
        customer_email=c2.email,
        additional_instructions="Uniform navy blue shade across all sizes.",
        internal_review_notes="Confirmed after call with hospitality procurement contact.",
        reviewed_by_user_id=owner_user.id,
        reviewed_at=now - timedelta(days=1),
    )
    db.add(req2)
    db.flush()
    order2 = Order(
        order_reference="ST-1002",
        order_request_id=req2.id,
        customer_id=c2.id,
        offering_id=offerings_list[1].id,
        workflow_id=workflow.id,
        current_phase_id=phases["production_planning"].id,
        quantity=80,
        status="active",
        requested_completion_date=req2.requested_completion_date,
        estimate_source="baseline",
        estimate_updated_at=now,
    )
    db.add(order2)
    db.flush()
    for p_code in ["order_confirmed", "production_planning", "cutting", "stitching", "finishing", "quality_inspection", "final_completion"]:
        ph = phases[p_code]
        dur, src = compute_order_baseline_estimate(
            db, garment_category=offerings_list[1].category, complexity_tier=offerings_list[1].complexity_tier, quantity=80, phase=ph
        )
        t_status = "completed" if p_code == "order_confirmed" else "pending"
        db.add(
            ProductionTask(
                order_id=order2.id,
                workflow_phase_id=ph.id,
                task_name=f"{offerings_list[1].name} — {ph.name}",
                task_type=ph.code,
                sequence_order=ph.sequence_order,
                status=t_status,
                required_machine_type=ph.required_machine_type,
                required_skill_code=ph.required_skill_code,
                planned_duration_minutes=dur,
                duration_source=src,
            )
        )
    db.add(
        PhaseEvent(
            order_id=order2.id,
            from_phase_id=None,
            to_phase_id=phases["order_confirmed"].id,
            changed_by_user_id=owner_user.id,
            reason="Order confirmed",
            occurred_at=now - timedelta(hours=12),
        )
    )
    db.add(
        PhaseEvent(
            order_id=order2.id,
            from_phase_id=phases["order_confirmed"].id,
            to_phase_id=phases["production_planning"].id,
            changed_by_user_id=supervisor_user.id,
            reason="Ready for schedule optimisation",
            occurred_at=now - timedelta(hours=6),
        )
    )
    recalculate_order_estimated_completion(db, order2)

    # Order Request 3 -> Submitted (pending review)
    req3 = OrderRequest(
        request_reference="REQ-1003",
        customer_id=c1.id,
        offering_id=offerings_list[2].id,
        quantity=60,
        requested_completion_date=today + timedelta(days=10),
        status="submitted",
        customer_name=c1.full_name,
        customer_phone=c1.phone,
        customer_email=c1.email,
        additional_instructions="Need reinforced belt loops.",
    )
    db.add(req3)
    db.flush()
    db.add(OrderSpecification(order_request_id=req3.id, spec_key="fabric_weight", spec_label="Twill Weight (GSM)", spec_value="280"))
    db.add(OrderSpecification(order_request_id=req3.id, spec_key="waist_ratio", spec_label="Waist Size Ratio", spec_value="30:15, 32:25, 34:20"))

    # Baseline ML version registration (honest cold-start marker)
    if not db.query(MLModelVersion).filter(MLModelVersion.model_version == "baseline-v1").first():
        db.add(
            MLModelVersion(
                model_version="baseline-v1",
                algorithm="DeterministicRuleBaseline",
                status="baseline",
                data_source="none",
                sample_count=0,
                feature_columns_json=["garment_category", "task_type", "complexity_tier", "quantity", "worker_skill_band"],
                limitations="Cold-start baseline estimator active until sufficient genuine production records are collected.",
            )
        )

    # Explicitly tagged SYNTHETIC demonstration records (never presented as real production history)
    rng = random.Random(42)
    categories = [("shirts", "medium"), ("knitwear", "low"), ("trousers", "high"), ("ethnic_wear", "high")]
    task_types = [
        ("cutting", "cutting_machine", 3.0),
        ("stitching", "sewing_machine", 7.5),
        ("finishing", "finishing_press", 2.5),
        ("quality_inspection", "manual_station", 1.5),
    ]
    skill_bands = [("junior", 1.2), ("intermediate", 1.0), ("senior", 0.9), ("master", 0.82)]
    for i in range(45):
        cat, comp = rng.choice(categories)
        t_type, m_type, per_unit = rng.choice(task_types)
        sk_band, sk_mult = rng.choice(skill_bands)
        qty = rng.randint(20, 200)
        comp_mult = {"low": 0.85, "medium": 1.0, "high": 1.35}[comp]
        planned = int(round((45 + qty * per_unit * comp_mult) * sk_mult))
        actual = max(25, int(round(planned * rng.uniform(0.88, 1.16))))
        db.add(
            ProductionTimeRecord(
                garment_category=cat,
                task_type=t_type,
                complexity_tier=comp,
                quantity=qty,
                machine_type=m_type,
                required_capability=m_type,
                worker_skill_band=sk_band,
                planned_duration_minutes=planned,
                actual_duration_minutes=actual,
                interruption_minutes=rng.choice([0, 0, 10, 15]),
                completion_status="completed",
                data_source="synthetic_demo",
                recorded_at=now - timedelta(days=60 - i),
            )
        )

    db.commit()


if __name__ == "__main__":
    session = SessionLocal()
    try:
        seed_development_data(session)
        print("StitchTrack development seed completed successfully.")
    finally:
        session.close()
