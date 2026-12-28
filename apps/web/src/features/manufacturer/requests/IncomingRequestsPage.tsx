import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";
import { ManufacturerOrderRequest } from "@/types/api";
import { formatBusinessDate } from "@/utils/date";

export function IncomingRequestsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<ManufacturerOrderRequest | null>(null);
  const [notes, setNotes] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);

  const { data: requests = [], isLoading } = useQuery({
    queryKey: ["manufacturer-requests", statusFilter],
    queryFn: () => manufacturerService.listRequests(statusFilter || undefined),
  });

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["manufacturer-requests"] });
    qc.invalidateQueries({ queryKey: ["manufacturer-orders"] });
    qc.invalidateQueries({ queryKey: ["manufacturer-dashboard"] });
  };

  const reviewMut = useMutation({
    mutationFn: (id: string) => manufacturerService.markUnderReview(id, notes),
    onSuccess: (updated) => {
      setSelected(updated);
      setFeedback("Marked under manufacturer review.");
      refresh();
    },
  });

  const confirmMut = useMutation({
    mutationFn: (id: string) => manufacturerService.confirmRequest(id, notes),
    onSuccess: (updated) => {
      setSelected(updated);
      setFeedback(`Order confirmed as ${updated.confirmed_order_reference}.`);
      refresh();
    },
  });

  const declineMut = useMutation({
    mutationFn: (id: string) => manufacturerService.declineRequest(id, notes),
    onSuccess: (updated) => {
      setSelected(updated);
      setFeedback("Order request declined.");
      refresh();
    },
  });

  return (
    <div>
      <h1>Incoming Order Requests</h1>
      <p className="muted">
        Discuss pricing directly with customers outside StitchTrack before confirming production orders.
      </p>

      {feedback && <div className="alert alert-success">{feedback}</div>}

      <div className="card">
        <div className="form-group" style={{ maxWidth: 260, marginBottom: 0 }}>
          <label htmlFor="req-status-filter">Filter by Status</label>
          <select
            id="req-status-filter"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All requests</option>
            <option value="submitted">Submitted</option>
            <option value="under_review">Under review</option>
            <option value="confirmed">Confirmed</option>
            <option value="declined">Declined</option>
          </select>
        </div>
      </div>

      <div className="grid grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Request Queue</h2>
          {isLoading ? (
            <p>Loading requests...</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Ref</th>
                    <th>Customer</th>
                    <th>Offering (Qty)</th>
                    <th>Deadline</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {requests.map((r) => (
                    <tr
                      key={r.id}
                      style={{ cursor: "pointer" }}
                      onClick={() => {
                        setSelected(r);
                        setNotes(r.internal_review_notes || "");
                        setFeedback(null);
                      }}
                    >
                      <td><strong>{r.request_reference}</strong></td>
                      <td>{r.customer_name}</td>
                      <td>{r.offering_name} ({r.quantity})</td>
                      <td>{formatBusinessDate(r.requested_completion_date)}</td>
                      <td><StatusBadge status={r.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Request Detail</h2>
          {!selected ? (
            <p className="muted">Select a request from the queue to review specifications and take action.</p>
          ) : (
            <div>
              <p>
                <strong>{selected.request_reference}</strong> &middot; <StatusBadge status={selected.status} />
              </p>
              <p>
                <strong>Offering:</strong> {selected.offering_name} (Qty: {selected.quantity})
                <br />
                <strong>Requested Completion:</strong> {formatBusinessDate(selected.requested_completion_date)}
                <br />
                <strong>Customer:</strong> {selected.customer_name} (
                <a href={`tel:${selected.customer_phone}`}>{selected.customer_phone}</a>,{" "}
                <a href={`mailto:${selected.customer_email}`}>{selected.customer_email}</a>)
              </p>

              {selected.specifications.length > 0 && (
                <div>
                  <strong>Specifications:</strong>
                  <ul>
                    {selected.specifications.map((s, idx) => (
                      <li key={idx}>
                        {s.spec_label}: {s.spec_value}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {selected.additional_instructions && (
                <p>
                  <strong>Instructions:</strong> {selected.additional_instructions}
                </p>
              )}

              <div className="form-group">
                <label htmlFor="req-notes">Internal Review Notes (not visible to customer)</label>
                <textarea
                  id="req-notes"
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>

              {selected.status !== "confirmed" && selected.status !== "declined" && (
                <div className="flex-row">
                  <button
                    type="button"
                    className="btn-secondary"
                    onClick={() => reviewMut.mutate(selected.id)}
                    disabled={reviewMut.isPending}
                  >
                    Mark Under Review
                  </button>
                  <button
                    type="button"
                    onClick={() => confirmMut.mutate(selected.id)}
                    disabled={confirmMut.isPending}
                  >
                    Confirm Order
                  </button>
                  <button
                    type="button"
                    className="btn-danger"
                    onClick={() => declineMut.mutate(selected.id)}
                    disabled={declineMut.isPending}
                  >
                    Decline
                  </button>
                </div>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
