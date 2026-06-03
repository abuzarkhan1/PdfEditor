import { apiClient } from "./client";
import type { AuthResponse, User } from "../types/auth";

export const authApi = {
  async me() {
    const response = await apiClient.get<User>("/auth/me");
    return response.data;
  },

  async register(payload: { name: string; email: string; password: string }) {
    const response = await apiClient.post<AuthResponse>("/auth/register", payload);
    return response.data;
  },

  async login(payload: { email: string; password: string }) {
    const response = await apiClient.post<AuthResponse>("/auth/login", payload);
    return response.data;
  },
};
