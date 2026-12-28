import uuid
from app.models.auth import User
from app.models.orders import Order
from app.models.production import ProductionTask
from app.models.resources import Worker, WorkerAssignment
from tests.conftest import auth_headers, login_token


def test_rbac_blocks_unauthorized_roles(client, db_session):
    c1_token = login_token(client, "customer1@stitchtrack.dev", portal="customer")
    worker_token = login_token(client, "worker1@stitchtrack.dev", portal="staff")
    sup_token = login_token(client, "supervisor@stitchtrack.dev", portal="staff")
    mgr_token = login_token(client, "manager@stitchtrack.dev", portal="staff")
    owner_token = login_token(client, "owner@stitchtrack.dev", portal="staff")

    # Customer cannot access manufacturer endpoints
    for path in [
        "/api/v1/dashboard/overview",
        "/api/v1/manufacturer/orders",
        "/api/v1/workers",
        "/api/v1/machines",
        "/api/v1/admin/staff",
    ]:
        r = client.get(path, headers=auth_headers(c1_token))
        assert r.status_code == 403, f"Expected 403 for customer on {path}, got {r.status_code}"

    # Supervisor restrictions: NO offerings, NO customers, NO incoming requests / confirm, NO admin, NO employee add/deactivate
    for path in [
        "/api/v1/manufacturer/offerings",
        "/api/v1/manufacturer/customers",
        "/api/v1/manufacturer/requests",
        "/api/v1/workers/employees",
        "/api/v1/admin/staff",
        "/api/v1/admin/settings",
        "/api/v1/admin/audit-events",
    ]:
        r = client.get(path, headers=auth_headers(sup_token))
        assert r.status_code == 403, f"Expected 403 for supervisor on {path}, got {r.status_code}"

    # Supervisor attempting to confirm an order request gets 403
    reqs = client.get("/api/v1/manufacturer/requests", headers=auth_headers(mgr_token)).json()
    req_id = reqs[0]["id"]
    r_sup_confirm = client.post(
        f"/api/v1/manufacturer/requests/{req_id}/confirm",
        headers=auth_headers(sup_token),
        json={},
    )
    assert r_sup_confirm.status_code == 403

    # Supervisor retains machines, optimisation, production board, workers
    assert client.get("/api/v1/machines", headers=auth_headers(sup_token)).status_code == 200
    assert client.get("/api/v1/optimisation/recommendations", headers=auth_headers(sup_token)).status_code == 200
    assert client.get("/api/v1/production/workflows/default", headers=auth_headers(sup_token)).status_code == 200
    assert client.get("/api/v1/workers", headers=auth_headers(sup_token)).status_code == 200

    # Manager restrictions: NO machines, NO optimisation/models, NO system administration
    for path in [
        "/api/v1/machines",
        "/api/v1/optimisation/recommendations",
        "/api/v1/optimisation/models",
        "/api/v1/admin/staff",
        "/api/v1/admin/settings",
        "/api/v1/admin/audit-events",
    ]:
        r = client.get(path, headers=auth_headers(mgr_token))
        assert r.status_code == 403, f"Expected 403 for manager on {path}, got {r.status_code}"

    st1002 = db_session.query(Order).filter(Order.order_reference == "ST-1002").first()
    r_mgr_opt = client.post(
        "/api/v1/optimisation/recommendations",
        headers=auth_headers(mgr_token),
        json={"order_ids": [str(st1002.id)], "include_alternatives": False},
    )
    assert r_mgr_opt.status_code == 403

    # Worker restrictions: NO production board workflow, NO orders, NO workers, NO machines, NO admin, NO offerings
    for path in [
        "/api/v1/production/workflows/default",
        "/api/v1/manufacturer/orders",
        "/api/v1/workers",
        "/api/v1/machines",
        "/api/v1/admin/staff",
        "/api/v1/manufacturer/offerings",
        "/api/v1/manufacturer/customers",
        "/api/v1/manufacturer/requests",
    ]:
        r = client.get(path, headers=auth_headers(worker_token))
        assert r.status_code == 403, f"Expected 403 for worker on {path}, got {r.status_code}"

    # Supervisor, Manager, and Owner/Admin retain order list access
    assert client.get("/api/v1/manufacturer/orders", headers=auth_headers(sup_token)).status_code == 200
    assert client.get("/api/v1/manufacturer/orders", headers=auth_headers(mgr_token)).status_code == 200
    assert client.get("/api/v1/manufacturer/orders", headers=auth_headers(owner_token)).status_code == 200

    # Owner/Admin retains full access
    assert client.get("/api/v1/admin/staff", headers=auth_headers(owner_token)).status_code == 200
    assert client.get("/api/v1/machines", headers=auth_headers(owner_token)).status_code == 200
    assert client.get("/api/v1/manufacturer/offerings", headers=auth_headers(owner_token)).status_code == 200


