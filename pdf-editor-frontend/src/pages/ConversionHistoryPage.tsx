import { useQuery } from "@tanstack/react-query";
import { ArrowRight, Download, RefreshCcw } from "lucide-react";
import type { AppRoute } from "../App";
import { converterApi } from "../api/converterApi";
import { apiErrorMessage } from "../api/client";
import { PublicHeader } from "../components/layout/PublicHeader";
import { fileSize } from "../utils/formatting";

interface ConversionHistoryPageProps {
  onNavigate: (route: AppRoute) => void;
}

export function ConversionHistoryPage({ onNavigate }: ConversionHistoryPageProps) {
  const historyQuery = useQuery({
    queryKey: ["converter-history"],
    queryFn: converterApi.history,
  });

  return (
    <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
      {/* Decorative gradient glow blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-15%] right-[-10%] w-[60%] h-[60%] rounded-full bg-purple-900/15 blur-[150px] pointer-events-none" />

      <PublicHeader onNavigate={onNavigate} theme="dark" />
      
      <section className="max-w-5xl mx-auto px-6 py-12 md:py-16 relative z-10 space-y-8">
        <div className="space-y-2">
          <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">History</p>
          <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white leading-tight">
            Conversion history
          </h1>
          <p className="text-slate-400 font-light max-w-3xl leading-relaxed text-sm md:text-base">
            Review previous jobs, inspect failures, retry from the converter, and download completed outputs while they are retained.
          </p>
        </div>

        <section className="border border-slate-850 bg-slate-900/30 backdrop-blur-xl rounded-xl p-5 md:p-6 shadow-2xl relative">
          <div className="absolute -inset-0.5 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 opacity-5 blur pointer-events-none" />
          
          <div className="flex items-center justify-between border-b border-slate-900 pb-4 mb-4 shrink-0 relative z-10">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Recent jobs</h2>
            <button className="flex items-center justify-center gap-1.5 h-9 px-3 rounded-lg border border-slate-800 bg-slate-950/50 hover:bg-slate-900 text-xs font-medium text-slate-350 hover:text-white transition-all duration-150" onClick={() => historyQuery.refetch()} type="button">
              <RefreshCcw size={14} /> Refresh
            </button>
          </div>

          <div className="space-y-2 relative z-10">
            {historyQuery.isLoading && <p className="p-4 text-sm text-slate-500 font-light">Loading conversions...</p>}
            {historyQuery.isError && (
              <p className="rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">
                {apiErrorMessage(historyQuery.error)}
              </p>
            )}
            
            {historyQuery.data?.map((job) => (
              <button 
                className="w-full text-left p-4 rounded-lg border border-slate-900 bg-slate-950/20 hover:border-slate-800 hover:bg-slate-900/40 transition-all duration-150 flex flex-wrap items-center justify-between gap-4" 
                key={job.id} 
                onClick={() => onNavigate(`/convert/jobs/${job.id}`)} 
                type="button"
              >
                <div className="flex flex-col min-w-[200px]">
                  <strong className="text-sm font-semibold text-slate-100">
                    {job.source_format.toUpperCase()} to {job.target_format.toUpperCase()}
                  </strong>
                  <span className="text-xs text-slate-500 font-light mt-1">
                    {new Date(job.created_at).toLocaleString()}
                  </span>
                </div>
                
                <div className="flex items-center gap-6">
                  <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${
                    job.status === "completed" 
                      ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-450" 
                      : job.status === "failed"
                      ? "border-red-500/20 bg-red-500/10 text-red-400"
                      : "border-indigo-500/20 bg-indigo-500/10 text-indigo-400 animate-pulse"
                  }`}>
                    {job.status}
                  </span>
                  
                  <span className="text-xs text-slate-400 font-light min-w-[60px] text-right">
                    {job.outputs.length ? fileSize(job.outputs.reduce((total, output) => total + output.size_bytes, 0)) : "-"}
                  </span>
                  
                  <div className="text-indigo-400 p-1.5 rounded-lg bg-indigo-500/5 group-hover:bg-indigo-650 hover:text-white transition-all">
                    {job.outputs.length ? <Download size={15} /> : <ArrowRight size={15} />}
                  </div>
                </div>
              </button>
            ))}
            
            {historyQuery.data && historyQuery.data.length === 0 && (
              <p className="p-8 text-center text-sm text-slate-500 font-light">No conversions yet.</p>
            )}
          </div>
        </section>
      </section>
    </main>
  );
}
