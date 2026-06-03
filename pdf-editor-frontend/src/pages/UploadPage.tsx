import { ChangeEvent, DragEvent, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { FileUp, FolderOpen, LockKeyhole, RefreshCcw } from "lucide-react";
import { documentApi } from "../api/documentApi";
import { apiErrorMessage } from "../api/client";
import { AuthPanel } from "../components/auth/AuthPanel";
import type { AppRoute } from "../App";
import { fileSize } from "../utils/formatting";

interface UploadPageProps {
  onDocumentReady: (documentId: string) => void;
  onNavigate?: (route: AppRoute) => void;
}

export function UploadPage({ onDocumentReady, onNavigate }: UploadPageProps) {
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const documentsQuery = useQuery({
    queryKey: ["documents"],
    queryFn: documentApi.list,
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => documentApi.upload(file, setProgress),
    onSuccess: (document) => onDocumentReady(document.id),
  });

  function uploadFile(file?: File) {
    if (!file) {
      return;
    }
    setProgress(0);
    uploadMutation.mutate(file);
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setIsDragging(false);
    uploadFile(event.dataTransfer.files[0]);
  }

  function handleFileInput(event: ChangeEvent<HTMLInputElement>) {
    uploadFile(event.target.files?.[0]);
  }

  return (
    <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
      {/* Decorative gradient glow blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-15%] right-[-10%] w-[60%] h-[60%] rounded-full bg-purple-900/15 blur-[150px] pointer-events-none" />

      <div className="mx-auto flex min-h-screen w-full max-w-6xl flex-col px-5 py-6 relative z-10">
        <header className="flex items-center justify-between border-b border-slate-900 pb-4">
          <button className="flex min-w-0 items-center gap-3 text-left hover:opacity-90 transition-opacity duration-150" onClick={() => onNavigate?.("/")} title="ExactPDF home">
            <div className="flex h-9 w-9 items-center justify-center rounded-md bg-indigo-650 text-sm font-semibold text-white shadow-[0_0_10px_rgba(79,70,229,0.3)]">
              EP
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight">ExactPDF</h1>
              <p className="text-xs text-slate-400 font-light">Upload PDF &rarr; OCR when needed &rarr; Edit &rarr; Export Professionally</p>
            </div>
          </button>
          <button className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-800 bg-slate-900/50 text-slate-350 hover:text-white hover:bg-slate-800 transition-all duration-150" onClick={() => documentsQuery.refetch()} title="Refresh documents">
            <RefreshCcw size={16} />
          </button>
        </header>

        <section className="grid flex-1 gap-6 py-6 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="flex min-h-[520px] flex-col justify-center">
            <label
              className={`flex flex-col items-center justify-center gap-4 p-8 rounded-xl border-2 border-dashed transition-all duration-300 cursor-pointer min-h-[400px] ${
                isDragging 
                  ? "border-indigo-500 bg-indigo-500/10 shadow-[0_0_20px_rgba(79,70,229,0.15)]" 
                  : "border-slate-800 bg-slate-950/20 hover:border-slate-700/80 hover:bg-slate-950/40"
              }`}
              onDragOver={(event) => {
                event.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
            >
              <input className="sr-only" type="file" accept="application/pdf,.pdf" onChange={handleFileInput} />
              <div className="flex h-16 w-16 items-center justify-center rounded-full bg-indigo-500/10 text-indigo-400 mb-2">
                <FileUp size={32} strokeWidth={1.8} />
              </div>
              <span className="text-xl font-bold text-white">Upload PDF</span>
              <span className="max-w-md text-center text-sm text-slate-450 font-light leading-relaxed">
                Drop a digital or scanned PDF here, or choose a file to prepare it for exact-style editing.
              </span>
              <span className="inline-flex items-center gap-2 rounded-lg border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-350">
                <LockKeyhole size={16} /> Your file is private and will be automatically deleted after 24 hours.
              </span>
              {uploadMutation.isPending && (
                <div className="mt-2 w-full max-w-sm">
                  <div className="h-1.5 overflow-hidden rounded-full bg-slate-850">
                    <div className="h-full bg-indigo-500 transition-all duration-300" style={{ width: `${Math.max(progress, 8)}%` }} />
                  </div>
                  <p className="mt-2 text-center text-xs text-indigo-300 font-light animate-pulse">Analyzing text and layout...</p>
                </div>
              )}
              {uploadMutation.isError && (
                <p className="max-w-md rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">
                  {apiErrorMessage(uploadMutation.error)}
                </p>
              )}
            </label>
          </div>

          <aside className="border border-slate-850 bg-slate-950/20 backdrop-blur-xl rounded-xl flex flex-col p-4 space-y-4">
            <div>
              <AuthPanel onNavigate={onNavigate} />
            </div>
            
            <div className="flex flex-col flex-1 min-h-0 bg-slate-900/10 border border-slate-900 rounded-lg overflow-hidden">
              <div className="flex items-center justify-between border-b border-slate-900 px-4 py-3 shrink-0">
                <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Recent Documents</h2>
                <FolderOpen size={16} className="text-slate-500" />
              </div>
              <div className="flex-1 overflow-auto p-2 space-y-1.5">
                {documentsQuery.data?.length ? (
                  documentsQuery.data.map((document) => (
                    <button
                      key={document.id}
                      className="w-full text-left p-3 rounded-lg border border-slate-900/40 bg-slate-950/15 hover:border-slate-800 hover:bg-slate-900/40 transition-all duration-150 flex flex-col min-w-0"
                      onClick={() => onDocumentReady(document.id)}
                      title={document.file_name}
                    >
                      <span className="truncate text-sm font-medium text-slate-200 w-full">{document.file_name}</span>
                      <span className="text-xs text-slate-500 font-light mt-1">
                        {document.page_count} pages · {fileSize(document.file_size)}
                      </span>
                    </button>
                  ))
                ) : (
                  <div className="flex h-full items-center justify-center px-4 text-center text-xs text-slate-500 font-light py-12">
                    Uploaded PDFs will appear here.
                  </div>
                )}
              </div>
            </div>
          </aside>
        </section>
      </div>
    </main>
  );
}
