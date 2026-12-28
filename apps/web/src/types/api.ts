export type SubjectType = "customer" | "staff";
export type StaffRole = "owner_admin" | "manager" | "supervisor" | "worker";

export interface UserSummary {
  id: string;
  email: string;
  full_name: string;
  phone: string | null;
  subject_type: SubjectType;
  roles: string[];
  is_active: boolean;
}

export interface AuthTokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserSummary;
}

export interface ManufacturerContact {
  name: string;
  phone: string;
  email: string;
  address?: string | null;
}

export interface OfferingOption {
  id: string;
  option_group: string;
  label: string;
  value: string;
  sort_order: number;
  is_active: boolean;
}

export interface RequiredOrderField {
  id: string;
  field_key: string;
  label: string;
  field_type: "text" | "number" | "select" | "date" | "boolean";
  is_required: boolean;
  options_json: string[] | null;
  help_text: string | null;
  sort_order: number;
}

export interface OfferingPublic {
  id: string;
  name: string;
  category: string;
  description: string;
  complexity_tier: "low" | "medium" | "high";
  instructions: string | null;
  is_active: boolean;
  options: OfferingOption[];
  required_fields: RequiredOrderField[];
  manufacturer_contact?: ManufacturerContact | null;
}

export interface SpecificationEntry {
  id?: string;
  spec_key: string;
  spec_label: string;
  spec_value: string;
  selected_options_json?: Record<string, unknown> | null;
}

export interface Attachment {
  id: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  created_at: string;
}

export interface CustomerOrderRequest {
  id: string;
  request_reference: string;
  offering_id: string;
  offering_name: string;
  quantity: number;
  requested_completion_date: string;
  status: "submitted" | "under_review" | "confirmed" | "declined";
  customer_name: string;
  customer_phone: string;
  customer_email: string;
  additional_instructions: string | null;
  specifications: SpecificationEntry[];
  attachments: Attachment[];
  confirmed_order_id: string | null;
  confirmed_order_reference: string | null;
  manufacturer_contact?: ManufacturerContact | null;
  created_at: string;
  updated_at: string;
}

export interface ManufacturerOrderRequest extends CustomerOrderRequest {
  customer_id: string;
  internal_review_notes: string | null;
  reviewed_by_user_id: string | null;
  reviewed_at: string | null;
}

export interface CustomerTimelinePhase {
  phase_id: string;
  code: string;
  label: string;
  sequence_order: number;
  state: "completed" | "current" | "upcoming";
  completed_at: string | null;
}

export interface CustomerAllocatedMachine {
  machine_name: string;
  machine_type: string;
}

export interface CustomerOrderSummary {
  id: string;
  order_reference: string;
  offering_name: string;
  quantity: number;
  status: string;
  current_phase_name: string;
  requested_completion_date: string;
  estimated_completion_at: string | null;
  updated_at: string;
}

export interface CustomerOrderTracking {
  id: string;
  order_reference: string;
  offering_name: string;
  quantity: number;
  status: string;
  current_phase_name: string;
  phase_timeline: CustomerTimelinePhase[];
  allocated_machines: CustomerAllocatedMachine[];
  estimated_completion_at: string | null;
  last_updated_at: string;
}

export interface ManufacturerOrderSummary {
  id: string;
  order_reference: string;
  customer_id: string;
  customer_name: string;
  offering_id: string;
  offering_name: string;
  quantity: number;
  status: string;
  current_phase_id: string;
  current_phase_name: string;
  requested_completion_date: string;
  estimated_completion_at: string | null;
  estimate_source: string;
  is_overdue: boolean;
  created_at: string;
  updated_at: string;
}

export interface ManufacturerOrderDetail extends ManufacturerOrderSummary {
  workflow_id: string;
  internal_notes: string | null;
  specifications: SpecificationEntry[];
  estimate_updated_at: string | null;
  approved_schedule_plan_id: string | null;
}

export interface WorkflowPhase {
  id: string;
  workflow_id: string;
  code: string;
  name: string;
  customer_label: string;
  sequence_order: number;
  is_customer_visible: boolean;
  is_optional: boolean;
  is_repeatable: boolean;
  is_terminal: boolean;
  expected_baseline_hours: number;
  requires_machine: boolean;
  required_machine_type: string | null;
  required_skill_code: string | null;
  is_active: boolean;
}

export interface AllowedTransition {
  id: string;
  from_phase_id: string;
  to_phase_id: string;
  from_phase_code: string;
  to_phase_code: string;
}

export interface ProductionWorkflow {
  id: string;
  name: string;
  description: string | null;
  is_default: boolean;
  is_active: boolean;
  phases: WorkflowPhase[];
  transitions: AllowedTransition[];
}

export interface PhaseEvent {
  id: string;
  order_id: string;
  from_phase_id: string | null;
  from_phase_name: string | null;
  to_phase_id: string;
  to_phase_name: string;
  changed_by_user_id: string;
  changed_by_name: string;
  reason: string | null;
  is_rework: boolean;
  occurred_at: string;
}

