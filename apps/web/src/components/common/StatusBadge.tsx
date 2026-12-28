export function StatusBadge({ status }: { status: string }) {
  const norm = status.toLowerCase();
  let cls = "badge";
  if (["confirmed", "completed", "available", "approved", "sent", "active", "optimal", "feasible"].includes(norm)) {
    cls = "badge badge-success";
  } else if (["under_review", "in_progress", "in_use", "pending_review", "submitted", "modified_approved"].includes(norm)) {
    cls = "badge badge-warn";
  } else if (["declined", "blocked", "maintenance", "unavailable", "rejected", "failed", "infeasible", "on_hold"].includes(norm)) {
    cls = "badge badge-danger";
  }
  return <span className={cls}>{status.replace(/_/g, " ")}</span>;
}
