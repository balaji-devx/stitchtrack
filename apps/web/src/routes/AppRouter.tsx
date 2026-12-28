import { Navigate, Route, Routes } from "react-router-dom";
import { RequireCustomer, RequireStaff } from "@/components/common/RouteGuards";
import { AppLayout } from "@/components/layout/AppLayout";
import { CustomerLoginPage } from "@/features/authentication/CustomerLoginPage";
import { StaffLoginPage } from "@/features/authentication/StaffLoginPage";
import { OfferingsListPage } from "@/features/customer/catalog/OfferingsListPage";
import { NotificationsPage } from "@/features/customer/notifications/NotificationsPage";
import { OfferingRequestPage } from "@/features/customer/order-requests/OfferingRequestPage";
import { MyRequestsAndOrdersPage } from "@/features/customer/order-tracking/MyRequestsAndOrdersPage";
import { OrderTrackingPage } from "@/features/customer/order-tracking/OrderTrackingPage";
import { AdminPage } from "@/features/manufacturer/administration/AdminPage";
import { CustomersPage } from "@/features/manufacturer/customers/CustomersPage";
import { DashboardPage } from "@/features/manufacturer/dashboard/DashboardPage";
import { MachinesPage } from "@/features/manufacturer/machines/MachinesPage";
import { ManufacturerOfferingsPage } from "@/features/manufacturer/offerings/ManufacturerOfferingsPage";
import { OptimisationWorkspacePage } from "@/features/manufacturer/optimisation/OptimisationWorkspacePage";
import { ManufacturerOrdersPage } from "@/features/manufacturer/orders/ManufacturerOrdersPage";
import { ProductionBoardPage } from "@/features/manufacturer/production/ProductionBoardPage";
import { WorkerTasksPage } from "@/features/manufacturer/production/WorkerTasksPage";
import { IncomingRequestsPage } from "@/features/manufacturer/requests/IncomingRequestsPage";
import { WorkersPage } from "@/features/manufacturer/workers/WorkersPage";

export function AppRouter() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/customer/offerings" replace />} />

      {/* Customer Mobile Web Interface */}
      <Route element={<AppLayout mode="customer" />}>
        <Route path="/customer/offerings" element={<OfferingsListPage />} />
        <Route path="/customer/offerings/:offeringId/request" element={<OfferingRequestPage />} />
        <Route path="/customer/login" element={<CustomerLoginPage />} />
        <Route path="/staff/login" element={<StaffLoginPage />} />

        <Route element={<RequireCustomer />}>
          <Route path="/customer/orders" element={<MyRequestsAndOrdersPage />} />
          <Route path="/customer/orders/:orderId" element={<OrderTrackingPage />} />
          <Route path="/customer/notifications" element={<NotificationsPage />} />
        </Route>
      </Route>

      {/* Manufacturer Operations Interface */}
      <Route element={<AppLayout mode="manufacturer" />}>
        <Route element={<RequireStaff />}>
          <Route path="/manufacturer/dashboard" element={<DashboardPage />} />
          <Route path="/manufacturer/my-tasks" element={<WorkerTasksPage />} />
        </Route>

        <Route element={<RequireStaff allowedRoles={["owner_admin", "manager", "supervisor"]} />}>
          <Route path="/manufacturer/orders" element={<ManufacturerOrdersPage />} />
          <Route path="/manufacturer/orders/:orderId" element={<ManufacturerOrdersPage />} />
          <Route path="/manufacturer/production" element={<ProductionBoardPage />} />
          <Route path="/manufacturer/workers" element={<WorkersPage />} />
        </Route>

        <Route element={<RequireStaff allowedRoles={["owner_admin", "manager"]} />}>
          <Route path="/manufacturer/offerings" element={<ManufacturerOfferingsPage />} />
          <Route path="/manufacturer/customers" element={<CustomersPage />} />
          <Route path="/manufacturer/requests" element={<IncomingRequestsPage />} />
        </Route>

        <Route element={<RequireStaff allowedRoles={["owner_admin", "supervisor"]} />}>
          <Route path="/manufacturer/machines" element={<MachinesPage />} />
          <Route path="/manufacturer/optimisation" element={<OptimisationWorkspacePage />} />
        </Route>

        <Route element={<RequireStaff allowedRoles={["owner_admin"]} />}>
          <Route path="/manufacturer/admin" element={<AdminPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/customer/offerings" replace />} />
    </Routes>
  );
}
