import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDateTime } from "@/utils/date";

export function AdminPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const isOwner = user?.roles.includes("owner_admin");

  const staffQuery = useQuery({
    queryKey: ["admin-staff"],
    queryFn: manufacturerService.listStaff,
    enabled: Boolean(isOwner),
  });
  const settingsQuery = useQuery({
    queryKey: ["admin-settings"],
    queryFn: manufacturerService.getSettings,
  });
  const auditQuery = useQuery({
    queryKey: ["admin-audit"],
    queryFn: manufacturerService.listAuditEvents,
  });

  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [roleCode, setRoleCode] = useState("worker");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const createStaffMut = useMutation({
    mutationFn: () => manufacturerService.createStaff({ email, full_name: fullName, password, role_code: roleCode }),
    onSuccess: () => {
      setEmail("");
      setFullName("");
      setPassword("");
      setErr(null);
      setMsg("Staff account created.");
      qc.invalidateQueries({ queryKey: ["admin-staff"] });
      qc.invalidateQueries({ queryKey: ["admin-audit"] });
    },
    onError: (e: Error) => setErr(e.message),
  });

  return (
    <div>
      <h1>Administration &amp; Audit History</h1>
      {msg && <div className="alert alert-success">{msg}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      {settingsQuery.data && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Business Calendar &amp; Contact Settings</h2>
          <p>
            <strong>Company:</strong> {String(settingsQuery.data.name)} &middot;{" "}
            <strong>Timezone:</strong> {String(settingsQuery.data.timezone)} &middot;{" "}
            <strong>Working Hours:</strong> {String(settingsQuery.data.work_start_hour)}:00 –{" "}
            {String(settingsQuery.data.work_end_hour)}:00
            <br />
            <strong>Contact:</strong> {String(settingsQuery.data.phone)} &middot; {String(settingsQuery.data.email)}
          </p>
        </section>
      )}

      {isOwner && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Staff &amp; Role Management</h2>
          <form
            onSubmit={(e: React.FormEvent) => {
              e.preventDefault();
              createStaffMut.mutate();
            }}
            className="grid grid-4"
            style={{ marginBottom: "1rem" }}
          >
            <input placeholder="Full name" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
            <input type="email" placeholder="Staff email" required value={email} onChange={(e) => setEmail(e.target.value)} />
            <input type="password" placeholder="Password (8+ chars)" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} />
            <div className="flex-row">
              <select value={roleCode} onChange={(e) => setRoleCode(e.target.value)}>
                <option value="worker">Worker</option>
                <option value="supervisor">Supervisor</option>
                <option value="manager">Manager</option>
                <option value="owner_admin">Owner / Admin</option>
              </select>
              <button type="submit">Add Staff</button>
            </div>
          </form>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Roles</th>
                  <th>Active</th>
                </tr>
              </thead>
              <tbody>
                {(staffQuery.data || []).map((s) => (
                  <tr key={s.id}>
                    <td>{s.full_name}</td>
                    <td>{s.email}</td>
                    <td>{s.roles.join(", ")}</td>
                    <td>{s.is_active ? "Yes" : "No"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Recent Audit Events</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Entity</th>
                <th>Action</th>
                <th>Summary</th>
              </tr>
            </thead>
            <tbody>
              {(auditQuery.data || []).map((ev) => (
                <tr key={ev.id}>
                  <td>{formatBusinessDateTime(ev.occurred_at)}</td>
                  <td>{ev.entity_type}</td>
                  <td>{ev.action}</td>
                  <td>{ev.summary}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
