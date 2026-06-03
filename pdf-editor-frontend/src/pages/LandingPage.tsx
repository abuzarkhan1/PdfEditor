import type { MouseEvent } from "react";
import {
  ArrowRight,
  BadgeCheck,
  ClipboardCheck,
  FileText,
  Layers,
  LockKeyhole,
  ScanText,
  ShieldCheck,
  Sparkles,
  Workflow,
} from "lucide-react";
import type { AppRoute } from "../App";
import { PublicHeader } from "../components/layout/PublicHeader";

interface LandingPageProps {
  onNavigate: (route: AppRoute) => void;
}

const editorCapabilities = [
  { icon: FileText, title: "Exact text editing", body: "Click existing PDF text, replace it, move it, restyle it, and export a clean document." },
  { icon: ScanText, title: "Scanned PDF OCR", body: "Run OCR on image-only pages so words become selectable, editable, and reviewable." },
  { icon: ShieldCheck, title: "Redaction and signatures", body: "Mark, redact, sign, highlight, and add images without leaving the editor." },
  { icon: Workflow, title: "Export confidence", body: "Quality checks and operation planning keep digital and scanned edits on the right path." },
];

const converterTracks = [
  "PDF to images, text, Markdown, CSV, PDF/A, and compressed PDF",
  "Image conversion, image-to-PDF layout controls, resizing, DPI, and batch ZIP output",
  "Text, Markdown, and CSV conversion with delimiter-aware previews",
  "OCR conversion for searchable PDFs, scanned tables, invoices, and receipts",
];

