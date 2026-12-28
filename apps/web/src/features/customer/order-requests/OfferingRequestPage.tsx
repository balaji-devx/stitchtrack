import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { customerService } from "@/services/customerService";
import { CustomerOrderRequest, SpecificationEntry } from "@/types/api";

export function OfferingRequestPage() {
  const { offeringId = "" } = useParams();
  const { user } = useAuth();
  const { data: offering, isLoading, error } = useQuery({
    queryKey: ["public-offering", offeringId],
    queryFn: () => customerService.getOfferingDetail(offeringId),
    enabled: Boolean(offeringId),
  });

  const [quantity, setQuantity] = useState(25);
  const [requestedDate, setRequestedDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() + 7);
    return d.toISOString().slice(0, 10);
  });
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [instructions, setInstructions] = useState("");
  const [specValues, setSpecValues] = useState<Record<string, string>>({});
  const [selectedOptions, setSelectedOptions] = useState<Record<string, string>>({});
  const [attachmentFile, setAttachmentFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submittedRequest, setSubmittedRequest] = useState<CustomerOrderRequest | null>(null);

  useEffect(() => {
    if (user) {
      setCustomerName((prev) => prev || user.full_name);
      setCustomerPhone((prev) => prev || user.phone || "");
      setCustomerEmail((prev) => prev || user.email);
    }
  }, [user]);

  if (isLoading) return <div className="card">Loading offering details...</div>;
  if (error || !offering) {
    return <div className="alert alert-error">Offering not found or unavailable.</div>;
  }

  const optionGroups = Array.from(new Set(offering.options.map((o) => o.option_group)));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitError(null);
    setSubmitting(true);
    try {
      const specs: SpecificationEntry[] = offering.required_fields
        .map((f) => ({
          spec_key: f.field_key,
          spec_label: f.label,
          spec_value: (specValues[f.field_key] || "").trim(),
          selected_options_json: Object.keys(selectedOptions).length > 0 ? selectedOptions : undefined,
        }))
        .filter((s) => s.spec_value.length > 0);

      for (const f of offering.required_fields) {
        if (f.is_required && !specs.some((s) => s.spec_key === f.field_key)) {
          throw new Error(`Please provide required field: ${f.label}`);
        }
      }

      const created = await customerService.submitOrderRequest({
        offering_id: offering.id,
        quantity,
        requested_completion_date: requestedDate,
        customer_name: customerName,
        customer_phone: customerPhone,
        customer_email: customerEmail,
        additional_instructions: instructions || undefined,
        specifications: specs,
      });

      if (attachmentFile) {
        await customerService.uploadAttachment(created.id, attachmentFile);
      }

      setSubmittedRequest(created);
    } catch (err) {
      setSubmitError(err instanceof Error ? err.message : "Failed to submit order request");
    } finally {
      setSubmitting(false);
    }
  };

  if (submittedRequest) {
    const contact = submittedRequest.manufacturer_contact || offering.manufacturer_contact;
    return (
      <div className="card">
        <div className="alert alert-success">
          Order request submitted! Reference: <strong>{submittedRequest.request_reference}</strong>
        </div>
        <p>
          StitchTrack does not handle pricing or payments. Please contact the manufacturer directly to discuss
          pricing and finalise details before production confirmation.
        </p>
        {contact && (
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Manufacturer Contact</h3>
            <p>
              <strong>{contact.name}</strong>
              <br />
              Phone: <a href={`tel:${contact.phone}`}>{contact.phone}</a>
              <br />
              Email: <a href={`mailto:${contact.email}`}>{contact.email}</a>
            </p>
          </div>
        )}
        <div className="flex-row">
          <Link to="/customer/orders" className="btn">
            View My Requests &amp; Orders
          </Link>
          <Link to="/customer/offerings" className="btn btn-secondary">
            Browse Offerings
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 680, margin: "0 auto" }}>
      <div className="card">
        <div className="space-between">
          <h1 style={{ margin: 0 }}>{offering.name}</h1>
          <span className="badge">{offering.category}</span>
        </div>
        <p>{offering.description}</p>
        {offering.instructions && <div className="alert alert-info">{offering.instructions}</div>}

        {!user || user.subject_type !== "customer" ? (
          <div className="alert alert-info">
            Please <Link to="/customer/login">sign in or create a customer account</Link> to submit an order
            request.
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            {submitError && <div className="alert alert-error">{submitError}</div>}

            <div className="grid grid-2">
              <div className="form-group">
                <label htmlFor="req-qty">Quantity</label>
                <input
                  id="req-qty"
                  type="number"
                  min={1}
                  max={100000}
                  required
                  value={quantity}
                  onChange={(e) => setQuantity(Number(e.target.value))}
                />
              </div>
              <div className="form-group">
                <label htmlFor="req-date">Requested Completion Date</label>
                <input
                  id="req-date"
                  type="date"
                  required
                  value={requestedDate}
                  onChange={(e) => setRequestedDate(e.target.value)}
                />
              </div>
            </div>

            {optionGroups.map((group) => {
              const opts = offering.options.filter((o) => o.option_group === group);
              return (
                <div key={group} className="form-group">
                  <label htmlFor={`opt-${group}`}>Option: {group}</label>
                  <select
                    id={`opt-${group}`}
                    value={selectedOptions[group] || ""}
                    onChange={(e) =>
                      setSelectedOptions((prev) => ({ ...prev, [group]: e.target.value }))
                    }
                  >
                    <option value="">Select {group}...</option>
                    {opts.map((o) => (
                      <option key={o.id} value={o.value}>
                        {o.label}
                      </option>
                    ))}
                  </select>
                </div>
              );
            })}

            {offering.required_fields.map((field) => (
              <div key={field.id} className="form-group">
                <label htmlFor={`spec-${field.field_key}`}>
                  {field.label} {field.is_required ? "*" : ""}
                </label>
                {field.field_type === "select" && field.options_json ? (
                  <select
                    id={`spec-${field.field_key}`}
                    required={field.is_required}
                    value={specValues[field.field_key] || ""}
                    onChange={(e) =>
                      setSpecValues((prev) => ({ ...prev, [field.field_key]: e.target.value }))
                    }
                  >
                    <option value="">Select...</option>
                    {field.options_json.map((opt) => (
                      <option key={String(opt)} value={String(opt)}>
                        {String(opt)}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    id={`spec-${field.field_key}`}
                    type={field.field_type === "number" ? "number" : field.field_type === "date" ? "date" : "text"}
                    required={field.is_required}
                    value={specValues[field.field_key] || ""}
                    onChange={(e) =>
                      setSpecValues((prev) => ({ ...prev, [field.field_key]: e.target.value }))
                    }
                  />
                )}
              </div>
            ))}

            <div className="grid grid-2">
              <div className="form-group">
                <label htmlFor="c-name">Contact Name *</label>
                <input
                  id="c-name"
                  required
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                />
              </div>
              <div className="form-group">
                <label htmlFor="c-phone">Contact Phone *</label>
                <input
                  id="c-phone"
                  type="tel"
                  required
                  value={customerPhone}
                  onChange={(e) => setCustomerPhone(e.target.value)}
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="c-email">Contact Email *</label>
              <input
                id="c-email"
                type="email"
                required
                value={customerEmail}
                onChange={(e) => setCustomerEmail(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="c-ref-img">Optional Reference Image (PNG/JPEG/WEBP, max 5MB)</label>
              <input
                id="c-ref-img"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => setAttachmentFile(e.target.files?.[0] || null)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="c-notes">Additional Instructions</label>
              <textarea
                id="c-notes"
                rows={3}
                value={instructions}
                onChange={(e) => setInstructions(e.target.value)}
              />
            </div>

            <button type="submit" disabled={submitting}>
              {submitting ? "Submitting Request..." : "Submit Order Request"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