def test_manager_employee_management_and_admin_protection(client, db_session):
    mgr_token = login_token(client, "manager@stitchtrack.dev", portal="staff")
    sup_token = login_token(client, "supervisor@stitchtrack.dev", portal="staff")

    # Manager creates a new employee
    create_resp = client.post(
        "/api/v1/workers/employees",
        headers=auth_headers(mgr_token),
        json={
            "email": "worker5@stitchtrack.dev",
            "password": "StitchTrack!Dev2026",
            "full_name": "Meera Joshi",
            "phone": "+91-98450-10099",
            "staff_code": "WRK-05",
            "role_code": "worker",
            "role_title": "Stitching Operator",
            "working_hours_per_day": 8.0,
            "shift_start": "09:00",
            "shift_end": "18:00",
            "is_active": True,
            "skills": [{"skill_code": "stitching", "skill_name": "Industrial Stitching", "skill_level": "senior"}],
        },
    )
    assert create_resp.status_code == 200, create_resp.text
    emp = create_resp.json()
    assert emp["staff_code"] == "WRK-05"
    assert emp["is_active"] is True

    # New employee can authenticate
    new_worker_token = login_token(client, "worker5@stitchtrack.dev", portal="staff")
    assert new_worker_token

    # Manager cannot create an owner_admin or escalate to owner_admin
    esc_resp = client.post(
        "/api/v1/workers/employees",
        headers=auth_headers(mgr_token),
        json={
            "email": "rogueadmin@stitchtrack.dev",
            "password": "StitchTrack!Dev2026",
            "full_name": "Rogue",
            "staff_code": "ADM-99",
            "role_code": "owner_admin",
            "role_title": "Admin",
        },
    )
    assert esc_resp.status_code == 403

    # Manager cannot deactivate or modify Owner/Administrator
    owner_user = db_session.query(User).filter(User.email == "owner@stitchtrack.dev").first()
    deact_owner = client.post(
        f"/api/v1/workers/employees/{owner_user.id}/deactivate",
        headers=auth_headers(mgr_token),
        json={},
    )
    assert deact_owner.status_code == 403

    mod_owner = client.patch(
        f"/api/v1/workers/employees/{owner_user.id}",
        headers=auth_headers(mgr_token),
        json={"full_name": "Hacked Owner"},
    )
    assert mod_owner.status_code == 403

    # Assign an active task to the new employee, verify deactivation requires safe reassignment
    st1002 = db_session.query(Order).filter(Order.order_reference == "ST-1002").first()
    stitch_task = (
        db_session.query(ProductionTask)
        .filter(ProductionTask.order_id == st1002.id, ProductionTask.task_type == "stitching")
        .first()
    )
    assign_resp = client.post(
        "/api/v1/workers/assignments",
        headers=auth_headers(sup_token),
        json={"task_id": str(stitch_task.id), "worker_id": emp["worker_id"]},
    )
    assert assign_resp.status_code == 200

    # Deactivating without reassign_to_worker_id fails with 409 Conflict
    blocked_deact = client.post(
        f"/api/v1/workers/employees/{emp['user_id']}/deactivate",
        headers=auth_headers(mgr_token),
        json={"reason": "Leaving"},
    )
    assert blocked_deact.status_code == 409

    # Reassign to WRK-02 (Lakshmi Devi, who holds stitching skill) during deactivation succeeds and preserves history
    wrk2 = db_session.query(Worker).filter(Worker.staff_code == "WRK-02").first()
    ok_deact = client.post(
        f"/api/v1/workers/employees/{emp['user_id']}/deactivate",
        headers=auth_headers(mgr_token),
        json={"reassign_to_worker_id": str(wrk2.id), "reason": "Resigned"},
    )
    assert ok_deact.status_code == 200, ok_deact.text
    assert ok_deact.json()["is_active"] is False

    # Historical WorkerAssignment for old worker is preserved as 'reassigned', and new assignment exists for wrk2
    assert db_session.query(WorkerAssignment).filter(WorkerAssignment.worker_id == uuid.UUID(emp["worker_id"])).count() == 1
    assert (
        db_session.query(WorkerAssignment)
        .filter(WorkerAssignment.worker_id == wrk2.id, WorkerAssignment.task_id == stitch_task.id, WorkerAssignment.status == "assigned")
        .count()
        == 1
    )


