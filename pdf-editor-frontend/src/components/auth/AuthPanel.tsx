import { useQueryClient } from "@tanstack/react-query";
import { LogIn, LogOut, UserPlus } from "lucide-react";
import type { AppRoute } from "../../App";
import { useAuthStore } from "../../store/authStore";

interface AuthPanelProps {
  onNavigate?: (route: AppRoute) => void;
}

export function AuthPanel({ onNavigate }: AuthPanelProps) {
  const queryClient = useQueryClient();
  const { user, clearAuth } = useAuthStore();

  async function logout() {
    clearAuth();
    await queryClient.invalidateQueries({ queryKey: ["documents"] });
  }

  function navigate(route: AppRoute) {
    if (onNavigate) {
      onNavigate(route);
      return;
    }
    window.location.href = route;
  }

  if (user) {
    return (
      <section className="rounded-lg border border-slate-850 bg-slate-900/20 p-3.5">
        <div className="flex items-center justify-between gap-3">
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-white">{user.name}</p>
            <p className="truncate text-xs text-slate-400 font-light mt-0.5">{user.email}</p>
          </div>
          <button className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/30 text-slate-400 hover:text-red-400 hover:bg-red-500/10 hover:border-red-500/20 transition-all duration-150" onClick={logout} title="Sign out">
            <LogOut size={15} />
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-lg border border-indigo-500/25 bg-indigo-500/5 p-3.5">
      <p className="text-sm font-semibold text-indigo-350">Working as guest</p>
      <p className="mt-1 text-xs leading-relaxed text-slate-400 font-light">
        Sign in to keep conversion history, recent PDFs, and authenticated exports together.
      </p>
      <div className="mt-3 grid grid-cols-2 gap-2">
        <button className="flex items-center justify-center gap-1.5 h-9 rounded-lg bg-slate-950/50 hover:bg-slate-900 border border-slate-800 text-xs font-medium text-slate-300 hover:text-white transition-all duration-150" onClick={() => navigate("/login")}>
          <LogIn size={14} /> Sign in
        </button>
        <button className="flex items-center justify-center gap-1.5 h-9 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-medium text-white transition-all duration-150 shadow-[0_0_10px_rgba(79,70,229,0.2)]" onClick={() => navigate("/signup")}>
          <UserPlus size={14} /> Create
        </button>
      </div>
    </section>
  );
}
