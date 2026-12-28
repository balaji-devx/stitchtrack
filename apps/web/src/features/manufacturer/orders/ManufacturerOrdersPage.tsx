import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useAuth } from "@/hooks/useAuth";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDate, formatBusinessDateTime } from "@/utils/date";

export function ManufacturerOrdersPage() {
  const { orderId } = useParams();
  const { user } = useAuth();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const isWorkerOnly = user?.roles.length === 1 && user.roles[0] === "worker";

  const { data: orders = [], isLoading } = useQuery({
    queryKey: ["manufacturer-orders", search, statusFilter],
    queryFn: () => manufacturerService.listOrders({ search: search || undefined, status: statusFilter || undefined }),
  });

  const detailQuery = useQuery({
    queryKey: ["manufacturer-order-detail", orderId],
    queryFn: () => manufacturerService.getOrderDetail(orderId!),
    enabled: Boolean(orderId),
  });

  const historyQuery = useQuery({
    queryKey: ["manufacturer-order-history", orderId],
    queryFn: () => manufacturerService.getPhaseHistory(orderId!),
    enabled: Boolean(orderId),
  });

  const tasksQuery = useQuery({
    queryKey: ["manufacturer-order-tasks", orderId],
    queryFn: () => manufacturerService.listTasks(orderId!),
    enabled: Boolean(orderId),
  });

  const statusMut = useMutation({
    mutationFn: (nextStatus: string) => manufacturerService.updateOrderStatus(orderId!, nextStatus),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["manufacturer-order-detail", orderId] });
      qc.invalidateQueries({ queryKey: ["manufacturer-orders"] });
    },
  });

  if (orderId && detailQuery.data) {
    const o = detailQuery.data;
    return (
      <div>
        <Link to="/manufacturer/orders" className="btn btn-secondary btn-sm" style={{ marginBottom: "0.75rem" }}>
          &larr; All Orders
        </Link>
        <section className="card">
          <div className="space-between">
            <div>
              <h1 style={{ margin: 0 }}>{o.order_reference}</h1>
              <p style={{ margin: "0.25rem 0 0" }}>
                {o.offering_name} &middot; Customer: {o.customer_name} &middot; Qty: {o.quantity}
              </p>
            </div>
            <div className="flex-row">
              <StatusBadge status={o.status} />
              <StatusBadge status={o.current_phase_name} />
              {!isWorkerOnly && o.status === "active" && (
                <button type="button" className="btn-secondary btn-sm" onClick={() => statusMut.mutate("on_hold")}>
                  Put On Hold
                </button>
              )}
              {!isWorkerOnly && o.status === "on_hold" && (
                <button type="button" className="btn-sm" onClick={() => statusMut.mutate("active")}>
                  Resume Order
                </button>
              )}
            </div>
          </div>

          <div className="grid grid-3" style={{ marginTop: "1rem" }}>
            <div>
              <div className="stat-label">Requested Deadline</div>
              <strong>{formatBusinessDate(o.requested_completion_date)}</strong>
            </div>
            <div>
              <div className="stat-label">Estimated Completion ({o.estimate_source})</div>
              <strong>{formatBusinessDateTime(o.estimated_completion_at)}</strong>
            </div>
            <div>
              <div className="stat-label">Schedule Plan</div>
              <strong>{o.approved_schedule_plan_id ? "Approved schedule linked" : "Not yet scheduled"}</strong>
            </div>
          </div>
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Production Tasks &amp; Resource Assignments</h2>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Task</th>
                  <th>Status</th>
                  <th>Est. Duration</th>
                  <th>Workers</th>
                  <th>Machines</th>
                  <th>Planned Window</th>
                </tr>
              </thead>
              <tbody>
                {(tasksQuery.data || []).map((t) => (
                  <tr key={t.id}>
                    <td>{t.task_name}</td>
                    <td><StatusBadge status={t.status} /></td>
                    <td>{t.planned_duration_minutes} min ({t.duration_source})</td>
                    <td>{t.assigned_worker_names.join(", ") || "Unassigned"}</td>
                    <td>{t.allocated_machine_names.join(", ") || "Unallocated"}</td>
                    <td>
                      {t.planned_start_at ? `${formatBusinessDateTime(t.planned_start_at)} → ${formatBusinessDateTime(t.planned_end_at)}` : "Unscheduled"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Audited Phase History</h2>
          <ul className="timeline">
            {(historyQuery.data || []).map((ev) => (
              <li key={ev.id} className="timeline-item">
                <div>
                  <strong>
                    {ev.from_phase_name ? `${ev.from_phase_name} → ` : ""}
                    {ev.to_phase_name}
                  </strong>{" "}
                  {ev.is_rework && <span className="badge badge-warn">Rework</span>}
                  <div className="muted">
                    By {ev.changed_by_name} on {formatBusinessDateTime(ev.occurred_at)}
                    {ev.reason ? ` — ${ev.reason}` : ""}
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </section>
      </div>
    );
  }

  return (
    <div>
      <h1>Confirmed Orders</h1>
      <div className="card flex-row">
        <input
          style={{ maxWidth: 260 }}
          placeholder="Search order reference (ST-...)"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select style={{ maxWidth: 200 }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="on_hold">On Hold</option>
          <option value="completed">Completed</option>
        </select>
      </div>

      <section className="card">
        {isLoading ? (
          <p>Loading orders...</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Customer</th>
                  <th>Offering (Qty)</th>
                  <th>Phase</th>
                  <th>Status</th>
                  <th>Deadline</th>
                  <th>Est. Completion</th>
                </tr>
              </thead>
              <tbody>
                {orders.map((o) => (
                  <tr key={o.id}>
                    <td>
                      <Link to={`/manufacturer/orders/${o.id}`}><strong>{o.order_reference}</strong></Link>
                    </td>
                    <td>{o.customer_name}</td>
                    <td>{o.offering_name} ({o.quantity})</td>
                    <td><StatusBadge status={o.current_phase_name} /></td>
                    <td><StatusBadge status={o.status} /></td>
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
        )}
      </section>
    </div>
  );
}
