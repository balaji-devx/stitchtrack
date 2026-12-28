import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { customerService } from "@/services/customerService";

export function OfferingsListPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["public-offerings"],
    queryFn: customerService.listActiveOfferings,
  });

  if (isLoading) return <div className="card">Loading garment offerings...</div>;
  if (error) return <div className="alert alert-error">Failed to load offerings: {error.message}</div>;

  const offerings = data || [];
  const contact = offerings[0]?.manufacturer_contact;

  return (
    <div>
      <div className="space-between" style={{ marginBottom: "1rem" }}>
        <div>
          <h1 style={{ margin: 0 }}>Garment Offerings</h1>
          <p className="muted" style={{ margin: "0.25rem 0 0" }}>
            Select a garment service below to submit an order request. Pricing is discussed directly with the manufacturer.
          </p>
        </div>
        {contact && (
          <div className="card" style={{ margin: 0, padding: "0.65rem 0.9rem" }}>
            <strong>{contact.name}</strong>
            <div className="flex-row" style={{ marginTop: "0.25rem" }}>
              <a href={`tel:${contact.phone}`}>{contact.phone}</a>
              <span>·</span>
              <a href={`mailto:${contact.email}`}>{contact.email}</a>
            </div>
          </div>
        )}
      </div>

      {offerings.length === 0 ? (
        <div className="card">No active garment offerings are currently published.</div>
      ) : (
        <div className="grid grid-2">
          {offerings.map((off) => (
            <article key={off.id} className="card">
              <div className="space-between">
                <h2 style={{ margin: 0, fontSize: "1.15rem" }}>{off.name}</h2>
                <span className="badge">{off.category}</span>
              </div>
              <p>{off.description}</p>
              {off.options.length > 0 && (
                <p className="muted">
                  <strong>Available options:</strong>{" "}
                  {off.options.map((o) => `${o.option_group}: ${o.label}`).join(", ")}
                </p>
              )}
              {off.required_fields.length > 0 && (
                <p className="muted">
                  <strong>Required specifications:</strong>{" "}
                  {off.required_fields.map((f) => f.label).join(", ")}
                </p>
              )}
              <Link to={`/customer/offerings/${off.id}/request`} className="btn">
                View Details &amp; Request Order
              </Link>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
