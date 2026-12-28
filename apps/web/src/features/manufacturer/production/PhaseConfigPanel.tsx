import React, { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { manufacturerService } from "@/services/manufacturerService";
import { ProductionWorkflow, WorkflowPhase } from "@/types/api";

export function PhaseConfigPanel({ workflow }: { workflow: ProductionWorkflow }) {
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const [phases, setPhases] = useState<WorkflowPhase[]>(workflow.phases);
  const [newCode, setNewCode] = useState("");
  const [newName, setNewName] = useState("");
  const [newCustomerLabel, setNewCustomerLabel] = useState("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    setPhases(workflow.phases);
  }, [workflow]);

  const saveMut = useMutation({
    mutationFn: (nextPhases: WorkflowPhase[]) =>
      manufacturerService.updateWorkflow(workflow.id, {
        name: workflow.name,
        description: workflow.description,
        phases: nextPhases.map((p) => ({
          id: p.id,
          code: p.code,
          name: p.name,
          customer_label: p.customer_label,
          sequence_order: p.sequence_order,
          is_customer_visible: p.is_customer_visible,
          is_optional: p.is_optional,
          is_repeatable: p.is_repeatable,
          is_terminal: p.is_terminal,
          expected_baseline_hours: p.expected_baseline_hours,
          requires_machine: p.requires_machine,
          required_machine_type: p.required_machine_type,
          required_skill_code: p.required_skill_code,
          is_active: p.is_active,
        })),
        transitions: workflow.transitions.map((t) => ({
          from_phase_code: t.from_phase_code,
          to_phase_code: t.to_phase_code,
        })),
      }),
    onSuccess: () => {
      setSavedMsg("Production workflow phases updated.");
      qc.invalidateQueries({ queryKey: ["default-workflow"] });
    },
  });

  const handleAddPhase = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCode.trim() || !newName.trim()) return;
    const nextOrder = phases.length + 1;
    const added: WorkflowPhase = {
      id: `temp-${Date.now()}`,
      workflow_id: workflow.id,
      code: newCode.trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_"),
      name: newName.trim(),
      customer_label: (newCustomerLabel || newName).trim(),
      sequence_order: nextOrder,
      is_customer_visible: true,
      is_optional: false,
      is_repeatable: false,
      is_terminal: false,
      expected_baseline_hours: 4.0,
      requires_machine: false,
      required_machine_type: null,
      required_skill_code: null,
      is_active: true,
    };
    const updated = [...phases, added];
    setPhases(updated);
    setNewCode("");
    setNewName("");
    setNewCustomerLabel("");
    saveMut.mutate(updated);
  };

  return (
    <section className="card">
      <div className="space-between">
        <h2 style={{ margin: 0 }}>Production Phase Configuration</h2>
        <button type="button" className="btn-secondary btn-sm" onClick={() => setOpen((v) => !v)}>
          {open ? "Hide Phase Configuration" : "Configure Phases"}
        </button>
      </div>
      {open && (
        <div style={{ marginTop: "1rem" }}>
          {savedMsg && <div className="alert alert-success">{savedMsg}</div>}
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Phase Name</th>
                  <th>Customer Label</th>
                  <th>Visible</th>
                  <th>Baseline Hrs</th>
                  <th>Active</th>
                </tr>
              </thead>
              <tbody>
                {phases.map((p, idx) => (
                  <tr key={p.code}>
                    <td>
                      <input
                        type="number"
                        style={{ width: 65 }}
                        value={p.sequence_order}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, sequence_order: Number(e.target.value) };
                          setPhases(copy);
                        }}
                      />
                    </td>
                    <td>
                      <input
                        value={p.name}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, name: e.target.value };
                          setPhases(copy);
                        }}
                      />
                    </td>
                    <td>
                      <input
                        value={p.customer_label}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, customer_label: e.target.value };
                          setPhases(copy);
                        }}
                      />
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        style={{ width: "auto" }}
                        checked={p.is_customer_visible}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, is_customer_visible: e.target.checked };
                          setPhases(copy);
                        }}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        step="0.5"
                        min="0.5"
                        style={{ width: 80 }}
                        value={p.expected_baseline_hours}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, expected_baseline_hours: Number(e.target.value) };
                          setPhases(copy);
                        }}
                      />
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        style={{ width: "auto" }}
                        checked={p.is_active}
                        onChange={(e) => {
                          const copy = [...phases];
                          copy[idx] = { ...p, is_active: e.target.checked };
                          setPhases(copy);
                        }}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: "0.75rem" }}>
            <button type="button" onClick={() => saveMut.mutate(phases)} disabled={saveMut.isPending}>
              Save Phase Configuration
            </button>
          </div>

          <form onSubmit={handleAddPhase} className="grid grid-4" style={{ marginTop: "1rem" }}>
            <input placeholder="Phase code (e.g. embroidery)" value={newCode} onChange={(e) => setNewCode(e.target.value)} required />
            <input placeholder="Phase name" value={newName} onChange={(e) => setNewName(e.target.value)} required />
            <input placeholder="Customer label" value={newCustomerLabel} onChange={(e) => setNewCustomerLabel(e.target.value)} />
            <button type="submit" className="btn-secondary">Add Phase</button>
          </form>
        </div>
      )}
    </section>
  );
}
