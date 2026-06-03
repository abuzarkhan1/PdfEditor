import type { MouseEvent } from "react";
import { FileClock, FileText, LogIn, RefreshCcw, Shield } from "lucide-react";
import type { AppRoute } from "../../App";
import { useAuthStore } from "../../store/authStore";

interface PublicHeaderProps {
  onNavigate: (route: AppRoute) => void;
  theme?: "light" | "dark";
}

export function PublicHeader({ onNavigate, theme = "light" }: PublicHeaderProps) {
  const { user } = useAuthStore();
  function handleNavigate(route: AppRoute) {
    return (event: MouseEvent<HTMLAnchorElement>) => {
      event.preventDefault();
      onNavigate(route);
    };
  }

  return (
    <header className={`public-header ${theme === "dark" ? "is-dark" : ""}`}>
      <a className="brand-link" href="/" onClick={handleNavigate("/")}>
        <span className={`brand-mark ${theme === "dark" ? "is-dark" : ""}`}>EP</span>
        <span>
          <span className={`block text-sm font-bold leading-5 ${theme === "dark" ? "text-white" : "text-slate-950"}`}>ExactPDF</span>
          <span className={`block text-xs ${theme === "dark" ? "text-slate-400" : "text-slate-500"}`}>Professional PDF workspace</span>
        </span>
      </a>
      <nav className="flex items-center gap-2">
        <a className={`secondary-button h-9 ${theme === "dark" ? "bg-slate-900/80 border-slate-800 text-slate-200 hover:bg-slate-800 hover:text-white" : "bg-white"}`} href="/convert" onClick={handleNavigate("/convert")}>
          <RefreshCcw size={15} /> Convert
        </a>
        <a className={`secondary-button h-9 ${theme === "dark" ? "bg-slate-900/80 border-slate-800 text-slate-200 hover:bg-slate-800 hover:text-white" : "bg-white"}`} href="/app/history/conversions" onClick={handleNavigate("/app/history/conversions")}>
          <FileClock size={15} /> History
        </a>
        {user?.role === "admin" && (
          <a className={`secondary-button h-9 ${theme === "dark" ? "bg-slate-900/80 border-slate-800 text-slate-200 hover:bg-slate-800 hover:text-white" : "bg-white"}`} href="/admin/converter" onClick={handleNavigate("/admin/converter")}>
            <Shield size={15} /> Admin
          </a>
        )}
        <a className={`secondary-button h-9 ${theme === "dark" ? "bg-slate-900/80 border-slate-800 text-slate-200 hover:bg-slate-800 hover:text-white" : "bg-white"}`} href="/login" onClick={handleNavigate("/login")}>
          <LogIn size={15} /> Sign in
        </a>
        <a className={`primary-button h-9 ${theme === "dark" ? "bg-indigo-600 hover:bg-indigo-500 border-indigo-700 text-white" : ""}`} href="/app" onClick={handleNavigate("/app")}>
          <FileText size={15} /> Open app
        </a>
      </nav>
    </header>
  );
}
