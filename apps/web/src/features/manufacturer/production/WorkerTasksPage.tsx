import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";
import { formatBusinessDateTime } from "@/utils/date";

export function WorkerTasksPage() {
  const qc = useQueryClient();
  const [noteByTask, setNoteByTask] = useState<Record<string, string>>({});
  const [blockerByTask, setBlockerByTask] = useState<Record<string, string>>({});
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const tasksQuery = useQuery({
    queryKey: ["my-assigned-tasks"],
    queryFn: () => manufacturerService.listTasks(undefined, true),
  });

  const tasks = tasksQuery.data || [];
  const selectedTask = tasks.find((t) => t.id === selectedTaskId) || tasks[0] || null;

  const permittedPhasesQuery = useQuery({
    queryKey: ["worker-permitted-phases", selectedTask?.order_id],
    queryFn: () => manufacturerService.getPermittedPhases(selectedTask!.order_id),
    enabled: Boolean(selectedTask?.order_id),
  });

  const taskMut = useMutation({
    mutationFn: ({
      taskId,
      status,
      note,
      blocker_reason,
    }: {
      taskId: string;
      status: string;
      note?: string;
      blocker_reason?: string;
    }) => manufacturerService.updateTaskProgress(taskId, { status, note, blocker_reason }),
    onSuccess: (updated) => {
      setError(null);
      setFeedback(`Task '${updated.task_name}' marked ${updated.status}.`);
      qc.invalidateQueries({ queryKey: ["my-assigned-tasks"] });
      qc.invalidateQueries({ queryKey: ["worker-dashboard-tasks"] });
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  const phaseMut = useMutation({
    mutationFn: ({ orderId, toPhaseId, reason }: { orderId: string; toPhaseId: string; reason?: string }) =>
      manufacturerService.transitionOrderPhase(orderId, toPhaseId, reason),
    onSuccess: (ev) => {
      setError(null);
      setFeedback(`Updated production phase to '${ev.to_phase_name}'.`);
      qc.invalidateQueries({ queryKey: ["worker-permitted-phases"] });
      qc.invalidateQueries({ queryKey: ["my-assigned-tasks"] });
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  return (
    <div>
      <h1>My Tasks</h1>
      <p className="muted">View tasks assigned to you, production instructions, blockers, and progress actions.</p>

      {feedback && <div className="alert alert-success">{feedback}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Assigned Task Queue</h2>
          {tasksQuery.isLoading ? (
            <p>Loading your tasks...</p>
          ) : tasks.length === 0 ? (
            <p className="muted">You currently have no assigned tasks.</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Task</th>
                    <th>Phase</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {tasks.map((t) => (
                    <tr key={t.id}>
                      <td><strong>{t.order_reference || "—"}</strong></td>
                      <td>{t.task_name}</td>
                      <td>{t.phase_name || t.task_type}</td>
                      <td><StatusBadge status={t.status} /></td>
                      <td>
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => setSelectedTaskId(t.id)}
                        >
                          Open
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Task Details &amp; Progress</h2>
          {!selectedTask ? (
            <p className="muted">Select an assigned task to view garment instructions and update progress.</p>
          ) : (
            <div>
              <div className="space-between">
                <strong>{selectedTask.task_name}</strong>
                <StatusBadge status={selectedTask.status} />
              </div>
              <p className="muted">
                Task Ref: <strong>{selectedTask.order_reference || "—"}</strong> &middot; Phase:{" "}
                <strong>{selectedTask.phase_name || selectedTask.task_type}</strong>
                {selectedTask.offering_name && <> &middot; Garment: {selectedTask.offering_name}</>}
                {selectedTask.order_quantity !== null && <> (Qty: {selectedTask.order_quantity})</>}
                <br />
                Est. Duration: {selectedTask.planned_duration_minutes} min
                {selectedTask.allocated_machine_names.length > 0 && (
                  <> &middot; Machine: {selectedTask.allocated_machine_names.join(", ")}</>
                )}
              </p>
              {selectedTask.actual_start_at && (
                <p className="muted">Started: {formatBusinessDateTime(selectedTask.actual_start_at)}</p>
              )}
              {selectedTask.blocker_reason && (
                <div className="alert alert-error">Blocker: {selectedTask.blocker_reason}</div>
              )}

              {selectedTask.work_instructions && (
                <div className="alert alert-info">
                  <strong>Work Instructions:</strong> {selectedTask.work_instructions}
                </div>
              )}

              {selectedTask.specifications && selectedTask.specifications.length > 0 && (
                <div style={{ marginBottom: "0.75rem" }}>
                  <strong>Garment Specifications:</strong>
                  <ul>
                    {selectedTask.specifications.map((s, i) => (
                      <li key={i}>
                        {s.label}: {s.value}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="form-group">
                <label htmlFor="worker-op-note">Operational Note</label>
                <input
                  id="worker-op-note"
                  placeholder="Optional operational note..."
                  value={noteByTask[selectedTask.id] || ""}
                  onChange={(e) => setNoteByTask((p) => ({ ...p, [selectedTask.id]: e.target.value }))}
                />
              </div>

              <div className="form-group">
                <label htmlFor="worker-blocker">Blocker Reason (if blocked)</label>
                <input
                  id="worker-blocker"
                  placeholder="Describe production blocker..."
                  value={blockerByTask[selectedTask.id] || ""}
                  onChange={(e) => setBlockerByTask((p) => ({ ...p, [selectedTask.id]: e.target.value }))}
                />
              </div>

              {selectedTask.status !== "completed" && (
                <div className="flex-row" style={{ marginBottom: "1rem" }}>
                  {selectedTask.status !== "in_progress" && (
                    <button
                      type="button"
                      className="btn-secondary btn-sm"
                      onClick={() =>
                        taskMut.mutate({
                          taskId: selectedTask.id,
                          status: "in_progress",
                          note: noteByTask[selectedTask.id],
                        })
                      }
                    >
                      Start Task
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn-sm"
                    onClick={() =>
                      taskMut.mutate({
                        taskId: selectedTask.id,
                        status: "completed",
                        note: noteByTask[selectedTask.id],
                      })
                    }
                  >
                    Complete Task
                  </button>
                  <button
                    type="button"
                    className="btn-danger btn-sm"
                    onClick={() =>
                      taskMut.mutate({
                        taskId: selectedTask.id,
                        status: "blocked",
                        blocker_reason: blockerByTask[selectedTask.id] || "Reported blocker",
                        note: noteByTask[selectedTask.id],
                      })
                    }
                  >
                    Report Blocker
                  </button>
                </div>
              )}

              {(permittedPhasesQuery.data || []).length > 0 && selectedTask.order_status === "active" && (
                <div>
                  <strong>Update Production Phase ({selectedTask.order_reference}):</strong>
                  <div className="flex-row" style={{ marginTop: "0.4rem" }}>
                    {(permittedPhasesQuery.data || []).map((phase) => (
                      <button
                        key={phase.id}
                        type="button"
                        className="btn-secondary btn-sm"
                        disabled={phaseMut.isPending}
                        onClick={() =>
                          phaseMut.mutate({
                            orderId: selectedTask.order_id,
                            toPhaseId: phase.id,
                            reason: noteByTask[selectedTask.id],
                          })
                        }
                      >
                        Move Phase &rarr; {phase.name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
