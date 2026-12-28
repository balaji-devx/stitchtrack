import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDate, formatBusinessDateTime } from "@/utils/date";

export function OptimisationWorkspacePage() {
  const qc = useQueryClient();
  const [selectedOrderIds, setSelectedOrderIds] = useState<string[]>([]);
  const [decisionReason, setDecisionReason] = useState("Approved recommended production schedule");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const ordersQuery = useQuery({
    queryKey: ["manufacturer-orders", "active"],
    queryFn: () => manufacturerService.listOrders({ status: "active" }),
  });

  const recsQuery = useQuery({
    queryKey: ["optimisation-recommendations"],
    queryFn: manufacturerService.listRecommendations,
  });

  const modelsQuery = useQuery({
    queryKey: ["ml-models"],
    queryFn: manufacturerService.listModels,
  });

  const generateMut = useMutation({
    mutationFn: () => manufacturerService.generateSchedule(selectedOrderIds, true),
    onSuccess: () => {
      setError(null);
      setFeedback("Generated CP-SAT schedule recommendation. Review and approve or reject below.");
      qc.invalidateQueries({ queryKey: ["optimisation-recommendations"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const approveMut = useMutation({
    mutationFn: (recId: string) => manufacturerService.approveRecommendation(recId, decisionReason, []),
    onSuccess: () => {
      setError(null);
      setFeedback("Schedule approved! Live worker/machine assignments and order estimates updated.");
      qc.invalidateQueries({ queryKey: ["optimisation-recommendations"] });
      qc.invalidateQueries({ queryKey: ["manufacturer-orders"] });
      qc.invalidateQueries({ queryKey: ["all-tasks"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const rejectMut = useMutation({
    mutationFn: (recId: string) => manufacturerService.rejectRecommendation(recId, "Rejected by supervisor/manager"),
    onSuccess: () => {
      setError(null);
      setFeedback("Recommendation rejected. Live production assignments were not altered.");
      qc.invalidateQueries({ queryKey: ["optimisation-recommendations"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const trainMut = useMutation({
    mutationFn: (includeDemo: boolean) => manufacturerService.trainModel(includeDemo),
    onSuccess: (m) => {
      setError(null);
      setFeedback(`Trained model ${m.model_version} (${m.algorithm}) using ${m.sample_count} records [${m.data_source}].`);
      qc.invalidateQueries({ queryKey: ["ml-models"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const toggleOrder = (id: string) => {
    setSelectedOrderIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const activeOrders = ordersQuery.data || [];
  const recs = recsQuery.data || [];
  const models = modelsQuery.data || [];

  return (
    <div>
      <h1>Production Scheduling &amp; ML Optimisation</h1>
      <p className="muted">
        ML estimates task durations (or uses a clearly labelled baseline fallback); OR-Tools CP-SAT proposes a
        constraint-checked schedule. No live assignments change without human approval.
      </p>

      {feedback && <div className="alert alert-success">{feedback}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>1. Select Active Orders to Schedule</h2>
        {activeOrders.length === 0 ? (
          <p className="muted">No active confirmed orders available.</p>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Select</th>
                    <th>Order</th>
                    <th>Offering (Qty)</th>
                    <th>Phase</th>
                    <th>Requested Deadline</th>
                    <th>Current Estimate</th>
                  </tr>
                </thead>
                <tbody>
                  {activeOrders.map((o) => (
                    <tr key={o.id}>
                      <td>
                        <input
                          type="checkbox"
                          style={{ width: "auto" }}
                          checked={selectedOrderIds.includes(o.id)}
                          onChange={() => toggleOrder(o.id)}
                          aria-label={`Select ${o.order_reference}`}
                        />
                      </td>
                      <td><strong>{o.order_reference}</strong></td>
                      <td>{o.offering_name} ({o.quantity})</td>
                      <td>{o.current_phase_name}</td>
                      <td>{formatBusinessDate(o.requested_completion_date)}</td>
                      <td>{formatBusinessDateTime(o.estimated_completion_at)} ({o.estimate_source})</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div style={{ marginTop: "0.75rem" }}>
              <button
                type="button"
                disabled={selectedOrderIds.length === 0 || generateMut.isPending}
                onClick={() => generateMut.mutate()}
              >
                {generateMut.isPending ? "Solving Schedule..." : "Generate Schedule Recommendation"}
              </button>
            </div>
          </>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>2. Schedule Recommendations (Human Approval Required)</h2>
        {recs.length === 0 ? (
          <p className="muted">No recommendations generated yet.</p>
        ) : (
          recs.map((rec) => (
            <div key={rec.id} className="card">
              <div className="space-between">
                <div>
                  <strong>Solver: {rec.solver_status}</strong> &middot;{" "}
                  <StatusBadge status={rec.is_deadline_feasible ? "feasible" : "infeasible"} /> &middot;{" "}
                  <StatusBadge status={rec.status} />
                </div>
                <span className="muted">Est. Completion: {formatBusinessDateTime(rec.estimated_completion_at)}</span>
              </div>

              {rec.infeasibility_reason && (
                <div className="alert alert-error" style={{ marginTop: "0.5rem" }}>
                  {rec.infeasibility_reason}
                </div>
              )}

              {rec.assignments.length > 0 && (
                <div className="table-wrap" style={{ marginTop: "0.5rem" }}>
                  <table>
                    <thead>
                      <tr>
                        <th>Order</th>
                        <th>Task</th>
                        <th>Worker</th>
                        <th>Machine</th>
                        <th>Planned Start</th>
                        <th>Planned End</th>
                        <th>Est.</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rec.assignments.map((a) => (
                        <tr key={a.id}>
                          <td>{a.order_reference}</td>
                          <td>{a.task_name}</td>
                          <td>{a.worker_name || "—"}</td>
                          <td>{a.machine_name || "Manual / No machine"}</td>
                          <td>{formatBusinessDateTime(a.planned_start_at)}</td>
                          <td>{formatBusinessDateTime(a.planned_end_at)}</td>
                          <td>{a.duration_minutes}m ({a.estimation_source})</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {rec.alternatives_json.length > 0 && (
                <div style={{ marginTop: "0.5rem" }}>
                  <strong>Alternative Schedules Compared:</strong>
                  <ul>
                    {rec.alternatives_json.map((alt, idx) => (
                      <li key={idx}>
                        <strong>{alt.label}:</strong> {alt.is_deadline_feasible ? "Feasible" : "Tight/Late"} — Est.{" "}
                        {formatBusinessDateTime(alt.estimated_completion_at)} ({alt.summary})
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {rec.status === "pending_review" && (
                <div className="flex-row" style={{ marginTop: "0.75rem" }}>
                  <input
                    style={{ maxWidth: 320 }}
                    aria-label="Approval reason"
                    value={decisionReason}
                    onChange={(e) => setDecisionReason(e.target.value)}
                  />
                  {rec.assignments.length > 0 && (
                    <button type="button" onClick={() => approveMut.mutate(rec.id)} disabled={approveMut.isPending}>
                      Approve &amp; Apply Schedule
                    </button>
                  )}
                  <button type="button" className="btn-danger" onClick={() => rejectMut.mutate(rec.id)} disabled={rejectMut.isPending}>
                    Reject
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </section>

      <section className="card">
        <div className="space-between" style={{ marginBottom: "0.75rem" }}>
          <h2 style={{ margin: 0 }}>3. Duration Estimation Model Status &amp; Evaluation</h2>
          <div className="flex-row">
            <button type="button" className="btn-secondary btn-sm" onClick={() => trainMut.mutate(false)} disabled={trainMut.isPending}>
              Train on Production Records
            </button>
            <button type="button" className="btn-secondary btn-sm" onClick={() => trainMut.mutate(true)} disabled={trainMut.isPending}>
              Train with Synthetic Demo Records
            </button>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Version</th>
                <th>Algorithm</th>
                <th>Status</th>
                <th>Source</th>
                <th>Samples</th>
                <th>Chronological Evaluation</th>
                <th>Limitations</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => (
                <tr key={m.id}>
                  <td><strong>{m.model_version}</strong></td>
                  <td>{m.algorithm}</td>
                  <td><StatusBadge status={m.status} /></td>
                  <td>{m.data_source}</td>
                  <td>{m.sample_count}</td>
                  <td>
                    {m.evaluations.length === 0
                      ? "Baseline (no ML evaluation)"
                      : m.evaluations
                          .map((e) => `MAE ${e.mae_minutes}m, RMSE ${e.rmse_minutes}m (n=${e.validation_sample_count})`)
                          .join("; ")}
                  </td>
                  <td>{m.limitations || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
