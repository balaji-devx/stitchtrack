import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { customerService } from "@/services/customerService";
import { formatBusinessDate, formatBusinessDateTime } from "@/utils/date";

export function MyRequestsAndOrdersPage() {
  const requestsQuery = useQuery({
    queryKey: ["customer-requests"],
    queryFn: customerService.listMyRequests,
  });
  const ordersQuery = useQuery({
    queryKey: ["customer-orders"],
    queryFn: customerService.listMyOrders,
  });

  if (requestsQuery.isLoading || ordersQuery.isLoading) {
    return <div className="card">Loading your requests and orders...</div>;
  }

  const requests = requestsQuery.data || [];
  const orders = ordersQuery.data || [];

  return (
    <div>
      <h1>My Orders &amp; Requests</h1>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Confirmed Production Orders</h2>
        {orders.length === 0 ? (
          <p className="muted">No confirmed orders yet. Orders appear here after manufacturer confirmation.</p>
        ) : (
          <div className="grid grid-2">
            {orders.map((order) => (
              <div key={order.id} className="card" style={{ marginBottom: 0 }}>
                <div className="space-between">
                  <strong>{order.order_reference}</strong>
                  <StatusBadge status={order.current_phase_name} />
                </div>
                <p style={{ margin: "0.4rem 0" }}>
                  {order.offering_name} (Qty: {order.quantity})
                </p>
                <p className="muted" style={{ margin: "0.2rem 0 0.75rem" }}>
                  Est. Completion: {formatBusinessDateTime(order.estimated_completion_at)}
                </p>
                <Link to={`/customer/orders/${order.id}`} className="btn btn-sm">
                  Track Order Progress
                </Link>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Order Requests</h2>
        {requests.length === 0 ? (
          <p className="muted">
            You have not submitted any requests yet.{" "}
            <Link to="/customer/offerings">Browse offerings</Link>.
          </p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Offering</th>
                  <th>Qty</th>
                  <th>Requested Date</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {requests.map((req) => (
                  <tr key={req.id}>
                    <td>{req.request_reference}</td>
                    <td>{req.offering_name}</td>
                    <td>{req.quantity}</td>
                    <td>{formatBusinessDate(req.requested_completion_date)}</td>
                    <td>
                      <StatusBadge status={req.status} />
                    </td>
                    <td>
                      {req.confirmed_order_id ? (
                        <Link to={`/customer/orders/${req.confirmed_order_id}`} className="btn btn-sm">
                          Track {req.confirmed_order_reference}
                        </Link>
                      ) : (
                        <span className="muted">Awaiting confirmation</span>
                      )}
                    </td>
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
