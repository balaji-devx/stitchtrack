import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { useNavigate } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { authService } from "@/services/authService";

const staffLoginSchema = z.object({
  email: z.string().email("Enter a valid staff email"),
  password: z.string().min(1, "Password is required"),
});

type StaffLoginForm = z.infer<typeof staffLoginSchema>;

export function StaffLoginPage() {
  const [mode, setMode] = useState<"login" | "forgot" | "reset">("login");
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [forgotEmail, setForgotEmail] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const { setSession } = useAuth();
  const navigate = useNavigate();

  const form = useForm<StaffLoginForm>({ resolver: zodResolver(staffLoginSchema) });

  const onLogin = async (values: StaffLoginForm) => {
    setError(null);
    try {
      const res = await authService.loginStaff(values.email, values.password);
      setSession(res.access_token, res.user);
      navigate("/manufacturer/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Staff sign in failed");
    }
  };

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    try {
      const res = await authService.forgotPassword(forgotEmail);
      setInfo(res.message + (res.dev_reset_token ? ` (Dev token: ${res.dev_reset_token})` : ""));
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token);
      }
      setMode("reset");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset request failed");
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setInfo(null);
    try {
      const res = await authService.resetPassword(resetToken, newPassword);
      setInfo(res.message);
      setMode("login");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password reset failed");
    }
  };

  return (
    <div style={{ maxWidth: 460, margin: "0 auto" }}>
      <div className="card">
        <h2>Manufacturer Staff Sign In</h2>
        {error && <div className="alert alert-error">{error}</div>}
        {info && <div className="alert alert-info">{info}</div>}

        {mode === "login" && (
          <form onSubmit={form.handleSubmit(onLogin)} noValidate>
            <div className="form-group">
              <label htmlFor="staff-email">Staff Email</label>
              <input id="staff-email" type="email" {...form.register("email")} />
              {form.formState.errors.email && (
                <span className="muted" style={{ color: "var(--danger)" }}>
                  {form.formState.errors.email.message}
                </span>
              )}
            </div>
            <div className="form-group">
              <label htmlFor="staff-password">Password</label>
              <input id="staff-password" type="password" {...form.register("password")} />
            </div>
            <div className="space-between">
              <button type="submit" disabled={form.formState.isSubmitting}>
                {form.formState.isSubmitting ? "Signing in..." : "Sign In"}
              </button>
              <button type="button" className="btn-secondary btn-sm" onClick={() => setMode("forgot")}>
                Forgot password?
              </button>
            </div>
          </form>
        )}

        {mode === "forgot" && (
          <form onSubmit={handleForgot}>
            <div className="form-group">
              <label htmlFor="forgot-email">Staff Email</label>
              <input
                id="forgot-email"
                type="email"
                required
                value={forgotEmail}
                onChange={(e) => setForgotEmail(e.target.value)}
              />
            </div>
            <div className="flex-row">
              <button type="submit">Request Reset</button>
              <button type="button" className="btn-secondary" onClick={() => setMode("login")}>
                Back to Sign In
              </button>
            </div>
          </form>
        )}

        {mode === "reset" && (
          <form onSubmit={handleReset}>
            <div className="form-group">
              <label htmlFor="reset-token">Reset Token</label>
              <input
                id="reset-token"
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label htmlFor="reset-pass">New Password (min 8 chars)</label>
              <input
                id="reset-pass"
                type="password"
                minLength={8}
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />
            </div>
            <div className="flex-row">
              <button type="submit">Reset Password</button>
              <button type="button" className="btn-secondary" onClick={() => setMode("login")}>
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