def test_worker_assigned_only_isolation(client, db_session):
    # worker2 is assigned to ST-1001 stitching task in seed data; worker1 has no active assignment on ST-1001 stitching
    w1_token = login_token(client, "worker1@stitchtrack.dev", portal="staff")
    w2_token = login_token(client, "worker2@stitchtrack.dev", portal="staff")

    st1001 = db_session.query(Order).filter(Order.order_reference == "ST-1001").first()
    stitch_task = (
        db_session.query(ProductionTask)
        .filter(ProductionTask.order_id == st1001.id, ProductionTask.task_type == "stitching")
        .first()
    )

    # Worker CANNOT retrieve manufacturer orders list, order detail, order status, or order phase history
    assert client.get("/api/v1/manufacturer/orders", headers=auth_headers(w2_token)).status_code == 403
    assert client.get(f"/api/v1/manufacturer/orders/{st1001.id}", headers=auth_headers(w2_token)).status_code == 403
    assert (
        client.patch(
            f"/api/v1/manufacturer/orders/{st1001.id}/status",
            headers=auth_headers(w2_token),
            json={"status": "on_hold"},
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/production/orders/{st1001.id}/phase-history", headers=auth_headers(w2_token)).status_code == 403

    # Worker2 accesses their own assigned tasks with minimal safe task context (no customer email/phone)
    w2_tasks = client.get("/api/v1/production/tasks", headers=auth_headers(w2_token))
    assert w2_tasks.status_code == 200
    w2_payload = w2_tasks.json()
    matched = next(t for t in w2_payload if t["id"] == str(stitch_task.id))
    assert matched["order_reference"] == "ST-1001"
    assert matched["phase_name"] == "Stitching"
    assert matched["offering_name"] == "Classic Cotton Dress Shirt"
    assert "customer1@stitchtrack.dev" not in str(matched)
    assert client.get(f"/api/v1/production/tasks/{stitch_task.id}", headers=auth_headers(w2_token)).status_code == 200

    # Worker2 updates permitted task progress on their assigned task
    upd_resp = client.patch(
        f"/api/v1/production/tasks/{stitch_task.id}",
        headers=auth_headers(w2_token),
        json={"status": "in_progress", "note": "Cuffs stitched"},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["status"] == "in_progress"

    # Worker1 CANNOT access or update worker2's task
    assert client.get(f"/api/v1/production/tasks/{stitch_task.id}", headers=auth_headers(w1_token)).status_code == 403
    assert (
        client.patch(
            f"/api/v1/production/tasks/{stitch_task.id}",
            headers=auth_headers(w1_token),
            json={"status": "completed"},
        ).status_code
        == 403
    )
    assert client.get(f"/api/v1/manufacturer/orders/{st1001.id}", headers=auth_headers(w1_token)).status_code == 403

    # Worker1's task list does not include worker2's task
    w1_tasks = client.get("/api/v1/production/tasks", headers=auth_headers(w1_token)).json()
    assert all(t["id"] != str(stitch_task.id) for t in w1_tasks)


def test_customer_cannot_access_staff_portal_or_other_customer_orders(client, db_session):
    r_wrong_portal = client.post(
        "/api/v1/auth/staff/login",
        json={"email": "customer1@stitchtrack.dev", "password": "StitchTrack!Dev2026"},
    )
    assert r_wrong_portal.status_code == 401

    c2_token = login_token(client, "customer2@stitchtrack.dev", portal="customer")
    st1001 = db_session.query(Order).filter(Order.order_reference == "ST-1001").first()
    r = client.get(f"/api/v1/customer/orders/{st1001.id}/tracking", headers=auth_headers(c2_token))
    assert r.status_code == 403


def test_upload_rejects_disallowed_file_types(client):
    c1_token = login_token(client, "customer1@stitchtrack.dev", portal="customer")
    reqs = client.get("/api/v1/customer/requests", headers=auth_headers(c1_token)).json()
    req_id = reqs[0]["id"]

    r = client.post(
        f"/api/v1/customer/requests/{req_id}/attachments",
        headers=auth_headers(c1_token),
        files={"file": ("script.exe", b"MZ-fake-binary", "application/x-msdownload")},
    )
    assert r.status_code == 422
