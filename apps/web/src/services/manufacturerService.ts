import { apiRequest } from "@/services/apiClient";
import {
  CustomerDirectoryItem,
  DashboardOverview,
  EmployeeProfile,
  MLModelVersion,
  MachineRecord,
  ManufacturerOrderDetail,
  ManufacturerOrderRequest,
  ManufacturerOrderSummary,
  OfferingPublic,
  PhaseEvent,
  ProductionTask,
  ProductionWorkflow,
  ScheduleRecommendation,
  UserSummary,
  WorkerProfile,
  WorkflowPhase,
} from "@/types/api";

export const manufacturerService = {
  getDashboardOverview() {
    return apiRequest<DashboardOverview>("/dashboard/overview");
  },

  listOfferings() {
    return apiRequest<OfferingPublic[]>("/manufacturer/offerings");
  },

  createOffering(payload: Record<string, unknown>) {
    return apiRequest<OfferingPublic>("/manufacturer/offerings", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateOffering(offeringId: string, payload: Record<string, unknown>) {
    return apiRequest<OfferingPublic>(`/manufacturer/offerings/${offeringId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listCustomers(search?: string) {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiRequest<CustomerDirectoryItem[]>(`/manufacturer/customers${qs}`);
  },

  getCustomerDetail(customerId: string) {
    return apiRequest<{ customer: CustomerDirectoryItem; orders: ManufacturerOrderSummary[] }>(
      `/manufacturer/customers/${customerId}`
    );
  },

  updateCustomerNotes(customerId: string, payload: { internal_notes?: string }) {
    return apiRequest<CustomerDirectoryItem>(`/manufacturer/customers/${customerId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listRequests(status?: string, search?: string) {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (search) params.set("search", search);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return apiRequest<ManufacturerOrderRequest[]>(`/manufacturer/requests${qs}`);
  },

  getRequest(requestId: string) {
    return apiRequest<ManufacturerOrderRequest>(`/manufacturer/requests/${requestId}`);
  },

  markUnderReview(requestId: string, internal_review_notes?: string) {
    return apiRequest<ManufacturerOrderRequest>(`/manufacturer/requests/${requestId}/review`, {
      method: "POST",
      body: JSON.stringify({ internal_review_notes }),
    });
  },

  confirmRequest(requestId: string, internal_review_notes?: string) {
    return apiRequest<ManufacturerOrderRequest>(`/manufacturer/requests/${requestId}/confirm`, {
      method: "POST",
      body: JSON.stringify({ internal_review_notes }),
    });
  },

  declineRequest(requestId: string, internal_review_notes?: string) {
    return apiRequest<ManufacturerOrderRequest>(`/manufacturer/requests/${requestId}/decline`, {
      method: "POST",
      body: JSON.stringify({ internal_review_notes }),
    });
  },

  listOrders(params?: { phase_id?: string; status?: string; search?: string }) {
    const sp = new URLSearchParams();
    if (params?.phase_id) sp.set("phase_id", params.phase_id);
    if (params?.status) sp.set("status", params.status);
    if (params?.search) sp.set("search", params.search);
    const qs = sp.toString() ? `?${sp.toString()}` : "";
    return apiRequest<ManufacturerOrderSummary[]>(`/manufacturer/orders${qs}`);
  },

  getOrderDetail(orderId: string) {
    return apiRequest<ManufacturerOrderDetail>(`/manufacturer/orders/${orderId}`);
  },

  updateOrderStatus(orderId: string, status: string, internal_notes?: string) {
    return apiRequest<ManufacturerOrderDetail>(`/manufacturer/orders/${orderId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, internal_notes }),
    });
  },

  getDefaultWorkflow() {
    return apiRequest<ProductionWorkflow>("/production/workflows/default");
  },

  updateWorkflow(workflowId: string, payload: Record<string, unknown>) {
    return apiRequest<ProductionWorkflow>(`/production/workflows/${workflowId}`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  transitionOrderPhase(orderId: string, to_phase_id: string, reason?: string) {
    return apiRequest<PhaseEvent>(`/production/orders/${orderId}/phase`, {
      method: "POST",
      body: JSON.stringify({ to_phase_id, reason }),
    });
  },

  getPhaseHistory(orderId: string) {
    return apiRequest<PhaseEvent[]>(`/production/orders/${orderId}/phase-history`);
  },

  getPermittedPhases(orderId: string) {
    return apiRequest<WorkflowPhase[]>(`/production/orders/${orderId}/permitted-phases`);
  },

  listTasks(orderId?: string, assignedToMe = false) {
    const sp = new URLSearchParams();
    if (orderId) sp.set("order_id", orderId);
    if (assignedToMe) sp.set("assigned_to_me", "true");
    const qs = sp.toString() ? `?${sp.toString()}` : "";
    return apiRequest<ProductionTask[]>(`/production/tasks${qs}`);
  },

  updateTaskProgress(taskId: string, payload: { status: string; blocker_reason?: string; note?: string }) {
    return apiRequest<ProductionTask>(`/production/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listWorkers() {
    return apiRequest<WorkerProfile[]>("/workers");
  },

  listEmployees() {
    return apiRequest<EmployeeProfile[]>("/workers/employees");
  },

  createEmployee(payload: Record<string, unknown>) {
    return apiRequest<EmployeeProfile>("/workers/employees", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateEmployee(userId: string, payload: Record<string, unknown>) {
    return apiRequest<EmployeeProfile>(`/workers/employees/${userId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  deactivateEmployee(userId: string, payload: { reassign_to_worker_id?: string; reason?: string }) {
    return apiRequest<EmployeeProfile>(`/workers/employees/${userId}/deactivate`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateWorker(workerId: string, payload: Record<string, unknown>) {
    return apiRequest<WorkerProfile>(`/workers/${workerId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  assignWorkerToTask(payload: { task_id: string; worker_id: string; planned_start_at?: string; planned_end_at?: string; notes?: string }) {
    return apiRequest("/workers/assignments", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listMachines() {
    return apiRequest<MachineRecord[]>("/machines");
  },

  createMachine(payload: Record<string, unknown>) {
    return apiRequest<MachineRecord>("/machines", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  updateMachine(machineId: string, payload: Record<string, unknown>) {
    return apiRequest<MachineRecord>(`/machines/${machineId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  recordMachineDowntime(machineId: string, payload: { start_at: string; end_at: string; reason: string }) {
    return apiRequest(`/machines/${machineId}/downtime`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  allocateMachineToTask(payload: { task_id: string; machine_id: string; planned_start_at?: string; planned_end_at?: string; notes?: string }) {
    return apiRequest("/machines/allocations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  generateSchedule(order_ids: string[], include_alternatives = true) {
    return apiRequest<ScheduleRecommendation>("/optimisation/recommendations", {
      method: "POST",
      body: JSON.stringify({ order_ids, include_alternatives }),
    });
  },

  listRecommendations() {
    return apiRequest<ScheduleRecommendation[]>("/optimisation/recommendations");
  },

  approveRecommendation(recId: string, decision_reason: string, edits: Array<Record<string, unknown>> = []) {
    return apiRequest<ScheduleRecommendation>(`/optimisation/recommendations/${recId}/approve`, {
      method: "POST",
      body: JSON.stringify({ decision_reason, edits }),
    });
  },

  rejectRecommendation(recId: string, decision_reason?: string) {
    return apiRequest<ScheduleRecommendation>(`/optimisation/recommendations/${recId}/reject`, {
      method: "POST",
      body: JSON.stringify({ decision_reason }),
    });
  },

  listModels() {
    return apiRequest<MLModelVersion[]>("/optimisation/models");
  },

  trainModel(includeSyntheticDemo = false) {
    return apiRequest<MLModelVersion>(`/optimisation/models/train?include_synthetic_demo=${includeSyntheticDemo}`, {
      method: "POST",
    });
  },

  listStaff() {
    return apiRequest<UserSummary[]>("/admin/staff");
  },

  createStaff(payload: { email: string; password: string; full_name: string; phone?: string; role_code: string }) {
    return apiRequest<UserSummary>("/admin/staff", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getSettings() {
    return apiRequest<Record<string, unknown>>("/admin/settings");
  },

  updateSettings(payload: Record<string, unknown>) {
    return apiRequest<Record<string, unknown>>("/admin/settings", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listAuditEvents() {
    return apiRequest<Array<{ id: string; entity_type: string; action: string; summary: string; occurred_at: string }>>(
      "/admin/audit-events"
    );
  },
};
