import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useAuth } from "@/hooks/useAuth";
import { PhaseConfigPanel } from "@/features/manufacturer/production/PhaseConfigPanel";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDate } from "@/utils/date";

export function ProductionBoardPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [phaseFilter, setPhaseFilter] = useState("");
  const [reasonByOrder, setReasonByOrder] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const workflowQuery = useQuery({
    queryKey: ["default-workflow"],
    queryFn: manufacturerService.getDefaultWorkflow,
  });

  const ordersQuery = useQuery({
    queryKey: ["manufacturer-orders", search],
    queryFn: () => manufacturerService.listOrders({ search: search || undefined }),
  });

  const isWorkerOnly = user?.roles.length === 1 && user.roles[0] === "worker";
  const tasksQuery = useQuery({
    queryKey: ["production-tasks", isWorkerOnly],
    queryFn: () => manufacturerService.listTasks(undefined, isWorkerOnly),
  });

  const transitionMut = useMutation({
    mutationFn: ({ orderId, toPhaseId, reason }: { orderId: string; toPhaseId: string; reason?: string }) =>
      manufacturerService.transitionOrderPhase(orderId, toPhaseId, reason),
    onSuccess: (ev) => {
      setErr(null);
      setMsg(`Moved order to '${ev.to_phase_name}'.`);
      qc.invalidateQueries({ queryKey: ["manufacturer-orders"] });
      qc.invalidateQueries({ queryKey: ["production-tasks"] });
      qc.invalidateQueries({ queryKey: ["manufacturer-dashboard"] });
    },
    onError: (error: Error) => {
      setMsg(null);
      setErr(error.message);
    },
  });

  const taskStatusMut = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string; status: string }) =>
      manufacturerService.updateTaskProgress(taskId, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["production-tasks"] });
      qc.invalidateQueries({ queryKey: ["manufacturer-orders"] });
    },
    onError: (error: Error) => setErr(error.message),
  });

  const workflow = workflowQuery.data;
  const phases = (workflow?.phases || []).filter((p) => p.is_active && (!phaseFilter || p.id === phaseFilter));
  const orders = (ordersQuery.data || []).filter((o) => o.status !== "cancelled");

  return (
    <div>
      <h1>Production Board &amp; Phase Controls</h1>
      {msg && <div className="alert alert-success">{msg}</div>}
      {err && <div className="alert alert-error">{err}</div>}

      <div className="card flex-row">
        <input
          style={{ maxWidth: 260 }}
          placeholder="Search order reference..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <select style={{ maxWidth: 240 }} value={phaseFilter} onChange={(e) => setPhaseFilter(e.target.value)}>
          <option value="">All phases</option>
          {(workflow?.phases || []).map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      </div>

      {workflow && (
        <div className="board-columns" style={{ marginBottom: "1.25rem" }}>
          {phases.map((phase) => {
            const phaseOrders = orders.filter((o) => o.current_phase_id === phase.id);
            const allowedTargets = workflow.transitions
              .filter((t) => t.from_phase_id === phase.id)
              .map((t) => workflow.phases.find((p) => p.id === t.to_phase_id))
              .filter((p): p is NonNullable<typeof p> => Boolean(p && p.is_active));

            return (
              <div key={phase.id} className="board-col">
                <div className="space-between" style={{ marginBottom: "0.5rem" }}>
                  <strong>{phase.name}</strong>
                  <span className="badge">{phaseOrders.length}</span>
                </div>
                {phaseOrders.length === 0 ? (
                  <p className="muted" style={{ margin: 0 }}>No orders in phase</p>
                ) : (
                  phaseOrders.map((order) => (
                    <div key={order.id} className="card" style={{ padding: "0.65rem", marginBottom: "0.65rem" }}>
                      <div className="space-between">
                        <Link to={`/manufacturer/orders/${order.id}`}><strong>{order.order_reference}</strong></Link>
                        <StatusBadge status={order.status} />
                      </div>
                      <div className="muted" style={{ fontSize: "0.82rem", margin: "0.2rem 0" }}>
                        {order.offering_name} ({order.quantity}) &middot; Due {formatBusinessDate(order.requested_completion_date)}
                      </div>
                      {order.status === "active" && allowedTargets.length > 0 && (
                        <div style={{ marginTop: "0.5rem" }}>
                          <input
                            placeholder="Optional transition note..."
                            style={{ marginBottom: "0.35rem", padding: "0.3rem", fontSize: "0.82rem" }}
                            value={reasonByOrder[order.id] || ""}
                            onChange={(e) =>
                              setReasonByOrder((prev) => ({ ...prev, [order.id]: e.target.value }))
                            }
                          />
                          <div className="flex-row">
                            {allowedTargets.map((target) => (
                              <button
                                key={target.id}
                                type="button"
                                className="btn-sm"
                                disabled={transitionMut.isPending}
                                onClick={() =>
                                  transitionMut.mutate({
                                    orderId: order.id,
                                    toPhaseId: target.id,
                                    reason: reasonByOrder[order.id],
                                  })
                                }
                              >
                                Move &rarr; {target.name}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            );
          })}
        </div>
      )}

      {workflow && (user?.roles.includes("owner_admin") || user?.roles.includes("manager")) && (
        <PhaseConfigPanel workflow={workflow} />
      )}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>{isWorkerOnly ? "My Assigned Tasks" : "Production Tasks"}</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Order</th>
                <th>Task</th>
                <th>Status</th>
                <th>Workers</th>
                <th>Machines</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {(tasksQuery.data || []).map((t) => (
                <tr key={t.id}>
                  <td>{t.order_reference}</td>
                  <td>{t.task_name}</td>
                  <td><StatusBadge status={t.status} /></td>
                  <td>{t.assigned_worker_names.join(", ") || "—"}</td>
                  <td>{t.allocated_machine_names.join(", ") || "—"}</td>
                  <td className="flex-row">
                    {t.status !== "in_progress" && t.status !== "completed" && (
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => taskStatusMut.mutate({ taskId: t.id, status: "in_progress" })}
                      >
                        Start
                      </button>
                    )}
                    {t.status !== "completed" && (
                      <button
                        type="button"
                        className="btn-sm"
                        onClick={() => taskStatusMut.mutate({ taskId: t.id, status: "completed" })}
                      >
                        Complete
                      </button>
                    )}
                    {t.status !== "blocked" && t.status !== "completed" && (
                      <button
                        type="button"
                        className="btn-danger btn-sm"
                        onClick={() => taskStatusMut.mutate({ taskId: t.id, status: "blocked" })}
                      >
                        Block
                      </button>
                    )}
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
