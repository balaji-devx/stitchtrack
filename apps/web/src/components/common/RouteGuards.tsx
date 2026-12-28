import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";

export function RequireCustomer() {
  const { user, loading } = useAuth();
  if (loading) return <div className="card">Loading session...</div>;
  if (!user || user.subject_type !== "customer") {
    return <Navigate to="/customer/login" replace />;
  }
  return <Outlet />;
}

export function RequireStaff({ allowedRoles }: { allowedRoles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="card">Loading session...</div>;
  if (!user || user.subject_type !== "staff") {
    return <Navigate to="/staff/login" replace />;
  }
  if (allowedRoles && !allowedRoles.some((r) => user.roles.includes(r))) {
    return (
      <div className="card" role="alert">
        <h1 style={{ marginTop: 0 }}>Access Denied</h1>
        <p className="alert alert-error" style={{ marginBottom: 0 }}>
          You do not have permission to access this operations page.
        </p>
      </div>
    );
  }
  return <Outlet />;
}
