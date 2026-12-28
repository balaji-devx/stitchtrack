import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useAuth } from "@/hooks/useAuth";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDate, formatBusinessDateTime } from "@/utils/date";

export function DashboardPage() {
  const { user } = useAuth();
  const { data, isLoading, error } = useQuery({
    queryKey: ["manufacturer-dashboard"],
    queryFn: manufacturerService.getDashboardOverview,
  });

  if (isLoading) return <div className="card">Loading operations dashboard...</div>;
  if (error || !data) {
    return <div className="alert alert-error">Failed to load dashboard overview.</div>;
  }

  const roles = user?.roles || [];
  const isOwner = roles.includes("owner_admin");
  const isManager = roles.includes("manager");
  const isSupervisor = roles.includes("supervisor");
  const isWorkerOnly = roles.length === 1 && roles[0] === "worker";

  const workerTasksQuery = useQuery({
    queryKey: ["worker-dashboard-tasks"],
    queryFn: () => manufacturerService.listTasks(undefined, true),
    enabled: isWorkerOnly,
  });

  const canSeeRequests = isOwner || isManager;
  const canSeeOptimisation = isOwner || isSupervisor;
  const canSeeMachines = isOwner || isSupervisor;
  const canManageEmployees = isOwner || isManager;

  if (isWorkerOnly) {
    const myTasks = workerTasksQuery.data || [];
    const openCount = myTasks.filter((t) => t.status !== "completed").length;
    const inProgressCount = myTasks.filter((t) => t.status === "in_progress").length;
    const blockedCount = myTasks.filter((t) => t.status === "blocked").length;

    return (
      <div>
        <h1>My Work Overview</h1>
        <div className="grid grid-3" style={{ marginBottom: "1rem" }}>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-value">{openCount}</div>
            <div className="stat-label">Open Assigned Tasks</div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-value">{inProgressCount}</div>
            <div className="stat-label">In Progress</div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-value" style={{ color: blockedCount > 0 ? "var(--danger)" : undefined }}>
              {blockedCount}
            </div>
            <div className="stat-label">Blocked Tasks</div>
          </div>
        </div>

        <div className="card flex-row">
          <Link to="/manufacturer/my-tasks" className="btn btn-sm">Open My Tasks</Link>
        </div>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>My Assigned Tasks</h2>
          {myTasks.length === 0 ? (
            <p className="muted">No tasks currently assigned to you.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Task</th>
                    <th>Phase</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {myTasks.map((t) => (
                    <tr key={t.id}>
                      <td>{t.order_reference || "—"}</td>
                      <td>{t.task_name}</td>
                      <td>{t.phase_name || t.task_type}</td>
                      <td><StatusBadge status={t.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    );
  }

  return (
    <div>
      <h1>Operations Dashboard</h1>

      <div className="grid grid-4" style={{ marginBottom: "1rem" }}>
        {canSeeRequests && (
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-value">{data.incoming_requests_count}</div>
            <div className="stat-label">New Requests (Submitted)</div>
          </div>
        )}
        <div className="card" style={{ marginBottom: 0 }}>
          <div className="stat-value">{data.confirmed_active_orders_count}</div>
          <div className="stat-label">Active Confirmed Orders</div>
        </div>
        <div className="card" style={{ marginBottom: 0 }}>
          <div className="stat-value" style={{ color: data.overdue_orders_count > 0 ? "var(--danger)" : undefined }}>
            {data.overdue_orders_count}
          </div>
          <div className="stat-label">Overdue Orders</div>
        </div>
        {canSeeOptimisation && (
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-value">{data.orders_needing_schedule_count}</div>
            <div className="stat-label">Needing Schedule Plan</div>
          </div>
        )}
      </div>

      <div className="grid grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Orders by Production Phase</h2>
          {Object.keys(data.orders_by_phase).length === 0 ? (
            <p className="muted">No active orders in production.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Phase</th>
                  <th>Active Orders</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(data.orders_by_phase).map(([phase, count]) => (
                  <tr key={phase}>
                    <td>{phase}</td>
                    <td><strong>{count}</strong></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Operational Summary</h2>
          <ul>
            <li>
              <strong>Workers:</strong> {data.resources.available_workers} available / {data.resources.busy_workers} busy /{" "}
              {data.resources.total_active_workers} total active
            </li>
            {canSeeMachines && (
              <li>
                <strong>Machines:</strong> {data.resources.available_machines} available /{" "}
                {data.resources.in_use_machines} in use / {data.resources.maintenance_or_unavailable_machines} unavailable or maintenance
              </li>
            )}
            <li>
              <strong>Approaching Deadlines (3 days):</strong> {data.approaching_deadlines_count}
            </li>
            {canSeeRequests && (
              <li>
                <strong>Under Review Requests:</strong> {data.under_review_requests_count}
              </li>
            )}
          </ul>
          <div className="flex-row">
            {canSeeRequests && (
              <Link to="/manufacturer/requests" className="btn btn-sm">Review Requests</Link>
            )}
            {canManageEmployees && (
              <Link to="/manufacturer/workers" className="btn btn-secondary btn-sm">Manage Employees</Link>
            )}
            <Link to="/manufacturer/production" className="btn btn-secondary btn-sm">Production Board</Link>
            {canSeeOptimisation && (
              <Link to="/manufacturer/optimisation" className="btn btn-secondary btn-sm">Open Optimiser</Link>
            )}
          </div>
        </section>
      </div>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Upcoming &amp; Overdue Deadlines</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Order</th>
                <th>Customer</th>
                <th>Offering</th>
                <th>Phase</th>
                <th>Requested Deadline</th>
                <th>Est. Completion</th>
              </tr>
            </thead>
            <tbody>
              {data.approaching_deadlines.map((o) => (
                <tr key={o.id}>
                  <td>
                    <Link to={`/manufacturer/orders/${o.id}`}>{o.order_reference}</Link>
                  </td>
                  <td>{o.customer_name}</td>
                  <td>{o.offering_name}</td>
                  <td><StatusBadge status={o.current_phase_name} /></td>
                  <td>
                    {formatBusinessDate(o.requested_completion_date)}{" "}
                    {o.is_overdue && <span className="badge badge-danger">Overdue</span>}
                  </td>
                  <td>{formatBusinessDateTime(o.estimated_completion_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
