import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";

interface NavItem {
  to: string;
  label: string;
  roles?: string[];
}

const CUSTOMER_NAV: NavItem[] = [
  { to: "/customer/offerings", label: "Offerings" },
  { to: "/customer/orders", label: "My Requests & Orders" },
  { to: "/customer/notifications", label: "Notifications" },
];

const STAFF_NAV: NavItem[] = [
  { to: "/manufacturer/dashboard", label: "Dashboard" },
  { to: "/manufacturer/my-tasks", label: "My Tasks", roles: ["worker"] },
  { to: "/manufacturer/requests", label: "Requests", roles: ["owner_admin", "manager"] },
  { to: "/manufacturer/orders", label: "Orders", roles: ["owner_admin", "manager", "supervisor"] },
  { to: "/manufacturer/production", label: "Production Board", roles: ["owner_admin", "manager", "supervisor"] },
  { to: "/manufacturer/offerings", label: "Offerings", roles: ["owner_admin", "manager"] },
  { to: "/manufacturer/customers", label: "Customers", roles: ["owner_admin", "manager"] },
  { to: "/manufacturer/workers", label: "Workers", roles: ["owner_admin", "manager", "supervisor"] },
  { to: "/manufacturer/machines", label: "Machines", roles: ["owner_admin", "supervisor"] },
  { to: "/manufacturer/optimisation", label: "Optimisation", roles: ["owner_admin", "supervisor"] },
  { to: "/manufacturer/admin", label: "Admin", roles: ["owner_admin"] },
];

export function AppLayout({ mode }: { mode: "customer" | "manufacturer" }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);

  const navItems = (mode === "customer" ? CUSTOMER_NAV : STAFF_NAV).filter((item) => {
    if (!item.roles) return true;
    if (!user) return false;
    return item.roles.some((r) => user.roles.includes(r));
  });

  const handleLogout = async () => {
    await logout();
    navigate(mode === "customer" ? "/customer/login" : "/staff/login");
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="flex-row">
          <NavLink to={mode === "customer" ? "/customer/offerings" : "/manufacturer/dashboard"} className="brand">
            StitchTrack {mode === "manufacturer" ? "Operations" : ""}
          </NavLink>
          <button
            type="button"
            className="btn-secondary btn-sm mobile-menu-btn"
            aria-expanded={menuOpen}
            aria-label="Toggle navigation menu"
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            Menu
          </button>
        </div>

        <nav className={`nav-links ${menuOpen ? "open" : ""}`} aria-label="Primary navigation">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}

          {user ? (
            <button type="button" className="btn-secondary btn-sm" onClick={handleLogout}>
              Sign out ({user.full_name})
            </button>
          ) : (
            <>
              <NavLink to="/customer/login" className="nav-link" onClick={() => setMenuOpen(false)}>
                Customer Sign In
              </NavLink>
              <NavLink to="/staff/login" className="nav-link" onClick={() => setMenuOpen(false)}>
                Staff Sign In
              </NavLink>
            </>
          )}
        </nav>
      </header>

      <main className="main-container">
        <Outlet />
      </main>
    </div>
  );
}
