import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useAuth } from "@/hooks/useAuth";
import { manufacturerService } from "@/services/manufacturerService";

const SKILL_OPTIONS = [
  { code: "cutting", name: "Pattern & Fabric Cutting" },
  { code: "stitching", name: "Industrial Stitching" },
  { code: "finishing", name: "Garment Finishing" },
  { code: "quality_check", name: "Quality Inspection" },
  { code: "planning", name: "Production Planning" },
];

export function WorkersPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isOwner = Boolean(user?.roles.includes("owner_admin"));
  const canManageEmployees = Boolean(user?.roles.includes("owner_admin") || user?.roles.includes("manager"));

  const workersQuery = useQuery({ queryKey: ["workers"], queryFn: manufacturerService.listWorkers });
  const tasksQuery = useQuery({ queryKey: ["all-tasks"], queryFn: () => manufacturerService.listTasks() });
  const employeesQuery = useQuery({
    queryKey: ["employees"],
    queryFn: manufacturerService.listEmployees,
    enabled: canManageEmployees,
  });

  // Manual task assignment state
  const [selectedTaskId, setSelectedTaskId] = useState("");
  const [selectedWorkerId, setSelectedWorkerId] = useState("");

  // Add employee state (Owner/Admin & Manager)
  const [empName, setEmpName] = useState("");
  const [empCode, setEmpCode] = useState("");
  const [empEmail, setEmpEmail] = useState("");
  const [empPhone, setEmpPhone] = useState("");
  const [empPassword, setEmpPassword] = useState("");
  const [empRole, setEmpRole] = useState("worker");
  const [empTitle, setEmpTitle] = useState("Stitching Operator");
  const [empHours, setEmpHours] = useState(8);
  const [empShiftStart, setEmpShiftStart] = useState("09:00");
  const [empShiftEnd, setEmpShiftEnd] = useState("18:00");
  const [empSkillCode, setEmpSkillCode] = useState("stitching");
  const [empSkillLevel, setEmpSkillLevel] = useState("intermediate");
  const [empActive, setEmpActive] = useState(true);

  // Deactivate employee state
  const [deactivateTargetUserId, setDeactivateTargetUserId] = useState<string | null>(null);
  const [reassignWorkerId, setReassignWorkerId] = useState("");
  const [deactivateReason, setDeactivateReason] = useState("");

  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["workers"] });
    qc.invalidateQueries({ queryKey: ["employees"] });
    qc.invalidateQueries({ queryKey: ["all-tasks"] });
    qc.invalidateQueries({ queryKey: ["manufacturer-dashboard"] });
  };

  const assignMut = useMutation({
    mutationFn: () =>
      manufacturerService.assignWorkerToTask({
        task_id: selectedTaskId,
        worker_id: selectedWorkerId,
      }),
    onSuccess: () => {
      setError(null);
      setFeedback("Worker assigned to task successfully.");
      invalidateAll();
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  const statusMut = useMutation({
    mutationFn: ({ workerId, availability_status }: { workerId: string; availability_status: string }) =>
      manufacturerService.updateWorker(workerId, { availability_status }),
    onSuccess: () => {
      setError(null);
      invalidateAll();
    },
    onError: (err: Error) => setError(err.message),
  });

  const createEmployeeMut = useMutation({
    mutationFn: () => {
      const skillMeta = SKILL_OPTIONS.find((s) => s.code === empSkillCode);
      return manufacturerService.createEmployee({
        full_name: empName,
        staff_code: empCode,
        email: empEmail,
        phone: empPhone || undefined,
        password: empPassword,
        role_code: empRole,
        role_title: empTitle,
        working_hours_per_day: empHours,
        shift_start: empShiftStart,
        shift_end: empShiftEnd,
        availability_status: empActive ? "available" : "unavailable",
        is_active: empActive,
        skills: skillMeta
          ? [{ skill_code: skillMeta.code, skill_name: skillMeta.name, skill_level: empSkillLevel }]
          : [],
      });
    },
    onSuccess: (created) => {
      setError(null);
      setFeedback(`Created employee account for ${created.full_name} (${created.staff_code}).`);
      setEmpName("");
      setEmpCode("");
      setEmpEmail("");
      setEmpPhone("");
      setEmpPassword("");
      invalidateAll();
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  const reactivateMut = useMutation({
    mutationFn: (userId: string) =>
      manufacturerService.updateEmployee(userId, { is_active: true, availability_status: "available" }),
    onSuccess: (emp) => {
      setError(null);
      setFeedback(`Reactivated employee ${emp.full_name}.`);
      invalidateAll();
    },
    onError: (err: Error) => setError(err.message),
  });

  const deactivateMut = useMutation({
    mutationFn: (userId: string) =>
      manufacturerService.deactivateEmployee(userId, {
        reassign_to_worker_id: reassignWorkerId || undefined,
        reason: deactivateReason || undefined,
      }),
    onSuccess: (emp) => {
      setError(null);
      setFeedback(`Deactivated ${emp.full_name}. Production history preserved.`);
      setDeactivateTargetUserId(null);
      setReassignWorkerId("");
      setDeactivateReason("");
      invalidateAll();
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  const workers = workersQuery.data || [];
  const activeWorkers = workers.filter((w) => w.is_active);
  const pendingTasks = (tasksQuery.data || []).filter((t) => t.status !== "completed");
  const employees = employeesQuery.data || [];
  const deactivateTarget = employees.find((e) => e.user_id === deactivateTargetUserId) || null;

  return (
    <div>
      <h1>{canManageEmployees ? "Employee & Worker Management" : "Worker Management & Assignments"}</h1>
      {feedback && <div className="alert alert-success">{feedback}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      {canManageEmployees && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Add Employee</h2>
          <form
            onSubmit={(e: React.FormEvent) => {
              e.preventDefault();
              createEmployeeMut.mutate();
            }}
          >
            <div className="grid grid-3">
              <div className="form-group">
                <label htmlFor="emp-name">Full Name *</label>
                <input id="emp-name" required value={empName} onChange={(e) => setEmpName(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-code">Employee Reference / Staff Code *</label>
                <input id="emp-code" required placeholder="WRK-05" value={empCode} onChange={(e) => setEmpCode(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-email">Email *</label>
                <input id="emp-email" type="email" required value={empEmail} onChange={(e) => setEmpEmail(e.target.value)} />
              </div>
            </div>

            <div className="grid grid-3">
              <div className="form-group">
                <label htmlFor="emp-phone">Contact Phone</label>
                <input id="emp-phone" value={empPhone} onChange={(e) => setEmpPhone(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-password">Initial Password (8+ chars) *</label>
                <input id="emp-password" type="password" minLength={8} required value={empPassword} onChange={(e) => setEmpPassword(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-role">Staff Role *</label>
                <select id="emp-role" value={empRole} onChange={(e) => setEmpRole(e.target.value)}>
                  <option value="worker">Worker / Operator</option>
                  <option value="supervisor">Production Supervisor</option>
                  {isOwner && <option value="manager">Manager</option>}
                  {isOwner && <option value="owner_admin">Owner / Administrator</option>}
                </select>
              </div>
            </div>

            <div className="grid grid-4">
              <div className="form-group">
                <label htmlFor="emp-title">Operational Title</label>
                <input id="emp-title" required value={empTitle} onChange={(e) => setEmpTitle(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-skill">Primary Skill</label>
                <select id="emp-skill" value={empSkillCode} onChange={(e) => setEmpSkillCode(e.target.value)}>
                  {SKILL_OPTIONS.map((s) => (
                    <option key={s.code} value={s.code}>{s.name}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="emp-skill-level">Skill Level</label>
                <select id="emp-skill-level" value={empSkillLevel} onChange={(e) => setEmpSkillLevel(e.target.value)}>
                  <option value="junior">Junior</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="senior">Senior</option>
                  <option value="master">Master</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="emp-hours">Working Hours / Day</label>
                <input id="emp-hours" type="number" step="0.5" min="1" max="24" value={empHours} onChange={(e) => setEmpHours(Number(e.target.value))} />
              </div>
            </div>

            <div className="grid grid-3">
              <div className="form-group">
                <label htmlFor="emp-shift-start">Shift Start</label>
                <input id="emp-shift-start" value={empShiftStart} onChange={(e) => setEmpShiftStart(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="emp-shift-end">Shift End</label>
                <input id="emp-shift-end" value={empShiftEnd} onChange={(e) => setEmpShiftEnd(e.target.value)} />
              </div>
              <div className="form-group" style={{ justifyContent: "center" }}>
                <label className="flex-row" style={{ fontWeight: 600 }}>
                  <input
                    type="checkbox"
                    style={{ width: "auto" }}
                    checked={empActive}
                    onChange={(e) => setEmpActive(e.target.checked)}
                  />
                  Activate employee account immediately
                </label>
              </div>
            </div>

            <button type="submit" disabled={createEmployeeMut.isPending}>
              {createEmployeeMut.isPending ? "Creating..." : "Create Employee Account"}
            </button>
          </form>
        </section>
      )}

      {canManageEmployees && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Employee Directory</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Ref</th>
                  <th>Name &amp; Contact</th>
                  <th>Role</th>
                  <th>Skills &amp; Shift</th>
                  <th>Active Tasks</th>
                  <th>Account Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {employees.map((emp) => {
                  const isTargetAdmin = emp.roles.includes("owner_admin");
                  const isSelf = emp.user_id === user?.id;
                  const canDeactivate = emp.is_active && !isSelf && (isOwner || !isTargetAdmin);
                  const canReactivate = !emp.is_active && (isOwner || !isTargetAdmin);

                  return (
                    <tr key={emp.user_id}>
                      <td>{emp.staff_code || "—"}</td>
                      <td>
                        <strong>{emp.full_name}</strong>
                        <div className="muted">{emp.email}{emp.phone ? ` · ${emp.phone}` : ""}</div>
                      </td>
                      <td>{emp.roles.join(", ")}</td>
                      <td>
                        {emp.skills.map((s) => `${s.skill_code} (${s.skill_level})`).join(", ") || "—"}
                        {emp.shift_start && (
                          <div className="muted">{emp.shift_start}–{emp.shift_end} ({emp.working_hours_per_day}h)</div>
                        )}
                      </td>
                      <td>{emp.active_assignment_count}</td>
                      <td><StatusBadge status={emp.is_active ? "active" : "inactive"} /></td>
                      <td>
                        {canDeactivate && (
                          <button
                            type="button"
                            className="btn-danger btn-sm"
                            onClick={() => setDeactivateTargetUserId(emp.user_id)}
                          >
                            Deactivate
                          </button>
                        )}
                        {canReactivate && (
                          <button
                            type="button"
                            className="btn-secondary btn-sm"
                            onClick={() => reactivateMut.mutate(emp.user_id)}
                          >
                            Activate
                          </button>
                        )}
                        {!canDeactivate && !canReactivate && (
                          <span className="muted">{isTargetAdmin ? "Protected Admin" : "—"}</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {deactivateTarget && (
            <div className="card" style={{ marginTop: "1rem", borderColor: "var(--danger)" }}>
              <h3 style={{ marginTop: 0 }}>Deactivate Employee: {deactivateTarget.full_name}</h3>
              <p className="muted">
                Account deactivation preserves all historical production records and past assignments.
                {deactivateTarget.active_assignment_count > 0 &&
                  ` This employee currently has ${deactivateTarget.active_assignment_count} active task assignment(s) that must be reassigned before deactivation.`}
              </p>
              <div className="grid grid-2">
                <div className="form-group">
                  <label htmlFor="reassign-worker">Reassign Outstanding Tasks To</label>
                  <select
                    id="reassign-worker"
                    value={reassignWorkerId}
                    onChange={(e) => setReassignWorkerId(e.target.value)}
                    required={deactivateTarget.active_assignment_count > 0}
                  >
                    <option value="">
                      {deactivateTarget.active_assignment_count > 0
                        ? "Select replacement active worker..."
                        : "No open assignments (optional)"}
                    </option>
                    {activeWorkers
                      .filter((w) => w.id !== deactivateTarget.worker_id)
                      .map((w) => (
                        <option key={w.id} value={w.id}>
                          {w.full_name} ({w.staff_code}) — Skills: {w.skills.map((s) => s.skill_code).join(", ")}
                        </option>
                      ))}
                  </select>
                </div>
                <div className="form-group">
                  <label htmlFor="deact-reason">Reason</label>
                  <input
                    id="deact-reason"
                    placeholder="Optional deactivation reason..."
                    value={deactivateReason}
                    onChange={(e) => setDeactivateReason(e.target.value)}
                  />
                </div>
              </div>
              <div className="flex-row">
                <button
                  type="button"
                  className="btn-danger"
                  disabled={deactivateMut.isPending}
                  onClick={() => deactivateMut.mutate(deactivateTarget.user_id)}
                >
                  Confirm Deactivation
                </button>
                <button
                  type="button"
                  className="btn-secondary"
                  onClick={() => {
                    setDeactivateTargetUserId(null);
                    setReassignWorkerId("");
                  }}
                >
                  Cancel
                </button>
              </div>
            </div>
          )}
        </section>
      )}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Manual Task Assignment</h2>
        <form
          onSubmit={(e: React.FormEvent) => {
            e.preventDefault();
            if (!selectedTaskId || !selectedWorkerId) return;
            assignMut.mutate();
          }}
          className="grid grid-3"
        >
          <div className="form-group">
            <label htmlFor="assign-task">Production Task</label>
            <select id="assign-task" value={selectedTaskId} onChange={(e) => setSelectedTaskId(e.target.value)} required>
              <option value="">Select task...</option>
              {pendingTasks.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.order_reference} — {t.task_name} {t.required_skill_code ? `[skill: ${t.required_skill_code}]` : ""}
                </option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="assign-worker">Worker</label>
            <select id="assign-worker" value={selectedWorkerId} onChange={(e) => setSelectedWorkerId(e.target.value)} required>
              <option value="">Select worker...</option>
              {activeWorkers.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.full_name} ({w.staff_code}) — {w.availability_status}
                </option>
              ))}
            </select>
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", paddingBottom: "0.85rem" }}>
            <button type="submit" disabled={assignMut.isPending}>
              Assign Worker
            </button>
          </div>
        </form>
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Workforce Roster</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Staff Code</th>
                <th>Name &amp; Role</th>
                <th>Skills</th>
                <th>Shift</th>
                <th>Active Tasks</th>
                <th>Availability</th>
                <th>Update Availability</th>
              </tr>
            </thead>
            <tbody>
              {workers.map((w) => (
                <tr key={w.id}>
                  <td>{w.staff_code}</td>
                  <td>
                    <strong>{w.full_name}</strong> {!w.is_active && <span className="badge badge-danger">Inactive</span>}
                    <div className="muted">{w.role_title}</div>
                  </td>
                  <td>
                    {w.skills.map((s) => `${s.skill_code} (${s.skill_level})`).join(", ") || "None"}
                  </td>
                  <td>{w.shift_start}–{w.shift_end} ({w.working_hours_per_day}h)</td>
                  <td>{w.active_assignment_count} / {w.max_concurrent_tasks}</td>
                  <td><StatusBadge status={w.availability_status} /></td>
                  <td>
                    <select
                      aria-label={`Availability for ${w.full_name}`}
                      value={w.availability_status}
                      disabled={!w.is_active}
                      onChange={(e) => statusMut.mutate({ workerId: w.id, availability_status: e.target.value })}
                    >
                      <option value="available">Available</option>
                      <option value="busy">Busy</option>
                      <option value="unavailable">Unavailable</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
