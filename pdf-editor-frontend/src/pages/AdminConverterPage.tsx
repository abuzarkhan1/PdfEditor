import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Loader2, RefreshCcw, Save, Trash2, XCircle } from "lucide-react";
import type { AppRoute } from "../App";
import { adminConverterApi, type AdminLimit } from "../api/adminConverterApi";
import { apiErrorMessage } from "../api/client";
import { PublicHeader } from "../components/layout/PublicHeader";
import { useAuthStore } from "../store/authStore";

interface AdminConverterPageProps {
  onNavigate: (route: AppRoute) => void;
}

export function AdminConverterPage({ onNavigate }: AdminConverterPageProps) {
  const queryClient = useQueryClient();
  const { user } = useAuthStore();
  const [status, setStatus] = useState("");
  const jobsQuery = useQuery({ queryKey: ["admin-converter-jobs", status], queryFn: () => adminConverterApi.jobs(status) });
  const batchesQuery = useQuery({ queryKey: ["admin-converter-batches", status], queryFn: () => adminConverterApi.batches(status) });
  const limitsQuery = useQuery({ queryKey: ["admin-converter-limits"], queryFn: adminConverterApi.limits });
  const cleanupMutation = useMutation({
    mutationFn: adminConverterApi.cleanupExpired,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["admin-converter-jobs"] });
      queryClient.invalidateQueries({ queryKey: ["admin-converter-batches"] });
    },
  });
  const cancelJobMutation = useMutation({
    mutationFn: adminConverterApi.cancelJob,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-converter-jobs"] }),
  });
  const retryJobMutation = useMutation({
    mutationFn: adminConverterApi.retryJob,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-converter-jobs"] }),
  });
  const cancelBatchMutation = useMutation({
    mutationFn: adminConverterApi.cancelBatch,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-converter-batches"] }),
  });
  const updateLimitMutation = useMutation({
    mutationFn: ({ plan, payload }: { plan: string; payload: Partial<AdminLimit> }) => adminConverterApi.updateLimit(plan, payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["admin-converter-limits"] }),
  });

  if (user?.role !== "admin") {
    return (
      <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
        {/* Decorative gradient glow blobs */}
        <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
        <PublicHeader onNavigate={onNavigate} theme="dark" />
        <section className="max-w-5xl mx-auto px-6 py-12 md:py-16 relative z-10">
          <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-6 backdrop-blur-xl max-w-xl mx-auto text-center space-y-4">
            <p className="text-base font-bold text-red-400">Admin access required</p>
            <p className="text-sm text-slate-400 font-light">Sign in with an admin account to manage converter jobs and limits.</p>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
      {/* Decorative gradient glow blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-15%] right-[-10%] w-[60%] h-[60%] rounded-full bg-purple-900/15 blur-[150px] pointer-events-none" />

      <PublicHeader onNavigate={onNavigate} theme="dark" />
      
      <section className="max-w-5xl mx-auto px-6 py-12 md:py-16 relative z-10 space-y-8">
        <div className="space-y-2">
          <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Admin</p>
          <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight text-white leading-tight">
            Converter operations
          </h1>
          <p className="text-slate-400 font-light max-w-3xl leading-relaxed text-sm md:text-base">
            Manage conversion jobs, batches, retries, cleanup, supported plan limits, and failed work from one operational surface.
          </p>
        </div>

        <div className="flex flex-wrap gap-4 items-center p-4 rounded-xl border border-slate-850 bg-slate-900/20 backdrop-blur-xl relative z-10">
          <label className="flex items-center gap-3">
            <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Status filter</span>
            <select 
              value={status} 
              onChange={(event) => setStatus(event.target.value)}
              className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm"
            >
              <option value="">All</option>
              <option value="pending">Pending</option>
              <option value="running">Running</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
              <option value="canceled">Canceled</option>
            </select>
          </label>
          
          <button className="flex items-center justify-center gap-1.5 h-9 px-3 rounded-lg border border-slate-800 bg-slate-950/50 hover:bg-slate-900 text-xs font-medium text-slate-350 hover:text-white transition-all duration-150 ml-auto" onClick={() => jobsQuery.refetch()} type="button">
            <RefreshCcw size={14} /> Refresh
          </button>
          
          <button className="flex items-center justify-center gap-1.5 h-9 px-3 rounded-lg border border-slate-850 bg-slate-950/50 hover:bg-slate-900 text-xs font-medium text-slate-350 hover:text-white transition-all duration-150" onClick={() => cleanupMutation.mutate()} type="button">
            {cleanupMutation.isPending ? <Loader2 className="animate-spin" size={14} /> : <Trash2 size={14} />}
            Cleanup expired
          </button>
        </div>

        {cleanupMutation.data && (
          <p className="rounded-lg border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-350 relative z-10">
            Deleted {cleanupMutation.data.deleted_count} expired resources.
          </p>
        )}
        
        {[jobsQuery.error, batchesQuery.error, cleanupMutation.error].filter(Boolean).map((error, index) => (
          <p className="rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400 relative z-10" key={index}>
            {apiErrorMessage(error)}
          </p>
        ))}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 relative z-10">
          <section className="border border-slate-850 bg-slate-900/30 backdrop-blur-xl rounded-xl p-5 shadow-2xl flex flex-col min-h-[400px]">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider border-b border-slate-900 pb-3 mb-3">Jobs</h2>
            <div className="flex-1 overflow-auto space-y-2 max-h-[450px] pr-1">
              {jobsQuery.data?.map((job) => (
                <div className="p-3 rounded-lg border border-slate-900 bg-slate-950/15 flex items-center justify-between gap-3" key={job.id}>
                  <div className="flex flex-col min-w-0">
                    <strong className="text-sm font-semibold text-slate-200">
                      {job.source_format.toUpperCase()} to {job.target_format.toUpperCase()}
                    </strong>
                    <span className="text-xs text-slate-500 font-light mt-0.5">{job.status} · {job.id.slice(0, 8)}</span>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/20 text-slate-400 hover:text-red-400 hover:bg-red-500/10 hover:border-red-500/20 transition-all duration-150" onClick={() => cancelJobMutation.mutate(job.id)} title="Cancel job" type="button">
                      <XCircle size={15} />
                    </button>
                    <button className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/20 text-slate-400 hover:text-indigo-400 hover:bg-indigo-500/10 hover:border-indigo-500/20 transition-all duration-150" onClick={() => retryJobMutation.mutate(job.id)} title="Retry job" type="button">
                      <RefreshCcw size={15} />
                    </button>
                  </div>
                </div>
              ))}
              {jobsQuery.data?.length === 0 && <p className="p-4 text-center text-xs text-slate-500 font-light py-12">No jobs match this filter.</p>}
            </div>
          </section>

          <section className="border border-slate-850 bg-slate-900/30 backdrop-blur-xl rounded-xl p-5 shadow-2xl flex flex-col min-h-[400px]">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider border-b border-slate-900 pb-3 mb-3">Batches</h2>
            <div className="flex-1 overflow-auto space-y-2 max-h-[450px] pr-1">
              {batchesQuery.data?.map((batch) => (
                <div className="p-3 rounded-lg border border-slate-900 bg-slate-950/15 flex items-center justify-between gap-3" key={batch.id}>
                  <div className="flex flex-col min-w-0">
                    <strong className="text-sm font-semibold text-slate-200">
                      {batch.job_count} files to {batch.target_format.toUpperCase()}
                    </strong>
                    <span className="text-xs text-slate-500 font-light mt-0.5">{batch.status} · {batch.completed_count}/{batch.job_count} complete</span>
                  </div>
                  <button className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-800 bg-slate-950/20 text-slate-400 hover:text-red-400 hover:bg-red-500/10 hover:border-red-500/20 transition-all duration-150 shrink-0" onClick={() => cancelBatchMutation.mutate(batch.id)} title="Cancel batch" type="button">
                    <XCircle size={15} />
                  </button>
                </div>
              ))}
              {batchesQuery.data?.length === 0 && <p className="p-4 text-center text-xs text-slate-500 font-light py-12">No batches match this filter.</p>}
            </div>
          </section>
        </div>

        <section className="border border-slate-850 bg-slate-900/30 backdrop-blur-xl rounded-xl p-5 md:p-6 shadow-2xl relative z-10">
          <div className="absolute -inset-0.5 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 opacity-5 blur pointer-events-none" />
          <h2 className="text-sm font-bold text-white uppercase tracking-wider border-b border-slate-900 pb-3 mb-4 relative z-10">Plan limits</h2>
          <div className="space-y-4 relative z-10">
            {limitsQuery.data?.map((limit) => (
              <LimitEditor key={limit.plan} limit={limit} isSaving={updateLimitMutation.isPending} onSave={(payload) => updateLimitMutation.mutate({ plan: limit.plan, payload })} />
            ))}
            {limitsQuery.isError && <p className="p-3 text-sm text-red-400">{apiErrorMessage(limitsQuery.error)}</p>}
          </div>
        </section>
      </section>
    </main>
  );
}

function LimitEditor({ limit, isSaving, onSave }: { limit: AdminLimit; isSaving: boolean; onSave: (payload: Partial<AdminLimit>) => void }) {
  const [draft, setDraft] = useState(limit);

  function update(key: keyof AdminLimit, value: string) {
    setDraft((current) => ({ ...current, [key]: Number(value) }));
  }

  return (
    <div className="p-4 rounded-xl border border-slate-900 bg-slate-950/20 flex flex-wrap items-center justify-between gap-4">
      <strong className="text-sm font-bold text-indigo-400 min-w-[80px]">{limit.plan}</strong>
      
      <div className="flex flex-wrap gap-4 items-center flex-1">
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">MB</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.max_file_size_mb} onChange={(event) => update("max_file_size_mb", event.target.value)} type="number" />
        </label>
        
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">Batch</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.max_batch_files} onChange={(event) => update("max_batch_files", event.target.value)} type="number" />
        </label>
        
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">Uploads/d</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.daily_uploads} onChange={(event) => update("daily_uploads", event.target.value)} type="number" />
        </label>
        
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">Convs/d</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.daily_conversions} onChange={(event) => update("daily_conversions", event.target.value)} type="number" />
        </label>
        
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">OCR/d</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.daily_ocr_pages} onChange={(event) => update("daily_ocr_pages", event.target.value)} type="number" />
        </label>
        
        <label className="flex items-center gap-2">
          <span className="text-xs text-slate-450 font-light">Ret (h)</span>
          <input className="w-16 h-8 px-2 rounded border border-slate-850 bg-slate-950/60 text-slate-100 text-xs focus:outline-none focus:border-indigo-500" value={draft.retention_hours} onChange={(event) => update("retention_hours", event.target.value)} type="number" />
        </label>
      </div>

      <button className="flex items-center justify-center gap-1.5 h-8 px-3 rounded bg-indigo-650 hover:bg-indigo-600 text-xs font-semibold text-white transition-all duration-150 shadow-[0_0_10px_rgba(79,70,229,0.15)]" onClick={() => onSave(draft)} type="button">
        {isSaving ? <Loader2 className="animate-spin animate-duration-1000" size={13} /> : <Save size={13} />}
        Save
      </button>
    </div>
  );
}
