import { create } from "zustand";
import type { User } from "../types/auth";

interface AuthStore {
  accessToken: string | null;
  user: User | null;
  setAuth: (accessToken: string, user: User) => void;
  clearAuth: () => void;
}

const token = localStorage.getItem("exactpdf:access-token");
const rawUser = localStorage.getItem("exactpdf:user");

export const useAuthStore = create<AuthStore>((set) => ({
  accessToken: token,
  user: rawUser ? JSON.parse(rawUser) : null,
  setAuth: (accessToken, user) => {
    localStorage.setItem("exactpdf:access-token", accessToken);
    localStorage.setItem("exactpdf:user", JSON.stringify(user));
    set({ accessToken, user });
  },
  clearAuth: () => {
    localStorage.removeItem("exactpdf:access-token");
    localStorage.removeItem("exactpdf:user");
    set({ accessToken: null, user: null });
  },
}));

