import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { customerService } from "@/services/customerService";
import { isWebPushSupported, pushService } from "@/services/pushService";
import { formatBusinessDateTime } from "@/utils/date";

export function NotificationsPage() {
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const { data: history, isLoading } = useQuery({
    queryKey: ["customer-notifications"],
    queryFn: customerService.listNotifications,
  });

  const supported = isWebPushSupported();
  const permission = supported ? window.Notification.permission : "unsupported";

  const handleEnable = async () => {
    try {
      const res = await pushService.subscribeCustomerPush();
      setStatusMsg(`Push subscription status: ${res.status}`);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to enable push");
    }
  };

  const handleDisable = async () => {
    await pushService.unsubscribeCustomerPush();
    setStatusMsg("Unsubscribed this browser from push notifications.");
  };

  return (
    <div style={{ maxWidth: 720, margin: "0 auto" }}>
      <h1>Production Notifications</h1>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Browser Push Preferences</h2>
        <p className="muted">
          Notifications alert you when an order enters a new customer-visible production phase.
        </p>
        <p>
          Browser support: <strong>{supported ? "Supported" : "Unsupported"}</strong> | Permission:{" "}
          <strong>{permission}</strong>
        </p>
        {supported && (
          <div className="flex-row">
            <button type="button" onClick={handleEnable}>
              Enable Push Notifications
            </button>
            <button type="button" className="btn-secondary" onClick={handleDisable}>
              Disable on This Device
            </button>
          </div>
        )}
        {statusMsg && (
          <div className="alert alert-info" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
            {statusMsg}
          </div>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Notification History</h2>
        {isLoading ? (
          <p>Loading notification history...</p>
        ) : !history || history.length === 0 ? (
          <p className="muted">No phase notifications recorded yet.</p>
        ) : (
          <ul className="timeline">
            {history.map((item) => (
              <li key={item.id} className="timeline-item">
                <div>
                  <strong>{item.title}</strong>
                  <div>{item.body}</div>
                  <div className="muted">{formatBusinessDateTime(item.created_at)}</div>
                </div>
                <Link to={item.target_url} className="btn btn-sm">
                  View Order
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
