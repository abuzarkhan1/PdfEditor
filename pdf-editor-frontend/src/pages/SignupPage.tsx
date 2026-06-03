import type { MouseEvent } from "react";
import { ArrowRight, BadgeCheck, FileText, ShieldCheck, Users } from "lucide-react";
import type { AppRoute } from "../App";
import { AuthForm } from "../components/auth/AuthForm";
import { PublicHeader } from "../components/layout/PublicHeader";
import { useAuthStore } from "../store/authStore";

interface SignupPageProps {
  onNavigate: (route: AppRoute) => void;
}

export function SignupPage({ onNavigate }: SignupPageProps) {
  const { user } = useAuthStore();

  function handleNavigate(route: AppRoute) {
    return (event: MouseEvent<HTMLAnchorElement>) => {
      event.preventDefault();
      onNavigate(route);
    };
  }

  return (
    <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
      {/* Decorative gradient glow blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] rounded-full bg-purple-900/10 blur-[130px] pointer-events-none" />

      <PublicHeader onNavigate={onNavigate} theme="dark" />
      
      <section className="max-w-6xl mx-auto px-6 py-16 md:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center relative z-10">
        <div className="lg:col-span-6 space-y-6">
          <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Create your workspace</p>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white leading-tight">
            Start editing PDFs professionally
          </h1>
          <p className="text-slate-400 font-light leading-relaxed">
            Create an account for a cleaner document history while the application keeps guest upload and editing available.
          </p>
          
          <div className="flex gap-8 py-4 border-y border-slate-900/80">
            <div>
              <strong className="block text-2xl font-bold text-indigo-400">OCR</strong>
              <span className="text-xs text-slate-400 font-light">Scanned text editing</span>
            </div>
            <div className="border-l border-slate-850 pl-8">
              <strong className="block text-2xl font-bold text-indigo-400">PDF</strong>
              <span className="text-xs text-slate-400 font-light">Redaction and export</span>
            </div>
          </div>

          <div className="space-y-4">
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <BadgeCheck size={18} className="text-emerald-400 shrink-0" /> Keep recent documents linked to your profile
            </span>
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <ShieldCheck size={18} className="text-emerald-400 shrink-0" /> Use the same secure token flow as the editor APIs
            </span>
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <Users size={18} className="text-emerald-400 shrink-0" /> Ready for future plan limits and team workflows
            </span>
          </div>
        </div>

        <section className="lg:col-span-6 max-w-md w-full justify-self-center lg:justify-self-end rounded-xl border border-slate-850 bg-slate-900/40 p-6 md:p-8 backdrop-blur-xl shadow-2xl relative">
          <div className="absolute -inset-0.5 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 opacity-10 blur pointer-events-none" />
          {user ? (
            <div className="space-y-5 relative z-10">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-400">
                <Users size={22} />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">Account ready</h2>
                <p className="mt-1 text-sm text-slate-400">{user.email}</p>
              </div>
              <a 
                className="flex items-center justify-center gap-2 h-11 w-full rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-500 transition-all duration-200 shadow-[0_0_15px_rgba(79,70,229,0.25)]" 
                href="/app" 
                onClick={handleNavigate("/app")}
              >
                <FileText size={17} /> Continue to app <ArrowRight size={17} />
              </a>
            </div>
          ) : (
            <div className="relative z-10">
              <div className="mb-6">
                <h2 className="text-2xl font-bold text-white">Create account</h2>
                <p className="mt-2 text-sm text-slate-400 font-light">Set up your ExactPDF workspace in a few seconds.</p>
              </div>
              <AuthForm mode="register" onSuccess={() => onNavigate("/app")} />
              <p className="mt-6 text-center text-sm text-slate-400 font-light">
                Already have an account?{" "}
                <a className="font-semibold text-indigo-400 hover:text-indigo-300" href="/login" onClick={handleNavigate("/login")}>
                  Sign in
                </a>
              </p>
            </div>
          )}
        </section>
      </section>
    </main>
  );
}
