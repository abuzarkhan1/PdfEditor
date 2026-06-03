import type { MouseEvent } from "react";
import { ArrowRight, CheckCircle2, FileText, LockKeyhole } from "lucide-react";
import type { AppRoute } from "../App";
import { AuthForm } from "../components/auth/AuthForm";
import { PublicHeader } from "../components/layout/PublicHeader";
import { useAuthStore } from "../store/authStore";

interface LoginPageProps {
  onNavigate: (route: AppRoute) => void;
}

export function LoginPage({ onNavigate }: LoginPageProps) {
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
          <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Secure workspace access</p>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white leading-tight">
            Sign in to ExactPDF
          </h1>
          <p className="text-slate-400 font-light leading-relaxed">
            Continue working on your recent PDFs, maintain your document conversion histories, and run the editor with authenticated secure sessions.
          </p>
          <div className="space-y-4 pt-4 border-t border-slate-900/80">
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <CheckCircle2 size={18} className="text-emerald-400 shrink-0" /> Recent documents stay connected to your account
            </span>
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <CheckCircle2 size={18} className="text-emerald-400 shrink-0" /> OCR, redaction, and export jobs use the same secure session
            </span>
            <span className="flex items-center gap-3 text-sm text-slate-300">
              <CheckCircle2 size={18} className="text-emerald-400 shrink-0" /> Guest editing remains available from the app dashboard
            </span>
          </div>
        </div>

        <section className="lg:col-span-6 max-w-md w-full justify-self-center lg:justify-self-end rounded-xl border border-slate-850 bg-slate-900/40 p-6 md:p-8 backdrop-blur-xl shadow-2xl relative">
          <div className="absolute -inset-0.5 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 opacity-10 blur pointer-events-none" />
          {user ? (
            <div className="space-y-5 relative z-10">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400">
                <LockKeyhole size={22} />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">You are signed in</h2>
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
                <h2 className="text-2xl font-bold text-white">Welcome back</h2>
                <p className="mt-2 text-sm text-slate-400 font-light">Use your ExactPDF account to continue editing.</p>
              </div>
              <AuthForm mode="login" onSuccess={() => onNavigate("/app")} />
              <p className="mt-6 text-center text-sm text-slate-400 font-light">
                New to ExactPDF?{" "}
                <a className="font-semibold text-indigo-400 hover:text-indigo-300" href="/signup" onClick={handleNavigate("/signup")}>
                  Create an account
                </a>
              </p>
            </div>
          )}
        </section>
      </section>
    </main>
  );
}
