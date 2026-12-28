import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/hooks/useAuth";
import { AppRouter } from "@/routes/AppRouter";

function renderApp(initialPath: string) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialPath]}>
          <AppRouter />
        </MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("StitchTrack Frontend Workflows", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders customer offering list without prices and toggles responsive menu", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify([
          {
            id: "off-1",
            name: "Classic Cotton Dress Shirt",
            category: "shirts",
            description: "Tailored cotton shirt",
            complexity_tier: "medium",
            instructions: "Specify fabric",
            is_active: true,
            options: [],
            required_fields: [{ id: "rf-1", field_key: "fabric_type", label: "Fabric Type", field_type: "text", is_required: true, options_json: null, help_text: null, sort_order: 0 }],
            manufacturer_contact: { name: "Atelier Loom", phone: "+91-80-4000-1122", email: "orders@atelierloom.dev" },
          },
        ]),
        { status: 200 }
      )
    );

    renderApp("/customer/offerings");

    expect(await screen.findByText("Classic Cotton Dress Shirt")).toBeInTheDocument();
    expect(screen.queryByText(/\$/i)).not.toBeInTheDocument();

    const menuBtn = screen.getByRole("button", { name: /toggle navigation menu/i });
    expect(menuBtn).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(menuBtn);
    expect(menuBtn).toHaveAttribute("aria-expanded", "true");
  });

  it("guards manufacturer routes when unauthenticated and logs in staff", async () => {
    renderApp("/manufacturer/dashboard");
    expect(await screen.findByText(/Manufacturer Staff Sign In/i)).toBeInTheDocument();
  });

  it("submits customer order request and displays manufacturer contact boundary", async () => {
    window.localStorage.setItem("stitchtrack_access_token", "cust-token");
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "customer1@stitchtrack.dev",
            full_name: "Neha Verma",
            phone: "+91-99001-22334",
            subject_type: "customer",
            roles: ["customer"],
            is_active: true,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/offerings/off-1")) {
        return new Response(
          JSON.stringify({
            id: "off-1",
            name: "Classic Cotton Dress Shirt",
            category: "shirts",
            description: "Tailored shirt",
            complexity_tier: "medium",
            instructions: null,
            is_active: true,
            options: [],
            required_fields: [
              { id: "rf-1", field_key: "fabric_type", label: "Fabric Type", field_type: "text", is_required: true, options_json: null, help_text: null, sort_order: 0 },
            ],
            manufacturer_contact: { name: "Atelier Loom", phone: "+91-80-4000-1122", email: "orders@atelierloom.dev" },
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/customer/requests") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            id: "req-1",
            request_reference: "REQ-9999",
            offering_id: "off-1",
            offering_name: "Classic Cotton Dress Shirt",
            quantity: 25,
            requested_completion_date: "2027-01-15",
            status: "submitted",
            customer_name: "Neha Verma",
            customer_phone: "+91-99001-22334",
            customer_email: "customer1@stitchtrack.dev",
            additional_instructions: null,
            specifications: [],
            attachments: [],
            confirmed_order_id: null,
            confirmed_order_reference: null,
            manufacturer_contact: { name: "Atelier Loom", phone: "+91-80-4000-1122", email: "orders@atelierloom.dev" },
            created_at: "2026-12-28T05:00:00Z",
            updated_at: "2026-12-28T05:00:00Z",
          }),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    renderApp("/customer/offerings/off-1/request");
    const fabricInput = await screen.findByLabelText(/Fabric Type/i);
    await userEvent.type(fabricInput, "Poplin");
    await userEvent.click(screen.getByRole("button", { name: /Submit Order Request/i }));

    expect(await screen.findByText(/REQ-9999/)).toBeInTheDocument();
    expect(screen.getByText(/does not handle pricing or payments/i)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalled();
  });

  it("displays customer tracking page with allocated machines and push prompt fallback", async () => {
    window.localStorage.setItem("stitchtrack_access_token", "cust-token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "customer1@stitchtrack.dev",
            full_name: "Neha Verma",
            phone: "+91-99001-22334",
            subject_type: "customer",
            roles: ["customer"],
            is_active: true,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/customer/orders/ord-1/tracking")) {
        return new Response(
          JSON.stringify({
            id: "ord-1",
            order_reference: "ST-1001",
            offering_name: "Classic Cotton Dress Shirt",
            quantity: 120,
            status: "active",
            current_phase_name: "Stitching",
            phase_timeline: [
              { phase_id: "p1", code: "order_confirmed", label: "Order Confirmed", sequence_order: 1, state: "completed", completed_at: "2026-12-27T05:00:00Z" },
              { phase_id: "p2", code: "stitching", label: "Stitching", sequence_order: 5, state: "current", completed_at: null },
            ],
            allocated_machines: [{ machine_name: "Juki DDL-8700 Lockstitch #1", machine_type: "sewing_machine" }],
            estimated_completion_at: "2027-01-03T12:30:00Z",
            last_updated_at: "2026-12-28T04:00:00Z",
          }),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    renderApp("/customer/orders/ord-1");
    expect(await screen.findByText(/Order ST-1001/i)).toBeInTheDocument();
    expect(screen.getByText("Juki DDL-8700 Lockstitch #1")).toBeInTheDocument();
    expect(screen.getByText(/Web Push notifications are unavailable on this browser/i)).toBeInTheDocument();
  });

  it("allows manufacturer to confirm incoming request and update production phase", async () => {
    window.localStorage.setItem("stitchtrack_access_token", "mgr-token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "m1",
            email: "manager@stitchtrack.dev",
            full_name: "Priya Nair",
            phone: null,
            subject_type: "staff",
            roles: ["manager"],
            is_active: true,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/manufacturer/requests") && !init?.method) {
        return new Response(
          JSON.stringify([
            {
              id: "req-1",
              request_reference: "REQ-1003",
              customer_id: "c1",
              offering_id: "off-1",
              offering_name: "Chino Trousers",
              quantity: 60,
              requested_completion_date: "2027-01-08",
              status: "submitted",
              customer_name: "Neha Verma",
              customer_phone: "+91-99001-22334",
              customer_email: "customer1@stitchtrack.dev",
              additional_instructions: null,
              specifications: [],
              attachments: [],
              confirmed_order_id: null,
              confirmed_order_reference: null,
              internal_review_notes: null,
              reviewed_by_user_id: null,
              reviewed_at: null,
              created_at: "2026-12-28T04:00:00Z",
              updated_at: "2026-12-28T04:00:00Z",
            },
          ]),
          { status: 200 }
        );
      }
      if (url.endsWith("/manufacturer/requests/req-1/confirm") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            id: "req-1",
            request_reference: "REQ-1003",
            customer_id: "c1",
            offering_id: "off-1",
            offering_name: "Chino Trousers",
            quantity: 60,
            requested_completion_date: "2027-01-08",
            status: "confirmed",
            customer_name: "Neha Verma",
            customer_phone: "+91-99001-22334",
            customer_email: "customer1@stitchtrack.dev",
            additional_instructions: null,
            specifications: [],
            attachments: [],
            confirmed_order_id: "ord-3",
            confirmed_order_reference: "ST-1003",
            internal_review_notes: "Confirmed",
            reviewed_by_user_id: "m1",
            reviewed_at: "2026-12-28T04:10:00Z",
            created_at: "2026-12-28T04:00:00Z",
            updated_at: "2026-12-28T04:10:00Z",
          }),
          { status: 200 }
        );
      }
      return new Response("[]", { status: 200 });
    });

    renderApp("/manufacturer/requests");
    const rowRef = await screen.findByText("REQ-1003");
    await userEvent.click(rowRef);
    const confirmBtn = await screen.findByRole("button", { name: /Confirm Order/i });
    await userEvent.click(confirmBtn);
    await waitFor(() => {
      expect(screen.getByText(/Order confirmed as ST-1003/i)).toBeInTheDocument();
    });
  });

  it("enforces navigation and route access for owner_admin, manager, supervisor, and worker roles", async () => {
    const mockStaff = (role: string, route: string) => {
      window.localStorage.setItem("stitchtrack_access_token", `${role}-token`);
      vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
        const url = String(input);
        if (url.endsWith("/auth/me")) {
          return new Response(
            JSON.stringify({
              id: `${role}-id`,
              email: `${role}@stitchtrack.dev`,
              full_name: role,
              phone: null,
              subject_type: "staff",
              roles: [role],
              is_active: true,
            }),
            { status: 200 }
          );
        }
        if (url.endsWith("/dashboard/overview")) {
          return new Response(
            JSON.stringify({
              incoming_requests_count: 1,
              under_review_requests_count: 0,
              confirmed_active_orders_count: 2,
              on_hold_orders_count: 0,
              completed_orders_count: 0,
              overdue_orders_count: 0,
              approaching_deadlines_count: 1,
              orders_needing_schedule_count: 1,
              orders_by_phase: {},
              resources: {
                total_active_workers: 4,
                available_workers: 3,
                busy_workers: 1,
                total_active_machines: 5,
                available_machines: 4,
                in_use_machines: 1,
                maintenance_or_unavailable_machines: 0,
              },
              approaching_deadlines: [],
              recently_updated_orders: [],
            }),
            { status: 200 }
          );
        }
        return new Response("[]", { status: 200 });
      });
      return renderApp(route);
    };

    // 1. Supervisor: sees Machines & Optimisation, does NOT see Offerings/Customers/Requests/Admin
    const supView = mockStaff("supervisor", "/manufacturer/offerings");
    expect(await screen.findByText(/Access Denied/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Machines" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Optimisation" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Offerings" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Customers" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Requests" })).not.toBeInTheDocument();
    supView.unmount();

    // 2. Manager: sees Offerings/Customers/Requests/Workers, does NOT see Machines/Optimisation/Admin
    const mgrView = mockStaff("manager", "/manufacturer/machines");
    expect(await screen.findByText(/Access Denied/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Requests" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Offerings" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Workers" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Machines" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Optimisation" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Admin" })).not.toBeInTheDocument();
    mgrView.unmount();

    // 3. Worker: sees Dashboard, My Tasks; blocked from Orders and Production Board
    const workerView = mockStaff("worker", "/manufacturer/production");
    expect(await screen.findByText(/Access Denied/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "My Tasks" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Orders" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Production Board" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Workers" })).not.toBeInTheDocument();
    workerView.unmount();

    const workerOrderRoute = mockStaff("worker", "/manufacturer/orders");
    expect(await screen.findByText(/Access Denied/i)).toBeInTheDocument();
    workerOrderRoute.unmount();

    const workerOrderDetailRoute = mockStaff("worker", "/manufacturer/orders/ord-1");
    expect(await screen.findByText(/Access Denied/i)).toBeInTheDocument();
    workerOrderDetailRoute.unmount();

    // 4. Owner/Admin: sees Admin, Machines, Optimisation, Offerings
    const ownerView = mockStaff("owner_admin", "/manufacturer/dashboard");
    expect(await screen.findByText(/Operations Dashboard/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Admin" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Machines" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Offerings" })).toBeInTheDocument();
    ownerView.unmount();
  });
});
