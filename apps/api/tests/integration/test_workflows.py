import uuid
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

from app.models.audit import AuditEvent
from app.models.notifications import Notification, NotificationOutbox
from app.models.orders import Order
from app.models.production import PhaseEvent, WorkflowPhase
from app.models.resources import Machine, MachineAllocation, Worker, WorkerAssignment
from tests.conftest import auth_headers, login_token


def test_end_to_end_customer_request_to_tracking_and_notifications(client, db_session):
    c1_token = login_token(client, "customer1@stitchtrack.dev", portal="customer")
    c2_token = login_token(client, "customer2@stitchtrack.dev", portal="customer")
    mgr_token = login_token(client, "manager@stitchtrack.dev", portal="staff")
    sup_token = login_token(client, "supervisor@stitchtrack.dev", portal="staff")

    # 1. Customer browses active offerings (no price fields present)
    offerings_resp = client.get("/api/v1/offerings")
    assert offerings_resp.status_code == 200
    offerings = offerings_resp.json()
    assert len(offerings) >= 1
    assert "price" not in str(offerings[0]).lower()
    target_offering = offerings[0]

    # Build required specs for the chosen offering
    specs = [
        {"spec_key": f["field_key"], "spec_label": f["label"], "spec_value": "Poplin / Standard"}
        for f in target_offering["required_fields"]
        if f["is_required"]
    ]

    # 2. Customer submits order request
    req_resp = client.post(
        "/api/v1/customer/requests",
        headers=auth_headers(c1_token),
        json={
            "offering_id": target_offering["id"],
            "quantity": 50,
            "requested_completion_date": (date.today() + timedelta(days=7)).isoformat(),
            "customer_name": "Neha Verma",
            "customer_phone": "+91-99001-22334",
            "customer_email": "customer1@stitchtrack.dev",
            "additional_instructions": "Deliver neatly folded.",
            "specifications": specs,
        },
    )
    assert req_resp.status_code == 200, req_resp.text
    req_data = req_resp.json()
    req_id = req_data["id"]
    assert req_data["status"] == "submitted"

    # 3. Customer CANNOT confirm their own request
    cust_confirm_resp = client.post(
        f"/api/v1/manufacturer/requests/{req_id}/confirm",
        headers=auth_headers(c1_token),
        json={},
    )
    assert cust_confirm_resp.status_code == 403

    # 4. Manufacturer reviews and confirms request
    review_resp = client.post(
        f"/api/v1/manufacturer/requests/{req_id}/review",
        headers=auth_headers(mgr_token),
        json={"internal_review_notes": "Spoke with customer over phone"},
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["status"] == "under_review"

    confirm_resp = client.post(
        f"/api/v1/manufacturer/requests/{req_id}/confirm",
        headers=auth_headers(mgr_token),
        json={"internal_review_notes": "Agreed outside StitchTrack; proceed."},
    )
    assert confirm_resp.status_code == 200, confirm_resp.text
    confirmed = confirm_resp.json()
    assert confirmed["status"] == "confirmed"
    order_id = confirmed["confirmed_order_id"]
    order_uuid = uuid.UUID(order_id)
    assert order_id is not None

    # 5. Customer registers a push subscription
    sub_resp = client.post(
        "/api/v1/notifications/subscriptions",
        headers=auth_headers(c1_token),
        json={
            "endpoint": "https://push.example.local/sub/customer1-device",
            "keys": {"p256dh": "BEl62iUYgUivxIkv69yViEuiBIa-Ib9-SkvMeAtA3LFgDzkrxZJjSgSnfckjBJuBkr3qBUYIHBQFLXYp5Nksh8U", "auth": "tBHItJI5svbpez7KI4CCXg"},
            "user_agent": "PytestBrowser",
        },
    )
    assert sub_resp.status_code == 200

    # 6. Manufacturer transitions order through permitted phases;
    # simulate push delivery FAILURE and prove phase update STILL commits!
    planning_phase = db_session.query(WorkflowPhase).filter(WorkflowPhase.code == "production_planning").first()
    with patch("app.notifications.sender.send_web_push", return_value=("failed", 500, "Simulated push gateway outage")):
        phase_resp = client.post(
            f"/api/v1/production/orders/{order_id}/phase",
            headers=auth_headers(sup_token),
            json={"to_phase_id": str(planning_phase.id), "reason": "Begin planning"},
        )
    assert phase_resp.status_code == 200, phase_resp.text
    assert phase_resp.json()["to_phase_name"] == "Production Planning"

    # Verify auditable PhaseEvent + AuditEvent + Notification + NotificationOutbox created
    assert db_session.query(PhaseEvent).filter(PhaseEvent.order_id == order_uuid).count() >= 2
    assert db_session.query(AuditEvent).filter(AuditEvent.entity_id == order_id, AuditEvent.action == "phase_transitioned").count() == 1
    notif = db_session.query(Notification).filter(Notification.order_id == order_uuid).first()
    assert notif is not None
    assert "Production Planning" in notif.body
    outbox = db_session.query(NotificationOutbox).filter(NotificationOutbox.notification_id == notif.id).first()
    assert outbox is not None

    # 7. Customer 1 accesses their own tracking page; Customer 2 CANNOT access it
    track_ok = client.get(f"/api/v1/customer/orders/{order_id}/tracking", headers=auth_headers(c1_token))
    assert track_ok.status_code == 200
    t_body = track_ok.json()
    assert t_body["current_phase_name"] == "Production Planning"
    # Verify customer-safe projection never leaks worker names or internal notes
    assert "internal_notes" not in t_body
    assert "assigned_worker" not in str(t_body)

    track_forbidden = client.get(f"/api/v1/customer/orders/{order_id}/tracking", headers=auth_headers(c2_token))
    assert track_forbidden.status_code == 403


def test_resource_conflicts_and_optimisation_approval_rejection(client, db_session):
    owner_token = login_token(client, "owner@stitchtrack.dev", portal="staff")
    sup_token = login_token(client, "supervisor@stitchtrack.dev", portal="staff")

    orders = db_session.query(Order).all()
    order_st1001 = next(o for o in orders if o.order_reference == "ST-1001")
    order_st1002 = next(o for o in orders if o.order_reference == "ST-1002")

    # Machine conflict check: allocate cutting machine to ST-1002 cutting task, then attempt overlapping allocation
    st1002_tasks = client.get(f"/api/v1/production/tasks?order_id={order_st1002.id}", headers=auth_headers(sup_token)).json()
    cutting_task_2 = next(t for t in st1002_tasks if t["task_type"] == "cutting")
    stitch_task_2 = next(t for t in st1002_tasks if t["task_type"] == "stitching")

    cutting_machine = db_session.query(Machine).filter(Machine.machine_type == "cutting_machine").first()
    sewing_machine = db_session.query(Machine).filter(Machine.machine_type == "sewing_machine", Machine.availability_status == "available").first()
    cutter_worker = db_session.query(Worker).filter(Worker.staff_code == "WRK-01").first()

    start_dt = datetime.now(timezone.utc) + timedelta(hours=1)
    end_dt = start_dt + timedelta(hours=2)

    # Incompatible machine type rejected
    bad_mach_resp = client.post(
        "/api/v1/machines/allocations",
        headers=auth_headers(sup_token),
        json={
            "task_id": cutting_task_2["id"],
            "machine_id": str(sewing_machine.id),
            "planned_start_at": start_dt.isoformat(),
            "planned_end_at": end_dt.isoformat(),
        },
    )
    assert bad_mach_resp.status_code == 422

    # Valid cutting machine allocation succeeds
    ok_mach_resp = client.post(
        "/api/v1/machines/allocations",
        headers=auth_headers(sup_token),
        json={
            "task_id": cutting_task_2["id"],
            "machine_id": str(cutting_machine.id),
            "planned_start_at": start_dt.isoformat(),
            "planned_end_at": end_dt.isoformat(),
        },
    )
    assert ok_mach_resp.status_code == 200

    # Overlapping allocation on same machine for another task fails with 409 Conflict
    st1001_tasks = client.get(f"/api/v1/production/tasks?order_id={order_st1001.id}", headers=auth_headers(sup_token)).json()
    cutting_task_1 = next(t for t in st1001_tasks if t["task_type"] == "cutting")
    overlap_mach_resp = client.post(
        "/api/v1/machines/allocations",
        headers=auth_headers(sup_token),
        json={
            "task_id": cutting_task_1["id"],
            "machine_id": str(cutting_machine.id),
            "planned_start_at": start_dt.isoformat(),
            "planned_end_at": end_dt.isoformat(),
        },
    )
    assert overlap_mach_resp.status_code == 409

    # Worker assignment capacity / overlap check
    ok_worker_resp = client.post(
        "/api/v1/workers/assignments",
        headers=auth_headers(sup_token),
        json={
            "task_id": cutting_task_2["id"],
            "worker_id": str(cutter_worker.id),
            "planned_start_at": start_dt.isoformat(),
            "planned_end_at": end_dt.isoformat(),
        },
    )
    assert ok_worker_resp.status_code == 200

    overlap_worker_resp = client.post(
        "/api/v1/workers/assignments",
        headers=auth_headers(sup_token),
        json={
            "task_id": cutting_task_1["id"],
            "worker_id": str(cutter_worker.id),
            "planned_start_at": start_dt.isoformat(),
            "planned_end_at": end_dt.isoformat(),
        },
    )
    assert overlap_worker_resp.status_code == 409

    # Generate schedule recommendation for ST-1002
    rec_resp = client.post(
        "/api/v1/optimisation/recommendations",
        headers=auth_headers(sup_token),
        json={"order_ids": [str(order_st1002.id)], "include_alternatives": True},
    )
    assert rec_resp.status_code == 200, rec_resp.text
    rec1 = rec_resp.json()
    assert rec1["status"] == "pending_review"
    assert len(rec1["assignments"]) >= 1

    # Reject recommendation -> live assignments for stitch_task_2 remain untouched
    stitch_task_uuid = uuid.UUID(stitch_task_2["id"])
    before_allocs = db_session.query(MachineAllocation).filter(MachineAllocation.task_id == stitch_task_uuid).count()
    rej_resp = client.post(
        f"/api/v1/optimisation/recommendations/{rec1['id']}/reject",
        headers=auth_headers(owner_token),
        json={"decision_reason": "Need manual shift adjustment first"},
    )
    assert rej_resp.status_code == 200
    assert rej_resp.json()["status"] == "rejected"
    assert db_session.query(MachineAllocation).filter(MachineAllocation.task_id == stitch_task_uuid).count() == before_allocs

    # Generate new recommendation and APPROVE -> updates live assignments & order estimate
    rec_resp2 = client.post(
        "/api/v1/optimisation/recommendations",
        headers=auth_headers(sup_token),
        json={"order_ids": [str(order_st1002.id)], "include_alternatives": True},
    )
    rec2 = rec_resp2.json()
    app_resp = client.post(
        f"/api/v1/optimisation/recommendations/{rec2['id']}/approve",
        headers=auth_headers(owner_token),
        json={"decision_reason": "Schedule meets target date", "edits": []},
    )
    assert app_resp.status_code == 200, app_resp.text
    assert app_resp.json()["status"] == "approved"

    db_session.refresh(order_st1002)
    assert order_st1002.approved_schedule_plan_id is not None
    assert order_st1002.estimate_source == "approved_schedule"
    assert db_session.query(WorkerAssignment).filter(WorkerAssignment.task_id == stitch_task_uuid, WorkerAssignment.status == "assigned").count() == 1
