import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { StatusBadge } from "@/components/common/StatusBadge";
import { customerService } from "@/services/customerService";
import { isWebPushSupported, pushService } from "@/services/pushService";
import { formatBusinessDateTime } from "@/utils/date";

export function OrderTrackingPage() {
  const { orderId = "" } = useParams();
  const [pushMessage, setPushMessage] = useState<string | null>(null);
  const [enablingPush, setEnablingPush] = useState(false);

  const { data: tracking, isLoading, error } = useQuery({
    queryKey: ["customer-order-tracking", orderId],
    queryFn: () => customerService.getOrderTracking(orderId),
    enabled: Boolean(orderId),
  });

  const handleEnablePush = async () => {
    setEnablingPush(true);
    setPushMessage(null);
    try {
      const res = await pushService.subscribeCustomerPush();
      if (res.status === "enabled") {
        setPushMessage("Push notifications enabled. You will be notified when this order moves to a new phase.");
      } else if (res.status === "denied") {
        setPushMessage("Browser notification permission was denied. You can still track all updates directly on this page.");
      } else if (res.status === "unsupported") {
        setPushMessage("Web Push notifications are not supported by this browser.");
      } else {
        setPushMessage("Push notifications are not configured on the server yet; tracking updates remain available here.");
      }
    } catch (err) {
      setPushMessage(err instanceof Error ? err.message : "Could not enable push notifications.");
    } finally {
      setEnablingPush(false);
    }
  };

  if (isLoading) return <div className="card">Loading order tracking...</div>;
  if (error || !tracking) {
    return (
      <div className="alert alert-error">
        Unable to load tracking details: {error instanceof Error ? error.message : "Not found"}
      </div>
    );
  }

  const pushSupported = isWebPushSupported();
  const permissionState = pushSupported ? window.Notification.permission : "unsupported";

  return (
    <div style={{ maxWidth: 760, margin: "0 auto" }}>
      <div className="space-between" style={{ marginBottom: "0.75rem" }}>
        <Link to="/customer/orders" className="btn btn-secondary btn-sm">
          &larr; Back to My Orders
        </Link>
        <span className="muted">Last updated: {formatBusinessDateTime(tracking.last_updated_at)}</span>
      </div>

      <section className="card">
        <div className="space-between">
          <div>
            <h1 style={{ margin: 0 }}>Order {tracking.order_reference}</h1>
            <p style={{ margin: "0.25rem 0 0" }}>
              {tracking.offering_name} &middot; Quantity: {tracking.quantity}
            </p>
          </div>
          <StatusBadge status={tracking.current_phase_name} />
        </div>

        <div className="grid grid-2" style={{ marginTop: "1rem" }}>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-label">Current Production Phase</div>
            <div style={{ fontSize: "1.2rem", fontWeight: 700 }}>{tracking.current_phase_name}</div>
          </div>
          <div className="card" style={{ marginBottom: 0 }}>
            <div className="stat-label">Estimated Completion Date</div>
            <div style={{ fontSize: "1.2rem", fontWeight: 700 }}>
              {formatBusinessDateTime(tracking.estimated_completion_at)}
            </div>
          </div>
        </div>
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Production Phase Timeline</h2>
        <ul className="timeline">
          {tracking.phase_timeline.map((phase) => (
            <li key={phase.phase_id} className={`timeline-item ${phase.state}`}>
              <div>
                <strong>{phase.label}</strong>
                {phase.completed_at && (
                  <div className="muted" style={{ fontSize: "0.8rem" }}>
                    {formatBusinessDateTime(phase.completed_at)}
                  </div>
                )}
              </div>
              <StatusBadge status={phase.state} />
            </li>
          ))}
        </ul>
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Machines Allocated to Your Order</h2>
        {tracking.allocated_machines.length === 0 ? (
          <p className="muted">Machines have not been allocated to this order yet.</p>
        ) : (
          <ul>
            {tracking.allocated_machines.map((m, idx) => (
              <li key={`${m.machine_name}-${idx}`}>
                <strong>{m.machine_name}</strong> ({m.machine_type.replace(/_/g, " ")})
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Phase Update Notifications</h2>
        <p className="muted">
          Receive a browser notification whenever this order moves to a new customer-visible production phase.
        </p>
        {pushSupported ? (
          permissionState === "granted" ? (
            <div className="flex-row">
              <span className="badge badge-success">Notifications enabled</span>
              <button type="button" className="btn btn-secondary btn-sm" onClick={handleEnablePush} disabled={enablingPush}>
                Refresh Device Registration
              </button>
            </div>
          ) : permissionState === "denied" ? (
            <div className="alert alert-info" style={{ marginBottom: 0 }}>
              Browser notifications are currently blocked. You can still view the latest live status here anytime.
            </div>
          ) : (
            <button type="button" onClick={handleEnablePush} disabled={enablingPush}>
              {enablingPush ? "Enabling..." : "Enable Phase Notifications"}
            </button>
          )
        ) : (
          <div className="alert alert-info" style={{ marginBottom: 0 }}>
            Web Push notifications are unavailable on this browser. This page remains your live tracking source.
          </div>
        )}
        {pushMessage && (
          <div className="alert alert-info" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
            {pushMessage}
          </div>
        )}
      </section>
    </div>
  );
}
