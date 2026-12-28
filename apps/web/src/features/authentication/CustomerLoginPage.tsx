import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { authService } from "@/services/authService";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email address"),
  phone: z.string().min(6, "Phone number is required"),
  company_name: z.string().optional(),
  address: z.string().optional(),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type LoginForm = z.infer<typeof loginSchema>;
type RegisterForm = z.infer<typeof registerSchema>;

export function CustomerLoginPage() {
  const [tab, setTab] = useState<"login" | "register">("login");
  const [error, setError] = useState<string | null>(null);
  const { setSession } = useAuth();
  const navigate = useNavigate();

  const loginForm = useForm<LoginForm>({ resolver: zodResolver(loginSchema) });
  const registerForm = useForm<RegisterForm>({ resolver: zodResolver(registerSchema) });

  const onLogin = async (values: LoginForm) => {
    setError(null);
    try {
      const res = await authService.loginCustomer(values.email, values.password);
      setSession(res.access_token, res.user);
      navigate("/customer/orders");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed");
    }
  };

  const onRegister = async (values: RegisterForm) => {
    setError(null);
    try {
      const res = await authService.registerCustomer(values);
      setSession(res.access_token, res.user);
      navigate("/customer/offerings");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    }
  };

  return (
    <div style={{ maxWidth: 460, margin: "0 auto" }}>
      <div className="card">
        <div className="flex-row" style={{ marginBottom: "1rem" }}>
          <button
            type="button"
            className={tab === "login" ? "btn" : "btn btn-secondary"}
            onClick={() => {
              setError(null);
              setTab("login");
            }}
          >
            Customer Sign In
          </button>
          <button
            type="button"
            className={tab === "register" ? "btn" : "btn btn-secondary"}
            onClick={() => {
              setError(null);
              setTab("register");
            }}
          >
            Create Account
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        {tab === "login" ? (
          <form onSubmit={loginForm.handleSubmit(onLogin)} noValidate>
            <div className="form-group">
              <label htmlFor="cust-email">Email</label>
              <input id="cust-email" type="email" {...loginForm.register("email")} />
              {loginForm.formState.errors.email && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {loginForm.formState.errors.email.message}
                </span>
              )}
            </div>
            <div className="form-group">
              <label htmlFor="cust-password">Password</label>
              <input id="cust-password" type="password" {...loginForm.register("password")} />
              {loginForm.formState.errors.password && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {loginForm.formState.errors.password.message}
                </span>
              )}
            </div>
            <button type="submit" disabled={loginForm.formState.isSubmitting}>
              {loginForm.formState.isSubmitting ? "Signing in..." : "Sign In"}
            </button>
          </form>
        ) : (
          <form onSubmit={registerForm.handleSubmit(onRegister)} noValidate>
            <div className="form-group">
              <label htmlFor="reg-name">Full Name</label>
              <input id="reg-name" {...registerForm.register("full_name")} />
              {registerForm.formState.errors.full_name && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {registerForm.formState.errors.full_name.message}
                </span>
              )}
            </div>
            <div className="form-group">
              <label htmlFor="reg-email">Email</label>
              <input id="reg-email" type="email" {...registerForm.register("email")} />
              {registerForm.formState.errors.email && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {registerForm.formState.errors.email.message}
                </span>
              )}
            </div>
            <div className="form-group">
              <label htmlFor="reg-phone">Phone Number</label>
              <input id="reg-phone" type="tel" {...registerForm.register("phone")} />
              {registerForm.formState.errors.phone && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {registerForm.formState.errors.phone.message}
                </span>
              )}
            </div>
            <div className="form-group">
              <label htmlFor="reg-company">Company / Boutique (optional)</label>
              <input id="reg-company" {...registerForm.register("company_name")} />
            </div>
            <div className="form-group">
              <label htmlFor="reg-address">Address (optional)</label>
              <input id="reg-address" {...registerForm.register("address")} />
            </div>
            <div className="form-group">
              <label htmlFor="reg-password">Password (min 8 chars)</label>
              <input id="reg-password" type="password" {...registerForm.register("password")} />
              {registerForm.formState.errors.password && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {registerForm.formState.errors.password.message}
                </span>
              )}
            </div>
            <button type="submit" disabled={registerForm.formState.isSubmitting}>
              {registerForm.formState.isSubmitting ? "Creating account..." : "Register"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
