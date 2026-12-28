import { apiRequest } from "@/services/apiClient";
import { AuthTokenResponse, UserSummary } from "@/types/api";

export const authService = {
  registerCustomer(payload: {
    email: string;
    password: string;
    full_name: string;
    phone: string;
    company_name?: string;
    address?: string;
  }) {
    return apiRequest<AuthTokenResponse>("/auth/customer/register", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuth: true,
    });
  },

  loginCustomer(email: string, password: string) {
    return apiRequest<AuthTokenResponse>("/auth/customer/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
      skipAuth: true,
    });
  },

  loginStaff(email: string, password: string) {
    return apiRequest<AuthTokenResponse>("/auth/staff/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
      skipAuth: true,
    });
  },

  forgotPassword(email: string) {
    return apiRequest<{ message: string; dev_reset_token?: string }>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
      skipAuth: true,
    });
  },

  resetPassword(token: string, new_password: string) {
    return apiRequest<{ message: string }>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, new_password }),
      skipAuth: true,
    });
  },

  changePassword(current_password: string, new_password: string) {
    return apiRequest<{ message: string }>("/auth/change-password", {
      method: "POST",
      body: JSON.stringify({ current_password, new_password }),
    });
  },

  logout() {
    return apiRequest<{ message: string }>("/auth/logout", { method: "POST" });
  },

  getMe() {
    return apiRequest<UserSummary>("/auth/me");
  },
};
