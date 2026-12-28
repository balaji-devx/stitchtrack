import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "@/components/common/StatusBadge";
import { manufacturerService } from "@/services/manufacturerService";

export function MachinesPage() {
  const qc = useQueryClient();
  const machinesQuery = useQuery({ queryKey: ["machines"], queryFn: manufacturerService.listMachines });
  const tasksQuery = useQuery({ queryKey: ["all-tasks"], queryFn: () => manufacturerService.listTasks() });

  const [mCode, setMCode] = useState("");
  const [mName, setMName] = useState("");
  const [mType, setMType] = useState("sewing_machine");
  const [mLoc, setMLoc] = useState("");

  const [allocTaskId, setAllocTaskId] = useState("");
  const [allocMachineId, setAllocMachineId] = useState("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const createMut = useMutation({
    mutationFn: () =>
      manufacturerService.createMachine({
        machine_code: mCode,
        name: mName,
        machine_type: mType,
        location: mLoc || undefined,
        capabilities: [{ capability_code: mType, capability_name: mType.replace(/_/g, " ") }],
      }),
    onSuccess: () => {
      setMCode("");
      setMName("");
      setMLoc("");
      setError(null);
      setFeedback("Machine added to register.");
      qc.invalidateQueries({ queryKey: ["machines"] });
    },
    onError: (err: Error) => setError(err.message),
  });

  const statusMut = useMutation({
    mutationFn: ({ id, availability_status }: { id: string; availability_status: string }) =>
      manufacturerService.updateMachine(id, { availability_status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["machines"] }),
  });

  const allocMut = useMutation({
    mutationFn: () =>
      manufacturerService.allocateMachineToTask({
        task_id: allocTaskId,
        machine_id: allocMachineId,
      }),
    onSuccess: () => {
      setError(null);
      setFeedback("Machine allocated to production task.");
      qc.invalidateQueries({ queryKey: ["machines"] });
      qc.invalidateQueries({ queryKey: ["all-tasks"] });
    },
    onError: (err: Error) => {
      setFeedback(null);
      setError(err.message);
    },
  });

  const machines = machinesQuery.data || [];
  const tasks = (tasksQuery.data || []).filter((t) => t.status !== "completed" && t.required_machine_type);

  return (
    <div>
      <h1>Machine Register &amp; Allocation</h1>
      {feedback && <div className="alert alert-success">{feedback}</div>}
      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-2">
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Allocate Machine to Task</h2>
          <form
            onSubmit={(e: React.FormEvent) => {
              e.preventDefault();
              allocMut.mutate();
            }}
          >
            <div className="form-group">
              <label htmlFor="alloc-task">Task Requiring Machine</label>
              <select id="alloc-task" required value={allocTaskId} onChange={(e) => setAllocTaskId(e.target.value)}>
                <option value="">Select task...</option>
                {tasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.order_reference} — {t.task_name} (needs {t.required_machine_type})
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="alloc-machine">Machine</label>
              <select id="alloc-machine" required value={allocMachineId} onChange={(e) => setAllocMachineId(e.target.value)}>
                <option value="">Select machine...</option>
                {machines.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name} ({m.machine_type}) — {m.availability_status}
                  </option>
                ))}
              </select>
            </div>
            <button type="submit" disabled={allocMut.isPending}>Allocate Machine</button>
          </form>
        </section>

        <section className="card">
          <h2 style={{ marginTop: 0 }}>Add Machine</h2>
          <form
            onSubmit={(e: React.FormEvent) => {
              e.preventDefault();
              createMut.mutate();
            }}
          >
            <div className="grid grid-2">
              <div className="form-group">
                <label htmlFor="m-code">Machine Code</label>
                <input id="m-code" required placeholder="MCH-SEW-04" value={mCode} onChange={(e) => setMCode(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="m-type">Machine Type</label>
                <select id="m-type" value={mType} onChange={(e) => setMType(e.target.value)}>
                  <option value="cutting_machine">Cutting Machine</option>
                  <option value="sewing_machine">Sewing Machine</option>
                  <option value="finishing_press">Finishing Press</option>
                </select>
              </div>
            </div>
            <div className="grid grid-2">
              <div className="form-group">
                <label htmlFor="m-name">Machine Name</label>
                <input id="m-name" required value={mName} onChange={(e) => setMName(e.target.value)} />
              </div>
              <div className="form-group">
                <label htmlFor="m-loc">Location</label>
                <input id="m-loc" value={mLoc} onChange={(e) => setMLoc(e.target.value)} />
              </div>
            </div>
            <button type="submit" disabled={createMut.isPending}>Register Machine</button>
          </form>
        </section>
      </div>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Registered Machines</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>Type &amp; Capabilities</th>
                <th>Location</th>
                <th>Active Allocations</th>
                <th>Availability</th>
                <th>Update Status</th>
              </tr>
            </thead>
            <tbody>
              {machines.map((m) => (
                <tr key={m.id}>
                  <td>{m.machine_code}</td>
                  <td><strong>{m.name}</strong></td>
                  <td>{m.machine_type} ({m.capabilities.map((c) => c.capability_code).join(", ")})</td>
                  <td>{m.location || "—"}</td>
                  <td>{m.active_allocation_count}</td>
                  <td><StatusBadge status={m.availability_status} /></td>
                  <td>
                    <select
                      aria-label={`Status for ${m.name}`}
                      value={m.availability_status}
                      onChange={(e) => statusMut.mutate({ id: m.id, availability_status: e.target.value })}
                    >
                      <option value="available">Available</option>
                      <option value="in_use">In use</option>
                      <option value="maintenance">Maintenance / Downtime</option>
                      <option value="unavailable">Unavailable</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
