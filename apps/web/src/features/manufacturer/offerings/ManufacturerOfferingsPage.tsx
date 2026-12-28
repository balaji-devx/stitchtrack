import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";
import { OfferingPublic } from "@/types/api";

export function ManufacturerOfferingsPage() {
  const qc = useQueryClient();
  const { data: offerings = [], isLoading } = useQuery({
    queryKey: ["manufacturer-offerings"],
    queryFn: manufacturerService.listOfferings,
  });

  const [name, setName] = useState("");
  const [category, setCategory] = useState("shirts");
  const [description, setDescription] = useState("");
  const [complexityTier, setComplexityTier] = useState<"low" | "medium" | "high">("medium");
  const [instructions, setInstructions] = useState("");
  const [fieldLabel, setFieldLabel] = useState("Fabric Type");
  const [previewOffering, setPreviewOffering] = useState<OfferingPublic | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const createMut = useMutation({
    mutationFn: () =>
      manufacturerService.createOffering({
        name,
        category,
        description,
        complexity_tier: complexityTier,
        instructions: instructions || undefined,
        is_active: true,
        options: [],
        required_fields: fieldLabel.trim()
          ? [
              {
                field_key: fieldLabel.trim().toLowerCase().replace(/[^a-z0-9]+/g, "_"),
                label: fieldLabel.trim(),
                field_type: "text",
                is_required: true,
                sort_order: 0,
              },
            ]
          : [],
      }),
    onSuccess: () => {
      setName("");
      setDescription("");
      setInstructions("");
      setFeedback("Offering created.");
      qc.invalidateQueries({ queryKey: ["manufacturer-offerings"] });
    },
  });

  const toggleActiveMut = useMutation({
    mutationFn: (off: OfferingPublic) =>
      manufacturerService.updateOffering(off.id, { is_active: !off.is_active }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["manufacturer-offerings"] }),
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    setFeedback(null);
    createMut.mutate();
  };

  return (
    <div>
      <h1>Company Offerings Management</h1>
      <p className="muted">
        Define garment types and required order request fields. StitchTrack does not store or display prices.
      </p>

      {feedback && <div className="alert alert-success">{feedback}</div>}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Create Garment Offering</h2>
        <form onSubmit={handleCreate}>
          <div className="grid grid-3">
            <div className="form-group">
              <label htmlFor="off-name">Offering Name</label>
              <input id="off-name" required value={name} onChange={(e) => setName(e.target.value)} />
            </div>
            <div className="form-group">
              <label htmlFor="off-cat">Category</label>
              <input id="off-cat" required value={category} onChange={(e) => setCategory(e.target.value)} />
            </div>
            <div className="form-group">
              <label htmlFor="off-comp">Complexity Tier</label>
              <select
                id="off-comp"
                value={complexityTier}
                onChange={(e) => setComplexityTier(e.target.value as "low" | "medium" | "high")}
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
              </select>
            </div>
          </div>
          <div className="form-group">
            <label htmlFor="off-desc">Description</label>
            <textarea id="off-desc" required rows={2} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <div className="grid grid-2">
            <div className="form-group">
              <label htmlFor="off-field">Primary Required Customer Field</label>
              <input id="off-field" value={fieldLabel} onChange={(e) => setFieldLabel(e.target.value)} />
            </div>
            <div className="form-group">
              <label htmlFor="off-instr">Customer Instructions</label>
              <input id="off-instr" value={instructions} onChange={(e) => setInstructions(e.target.value)} />
            </div>
          </div>
          <button type="submit" disabled={createMut.isPending}>
            {createMut.isPending ? "Saving..." : "Publish Offering"}
          </button>
        </form>
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Configured Offerings</h2>
        {isLoading ? (
          <p>Loading offerings...</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Category</th>
                  <th>Complexity</th>
                  <th>Required Fields</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {offerings.map((off) => (
                  <tr key={off.id}>
                    <td><strong>{off.name}</strong></td>
                    <td>{off.category}</td>
                    <td>{off.complexity_tier}</td>
                    <td>{off.required_fields.map((f) => f.label).join(", ") || "None"}</td>
                    <td><StatusBadge status={off.is_active ? "active" : "inactive"} /></td>
                    <td className="flex-row">
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => toggleActiveMut.mutate(off)}
                      >
                        {off.is_active ? "Deactivate" : "Activate"}
                      </button>
                      <button
                        type="button"
                        className="btn-secondary btn-sm"
                        onClick={() => setPreviewOffering(off)}
                      >
                        Preview Request Form
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {previewOffering && (
        <section className="card">
          <div className="space-between">
            <h3 style={{ margin: 0 }}>Customer Form Preview: {previewOffering.name}</h3>
            <button type="button" className="btn-secondary btn-sm" onClick={() => setPreviewOffering(null)}>
              Close Preview
            </button>
          </div>
          <p className="muted">{previewOffering.description}</p>
          <ul>
            <li>Quantity (required)</li>
            <li>Requested Completion Date (required)</li>
            {previewOffering.required_fields.map((f) => (
              <li key={f.id}>
                {f.label} ({f.field_type}) {f.is_required ? "[Required]" : "[Optional]"}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
