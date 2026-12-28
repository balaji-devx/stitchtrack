import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";

export function CustomersPage() {
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [notesDraft, setNotesDraft] = useState("");

  const { data: customers = [], isLoading } = useQuery({
    queryKey: ["manufacturer-customers", search],
    queryFn: () => manufacturerService.listCustomers(search || undefined),
  });

  const detailQuery = useQuery({
    queryKey: ["manufacturer-customer-detail", selectedId],
    queryFn: () => manufacturerService.getCustomerDetail(selectedId!),
    enabled: Boolean(selectedId),
  });

  const saveNotesMut = useMutation({
    mutationFn: () => manufacturerService.updateCustomerNotes(selectedId!, { internal_notes: notesDraft }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["manufacturer-customers"] });
      qc.invalidateQueries({ queryKey: ["manufacturer-customer-detail", selectedId] });
    },
  });

  return (
    <div>
      <h1>Customer Directory</h1>

      <div className="card">
        <div className="form-group" style={{ maxWidth: 360, marginBottom: 0 }}>
          <label htmlFor="cust-search">Search Customers</label>
          <input
            id="cust-search"
            placeholder="Name, email, phone, or company..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div className="grid grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Customers</h2>
          {isLoading ? (
            <p>Loading customers...</p>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Phone</th>
                    <th>Email</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {customers.map((c) => (
                    <tr key={c.id}>
                      <td>
                        <strong>{c.full_name}</strong>
                        {c.company_name && <div className="muted">{c.company_name}</div>}
                      </td>
                      <td>{c.phone}</td>
                      <td>{c.email}</td>
                      <td>
                        <button
                          type="button"
                          className="btn-secondary btn-sm"
                          onClick={() => {
                            setSelectedId(c.id);
                            setNotesDraft(c.internal_notes || "");
                          }}
                        >
                          View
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
          <h2 style={{ marginTop: 0 }}>Customer Detail &amp; History</h2>
          {!selectedId ? (
            <p className="muted">Select a customer to view contact details, internal notes, and order history.</p>
          ) : detailQuery.isLoading || !detailQuery.data ? (
            <p>Loading customer details...</p>
          ) : (
            <div>
              <p>
                <strong>{detailQuery.data.customer.full_name}</strong> ({detailQuery.data.customer.company_name || "Individual"})
                <br />
                Phone: <a href={`tel:${detailQuery.data.customer.phone}`}>{detailQuery.data.customer.phone}</a>
                <br />
                Email: <a href={`mailto:${detailQuery.data.customer.email}`}>{detailQuery.data.customer.email}</a>
              </p>

              <div className="form-group">
                <label htmlFor="cust-internal-notes">Manufacturer-Only Internal Notes</label>
                <textarea
                  id="cust-internal-notes"
                  rows={3}
                  value={notesDraft}
                  onChange={(e) => setNotesDraft(e.target.value)}
                />
              </div>
              <button type="button" onClick={() => saveNotesMut.mutate()} disabled={saveNotesMut.isPending}>
                Save Notes
              </button>

              <h3>Order History</h3>
              {detailQuery.data.orders.length === 0 ? (
                <p className="muted">No confirmed orders yet.</p>
              ) : (
                <ul>
                  {detailQuery.data.orders.map((o) => (
                    <li key={o.id}>
                      <Link to={`/manufacturer/orders/${o.id}`}>{o.order_reference}</Link> — {o.offering_name} (
                      <StatusBadge status={o.current_phase_name} />)
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