export function LandingPage({ onNavigate }: LandingPageProps) {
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
      <div className="absolute top-[20%] right-[-10%] w-[60%] h-[60%] rounded-full bg-purple-900/15 blur-[150px] pointer-events-none" />
      <div className="absolute bottom-[-10%] left-[20%] w-[50%] h-[50%] rounded-full bg-blue-900/10 blur-[130px] pointer-events-none" />

      <PublicHeader onNavigate={onNavigate} theme="dark" />

      {/* Hero Section */}
      <section className="relative pt-20 pb-24 px-6 md:px-8 max-w-7xl mx-auto flex flex-col items-center text-center">
        {/* Subtle Announcement Badge */}
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-indigo-500/30 bg-indigo-500/10 text-indigo-300 text-xs font-semibold mb-6 animate-pulse">
          <Sparkles size={13} className="text-indigo-400" />
          <span>Precision-Rewrite & OCR Engine 2.0 now live</span>
        </div>

        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight bg-gradient-to-r from-white via-indigo-200 to-indigo-400 bg-clip-text text-transparent leading-[1.1] max-w-4xl">
          Precision PDF Editing, Reimagined
        </h1>
        
        <p className="mt-6 text-lg md:text-xl text-slate-400 max-w-2xl font-light leading-relaxed">
          A professional document workspace for teams that need exact-style PDF text replacement, clean scanned OCR workflows, and secure digital signature exports.
        </p>

        {/* CTA Button Row */}
        <div className="mt-10 flex flex-wrap justify-center gap-4">
          <a 
            className="flex items-center gap-2 h-12 px-6 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-500 transition-all duration-200 shadow-[0_0_20px_rgba(79,70,229,0.35)] hover:shadow-[0_0_25px_rgba(79,70,229,0.5)] transform hover:-translate-y-0.5" 
            href="/app" 
            onClick={handleNavigate("/app")}
          >
            <FileText size={18} /> Start editing free <ArrowRight size={18} />
          </a>
          <a 
            className="flex items-center gap-2 h-12 px-6 rounded-lg border border-slate-800 bg-slate-900/80 text-slate-300 font-medium hover:bg-slate-800 hover:text-white transition-all duration-200 backdrop-blur-md" 
            href="/login" 
            onClick={handleNavigate("/login")}
          >
            <LockKeyhole size={18} /> Sign in to workspace
          </a>
        </div>

        {/* Key proof indicators */}
        <div className="mt-10 flex flex-wrap justify-center gap-6 text-sm text-slate-400 border-t border-slate-900 pt-8 w-full max-w-3xl">
          <span className="flex items-center gap-2">
            <BadgeCheck size={16} className="text-emerald-400" /> Complete scanned PDF OCR
          </span>
          <span className="flex items-center gap-2">
            <BadgeCheck size={16} className="text-emerald-400" /> True redaction security
          </span>
          <span className="flex items-center gap-2">
            <BadgeCheck size={16} className="text-emerald-400" /> Guest & account sessions
          </span>
        </div>

        {/* Floating preview of the actual interface */}
        <div className="mt-16 w-full max-w-5xl rounded-xl border border-slate-800 bg-slate-950/40 p-2 md:p-3 backdrop-blur-xl shadow-[0_20px_50px_rgba(0,0,0,0.5)] relative group">
          <div className="absolute -inset-1 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 opacity-20 blur-xl group-hover:opacity-30 transition-opacity duration-300 pointer-events-none" />
          <img 
            className="w-full rounded-lg border border-slate-900 shadow-2xl relative z-10" 
            src="/exactpdf-editor-preview.jpg" 
            alt="ExactPDF editor workspace mockup" 
          />
        </div>
      </section>

      {/* Editor Capabilities Section */}
      <section className="relative py-24 border-t border-slate-900 bg-slate-950/30">
        <div className="max-w-7xl mx-auto px-6 md:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Workspace Modules</p>
            <h2 className="text-3xl md:text-4xl font-bold mt-2 text-white">Built for complex document operations</h2>
            <p className="mt-4 text-slate-400">
              Upload any PDF, automatically extract logical text spans, modify properties in-place, and export pixel-perfect results instantly.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {editorCapabilities.map((item) => (
              <article 
                className="group relative rounded-xl border border-slate-800 bg-slate-900/40 p-6 hover:border-slate-700/80 transition-all duration-300 hover:shadow-[0_10px_30px_rgba(0,0,0,0.3)] hover:-translate-y-1 backdrop-blur-md" 
                key={item.title}
              >
                <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-indigo-500/10 text-indigo-400 group-hover:bg-indigo-600 group-hover:text-white transition-all duration-300">
                  <item.icon size={22} />
                </div>
                <h3 className="text-lg font-bold mt-5 text-white group-hover:text-indigo-300 transition-colors duration-200">{item.title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{item.body}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Converter Feature Section */}
      <section className="relative py-24 border-t border-slate-900 bg-[#090b16]">
        <div className="max-w-7xl mx-auto px-6 md:px-8 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-5">
            <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Converter Module</p>
            <h2 className="text-3xl md:text-4xl font-bold mt-2 text-white leading-tight">
              Enterprise-grade document conversions
            </h2>
            <p className="mt-4 text-slate-400 leading-relaxed text-sm md:text-base">
              The converter module includes robust formatting coverage, queued worker execution, high security limits, and guest workflow support.
            </p>
            <a 
              className="inline-flex items-center gap-2 h-11 px-5 mt-6 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-all duration-200" 
              href="/convert" 
              onClick={handleNavigate("/convert")}
            >
              Try conversion engine <ArrowRight size={17} />
            </a>
          </div>

          <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {converterTracks.map((track, i) => (
              <div 
                className="flex gap-3 p-5 rounded-lg border border-slate-850 bg-slate-900/30 backdrop-blur-sm" 
                key={i}
              >
                <ClipboardCheck size={20} className="text-indigo-400 shrink-0 mt-0.5" />
                <span className="text-sm text-slate-300 leading-relaxed">{track}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Trust and Safety Section */}
      <section className="relative py-24 border-t border-slate-900 bg-slate-950/20">
        <div className="max-w-7xl mx-auto px-6 md:px-8">
          <div className="text-center max-w-3xl mx-auto mb-16">
            <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Enterprise Security</p>
            <h2 className="text-3xl md:text-4xl font-bold mt-2 text-white">Private by design, secure by workflow</h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <article className="p-6 rounded-xl border border-slate-850 bg-slate-900/20 text-center flex flex-col items-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-emerald-500/10 text-emerald-400 mb-5">
                <LockKeyhole size={24} />
              </div>
              <h3 className="text-lg font-bold text-white">Private files</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                Automatic cleanups, ephemeral guest editing storage, and secure token access keep sensitive documents private.
              </p>
            </article>

            <article className="p-6 rounded-xl border border-slate-850 bg-slate-900/20 text-center flex flex-col items-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-indigo-500/10 text-indigo-450 mb-5">
                <Layers size={24} />
              </div>
              <h3 className="text-lg font-bold text-white">Layer-aware editing</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                Keeps textual spans, annotations, signature layers, and OCR paths segregated for a safe export process.
              </p>
            </article>

            <article className="p-6 rounded-xl border border-slate-850 bg-slate-900/20 text-center flex flex-col items-center">
              <div className="flex h-12 w-12 items-center justify-center rounded-full bg-purple-500/10 text-purple-400 mb-5">
                <Sparkles size={24} />
              </div>
              <h3 className="text-lg font-bold text-white">Quality reviews</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                Monitors OCR word bounds and export size warnings to highlight where review is needed before final saves.
              </p>
            </article>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-900 py-10 bg-slate-950/60 relative z-10 text-center text-xs text-slate-500">
        <p className="mb-2">&copy; {new Date().getFullYear()} ExactPDF. All rights reserved.</p>
        <p>EP is a registered trademark of ExactPDF, Inc.</p>
      </footer>
    </main>
  );
}