export interface ProductionTask {
  id: string;
  order_id: string;
  order_reference: string | null;
  workflow_phase_id: string;
  phase_name: string | null;
  offering_name: string | null;
  order_quantity: number | null;
  order_status: string | null;
  work_instructions: string | null;
  specifications: Array<{ label: string; value: string }>;
  task_name: string;
  task_type: string;
  sequence_order: number;
  status: "pending" | "ready" | "in_progress" | "blocked" | "completed";
  required_machine_type: string | null;
  required_skill_code: string | null;
  planned_duration_minutes: number;
  duration_source: string;
  planned_start_at: string | null;
  planned_end_at: string | null;
  actual_start_at: string | null;
  actual_end_at: string | null;
  blocker_reason: string | null;
  rework_iteration: number;
  assigned_worker_names: string[];
  allocated_machine_names: string[];
}

export interface WorkerSkill {
  id: string;
  skill_code: string;
  skill_name: string;
  skill_level: string;
}

export interface WorkerProfile {
  id: string;
  user_id: string;
  staff_code: string;
  full_name: string;
  role_title: string;
  working_hours_per_day: number;
  shift_start: string;
  shift_end: string;
  max_concurrent_tasks: number;
  availability_status: string;
  is_active: boolean;
  skills: WorkerSkill[];
  active_assignment_count: number;
}

export interface EmployeeProfile {
  user_id: string;
  worker_id: string | null;
  email: string;
  full_name: string;
  phone: string | null;
  staff_code: string | null;
  roles: string[];
  role_title: string | null;
  working_hours_per_day: number | null;
  shift_start: string | null;
  shift_end: string | null;
  max_concurrent_tasks: number | null;
  availability_status: string | null;
  is_active: boolean;
  skills: WorkerSkill[];
  active_assignment_count: number;
}

export interface MachineCapability {
  id: string;
  capability_code: string;
  capability_name: string;
}

export interface MachineDowntime {
  id: string;
  start_at: string;
  end_at: string;
  reason: string;
}

export interface MachineRecord {
  id: string;
  machine_code: string;
  name: string;
  machine_type: string;
  location: string | null;
  availability_status: string;
  is_active: boolean;
  notes: string | null;
  capabilities: MachineCapability[];
  downtimes: MachineDowntime[];
  active_allocation_count: number;
}

export interface ScheduleAssignmentItem {
  id: string;
  order_id: string;
  order_reference: string | null;
  task_id: string;
  task_name: string | null;
  worker_id: string | null;
  worker_name: string | null;
  machine_id: string | null;
  machine_name: string | null;
  planned_start_at: string;
  planned_end_at: string;
  duration_minutes: number;
  estimation_source: string;
  is_manual_override: boolean;
}

export interface ScheduleRecommendation {
  id: string;
  schedule_plan_id: string | null;
  target_order_ids_json: string[];
  solver_status: string;
  is_deadline_feasible: boolean;
  infeasibility_reason: string | null;
  estimated_completion_at: string | null;
  makespan_minutes: number;
  objective_value: number;
  alternatives_json: Array<{
    label: string;
    is_deadline_feasible: boolean;
    estimated_completion_at: string;
    makespan_minutes: number;
    summary: string;
  }>;
  status: string;
  decision_reason: string | null;
  decided_at: string | null;
  created_at: string;
  assignments: ScheduleAssignmentItem[];
}

export interface MLModelVersion {
  id: string;
  model_version: string;
  algorithm: string;
  status: string;
  data_source: string;
  sample_count: number;
  training_date_start: string | null;
  training_date_end: string | null;
  feature_columns_json: string[];
  limitations: string | null;
  trained_at: string | null;
  evaluations: Array<{
    id: string;
    mae_minutes: number;
    rmse_minutes: number;
    r2_score: number | null;
    validation_sample_count: number;
    split_strategy: string;
    evaluated_at: string;
    notes: string | null;
  }>;
}

export interface DashboardOverview {
  incoming_requests_count: number;
  under_review_requests_count: number;
  confirmed_active_orders_count: number;
  on_hold_orders_count: number;
  completed_orders_count: number;
  overdue_orders_count: number;
  approaching_deadlines_count: number;
  orders_needing_schedule_count: number;
  orders_by_phase: Record<string, number>;
  resources: {
    total_active_workers: number;
    available_workers: number;
    busy_workers: number;
    total_active_machines: number;
    available_machines: number;
    in_use_machines: number;
    maintenance_or_unavailable_machines: number;
  };
  approaching_deadlines: Array<{
    id: string;
    order_reference: string;
    customer_name: string;
    offering_name: string;
    current_phase_name: string;
    requested_completion_date: string;
    estimated_completion_at: string | null;
    is_overdue: boolean;
  }>;
  recently_updated_orders: Array<{
    id: string;
    order_reference: string;
    customer_name: string;
    offering_name: string;
    current_phase_name: string;
    requested_completion_date: string;
    estimated_completion_at: string | null;
    is_overdue: boolean;
  }>;
}

export interface CustomerDirectoryItem {
  id: string;
  user_id: string;
  full_name: string;
  company_name: string | null;
  phone: string;
  email: string;
  address: string | null;
  internal_notes: string | null;
  is_active: boolean;
  created_at: string;
}

export interface CustomerNotificationItem {
  id: string;
  order_id: string;
  order_reference: string;
  phase_name: string;
  title: string;
  body: string;
  target_url: string;
  created_at: string;
}
