import { ChangeEvent, DragEvent, useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowRight,
  CheckCircle2,
  Download,
  FileArchive,
  FileImage,
  FileText,
  Loader2,
  RefreshCcw,
  Search,
  UploadCloud,
  XCircle,
} from "lucide-react";
import type { AppRoute } from "../App";
import { converterApi } from "../api/converterApi";
import { apiErrorMessage, assetUrl } from "../api/client";
import { PublicHeader } from "../components/layout/PublicHeader";
import type { ConversionBatch, ConversionJob, ConverterUpload } from "../types/converter";
import { fileSize } from "../utils/formatting";

interface ConverterPageProps {
  onNavigate: (route: AppRoute) => void;
  initialSource?: string;
  initialTarget?: string;
  focusJobId?: string;
}

const ACCEPTED_TYPES =
  ".pdf,.jpg,.jpeg,.png,.webp,.tif,.tiff,.bmp,.txt,.csv,.md,application/pdf,image/*,text/plain,text/csv,text/markdown";
const RASTER_FORMATS = new Set(["jpg", "png", "webp", "tiff", "bmp"]);
const TEXT_FORMATS = new Set(["txt", "csv", "md"]);
const OCR_TARGETS = new Set(["ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"]);
const PDF_UTILITY_TARGETS = new Set(["compressed_pdf", "pdfa"]);
const POPULAR_TOOLS = [
  ["pdf", "png"],
  ["pdf", "txt"],
  ["pdf", "compressed_pdf"],
  ["pdf", "searchable_pdf"],
  ["jpg", "pdf"],
  ["csv", "pdf"],
  ["png", "jpg"],
  ["txt", "pdf"],
] as const;

export function ConverterPage({ onNavigate, initialSource, initialTarget, focusJobId }: ConverterPageProps) {
  const queryClient = useQueryClient();
  const [isDragging, setIsDragging] = useState(false);
  const [progress, setProgress] = useState(0);
  const [uploads, setUploads] = useState<ConverterUpload[]>([]);
  const [activeUploadId, setActiveUploadId] = useState("");
  const [selectedTarget, setSelectedTarget] = useState(initialTarget?.replace(/-/g, "_") ?? "");
  const [job, setJob] = useState<ConversionJob | null>(null);
  const [batch, setBatch] = useState<ConversionBatch | null>(null);
  const [quality, setQuality] = useState(90);
  const [dpi, setDpi] = useState(144);
  const [pageRange, setPageRange] = useState("");
  const [password, setPassword] = useState("");
  const [removeMetadata, setRemoveMetadata] = useState(false);
  const [ocrLanguage, setOcrLanguage] = useState("eng");
  const [pageSize, setPageSize] = useState("auto");
  const [orientation, setOrientation] = useState("auto");
  const [fit, setFit] = useState("contain");
  const [margin, setMargin] = useState(24);
  const [toolSearch, setToolSearch] = useState(initialSource && initialTarget ? `${initialSource} ${initialTarget}` : "");

  const formatsQuery = useQuery({
    queryKey: ["converter-formats"],
    queryFn: converterApi.formats,
  });

  const activeJobQuery = useQuery({
    queryKey: ["converter-job", job?.id],
    queryFn: () => converterApi.getJob(job?.id ?? ""),
    enabled: Boolean(job?.id && ["pending", "queued", "running"].includes(job.status)),
    refetchInterval: 1200,
  });

  const activeBatchQuery = useQuery({
    queryKey: ["converter-batch", batch?.id],
    queryFn: () => converterApi.getBatch(batch?.id ?? ""),
    enabled: Boolean(batch?.id && ["pending", "queued", "running"].includes(batch.status)),
    refetchInterval: 1200,
  });

  const routedJobQuery = useQuery({
    queryKey: ["converter-job", focusJobId],
    queryFn: () => converterApi.getJob(focusJobId ?? ""),
    enabled: Boolean(focusJobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ["pending", "queued", "running"].includes(status) ? 1200 : false;
    },
  });

  const activeUpload = uploads.find((item) => item.id === activeUploadId) ?? uploads[0] ?? null;
  const previewQuery = useQuery({
    queryKey: ["converter-preview", activeUpload?.id],
    queryFn: () => converterApi.previewUpload(activeUpload?.id ?? ""),
    enabled: Boolean(activeUpload?.id),
  });

  const visibleJob = activeJobQuery.data ?? job;
  const visibleBatch = activeBatchQuery.data ?? batch;
  const targets = useMemo(() => {
    if (!uploads.length || !formatsQuery.data?.formats.length) {
      return [];
    }
    return uploads.reduce<string[]>((commonTargets, upload, index) => {
      const uploadTargets = formatsQuery.data.formats.find((item) => item.source === upload.detected_format)?.targets ?? [];
      return index === 0 ? uploadTargets : commonTargets.filter((target) => uploadTargets.includes(target));
    }, []);
  }, [formatsQuery.data, uploads]);

  const sourceFormats = useMemo(() => new Set(uploads.map((item) => item.detected_format)), [uploads]);
  const isRasterTarget = RASTER_FORMATS.has(selectedTarget);
  const isOcrTarget = OCR_TARGETS.has(selectedTarget);
  const isPdfUtilityTarget = PDF_UTILITY_TARGETS.has(selectedTarget);
  const showQuality = Array.from(sourceFormats).some((format) => RASTER_FORMATS.has(format)) || isRasterTarget;
  const showDpi =
    (sourceFormats.has("pdf") && isRasterTarget) ||
    (Array.from(sourceFormats).some((format) => RASTER_FORMATS.has(format)) && selectedTarget === "pdf") ||
    isOcrTarget;
  const showPageRange = sourceFormats.has("pdf");
  const showPassword = uploads.some((upload) => upload.is_encrypted) || sourceFormats.has("pdf");
  const showOcrSettings = isOcrTarget;
  const showMetadata = isPdfUtilityTarget;
  const showImagePdfLayout = selectedTarget === "pdf" && Array.from(sourceFormats).some((format) => RASTER_FORMATS.has(format));
  const routeTitle = initialSource && initialTarget ? `${formatLabel(initialSource)} to ${formatLabel(initialTarget)}` : "Convert PDFs, images, and documents";
  const filteredTools = POPULAR_TOOLS.filter(([source, target]) => `${source} ${target}`.includes(toolSearch.toLowerCase().trim()));

  useEffect(() => {
    if (targets.length && !targets.includes(selectedTarget)) {
      setSelectedTarget(targets[0]);
    }
    if (!targets.length && selectedTarget) {
      setSelectedTarget("");
    }
  }, [selectedTarget, targets]);

  useEffect(() => {
    if (routedJobQuery.data) {
      setJob(routedJobQuery.data);
      setBatch(null);
    }
  }, [routedJobQuery.data]);

  const uploadMutation = useMutation({
    mutationFn: (files: File[]) => converterApi.upload(files, setProgress),
    onSuccess: (uploaded) => {
      setUploads(uploaded);
      setActiveUploadId(uploaded[0]?.id ?? "");
      setJob(null);
      setBatch(null);
    },
  });

  const createJobMutation = useMutation({
    mutationFn: () =>
      converterApi.createJob({
        upload_ids: uploads.map((item) => item.id),
        target_format: selectedTarget,
        settings: buildSettings({
          dpi,
          quality,
          pageRange,
          password,
          removeMetadata,
          ocrLanguage,
          pageSize,
          orientation,
          fit,
          margin,
        }),
      }),
    onSuccess: (response) => {
      setJob(response.job ?? null);
      setBatch(response.batch ?? null);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const runJobMutation = useMutation({
    mutationFn: (jobId: string) => converterApi.runJob(jobId),
    onSuccess: (updatedJob) => {
      setJob(updatedJob);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const cancelJobMutation = useMutation({
    mutationFn: (jobId: string) => converterApi.cancelJob(jobId),
    onSuccess: (updatedJob) => {
      setJob(updatedJob);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const retryJobMutation = useMutation({
    mutationFn: (jobId: string) => converterApi.retryJob(jobId),
    onSuccess: (createdJob) => {
      setJob(createdJob);
      setBatch(null);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const runBatchMutation = useMutation({
    mutationFn: (batchId: string) => converterApi.runBatch(batchId),
    onSuccess: (updatedBatch) => {
      setBatch(updatedBatch);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const cancelBatchMutation = useMutation({
    mutationFn: (batchId: string) => converterApi.cancelBatch(batchId),
    onSuccess: (updatedBatch) => {
      setBatch(updatedBatch);
      queryClient.invalidateQueries({ queryKey: ["converter-history"] });
    },
  });

  const recentJobsQuery = useQuery({
    queryKey: ["converter-history"],
    queryFn: converterApi.history,
  });

  const canConvert = Boolean(uploads.length && selectedTarget && !createJobMutation.isPending);
  const statusLabel = useMemo(() => {
    if (visibleBatch) {
      if (visibleBatch.status === "completed") {
        return visibleBatch.failed_count ? "Completed with issues" : "Batch completed";
      }
      if (visibleBatch.status === "failed") {
        return "Batch failed";
      }
      if (visibleBatch.status === "canceled") {
        return "Batch canceled";
      }
      return `Batch ${Math.round((visibleBatch.progress ?? 0) * 100)}%`;
    }
    if (!visibleJob) {
      return "Ready";
    }
    if (visibleJob.status === "completed") {
      return "Completed";
    }
    if (visibleJob.status === "failed") {
      return "Failed";
    }
    if (visibleJob.status === "canceled") {
      return "Canceled";
    }
    return `${visibleJob.stage.replace(/_/g, " ")} ${Math.round((visibleJob.progress ?? 0) * 100)}%`;
  }, [visibleBatch, visibleJob]);

  function uploadFiles(files: File[]) {
    if (!files.length) {
      return;
    }
    setProgress(0);
    uploadMutation.mutate(files);
  }

  function handleFileInput(event: ChangeEvent<HTMLInputElement>) {
    uploadFiles(Array.from(event.target.files ?? []));
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setIsDragging(false);
    uploadFiles(Array.from(event.dataTransfer.files));
  }

  return (
    <main className="min-h-screen bg-[#070913] text-slate-100 overflow-x-hidden relative selection:bg-indigo-500 selection:text-white">
      {/* Decorative gradient glow blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/20 blur-[120px] pointer-events-none" />
      <div className="absolute top-[20%] right-[-10%] w-[60%] h-[60%] rounded-full bg-purple-900/15 blur-[150px] pointer-events-none" />
      <div className="absolute bottom-[-10%] left-[20%] w-[50%] h-[50%] rounded-full bg-blue-900/10 blur-[130px] pointer-events-none" />

      <PublicHeader onNavigate={onNavigate} theme="dark" />
      <section className="converter-shell relative z-10">
        <div className="converter-heading">
          <p className="text-indigo-400 font-semibold text-xs tracking-wider uppercase">Converter</p>
          <h1 className="text-4xl md:text-5xl font-extrabold tracking-tight text-white leading-tight mt-2">{routeTitle}</h1>
          <p className="text-slate-400 font-light mt-4 max-w-3xl leading-relaxed text-sm md:text-base">
            Upload one file or a compatible batch, choose a shared output, and download individual results or a packaged ZIP.
          </p>
        </div>

        <section className="converter-tool-grid panel border border-slate-850 bg-slate-900/40 backdrop-blur-xl mt-8">
          <div className="converter-tool-grid__bar flex items-center justify-between gap-4">
            <div>
              <p className="text-xs font-bold uppercase text-indigo-400 tracking-wider">Tools</p>
              <h2 className="text-base font-semibold text-white mt-0.5">Popular conversion paths</h2>
            </div>
            <label className="converter-search border border-slate-800 bg-slate-950/60 text-slate-400 flex items-center gap-2 h-9 px-3 rounded-lg focus-within:border-indigo-500 transition-all">
              <Search size={16} />
              <input 
                className="min-w-0 flex-1 border-0 bg-transparent text-slate-200 text-sm outline-none placeholder-slate-500" 
                value={toolSearch} 
                onChange={(event) => setToolSearch(event.target.value)} 
                placeholder="Search tools" 
              />
            </label>
          </div>
          <div className="converter-tool-grid__items mt-4 grid gap-3 grid-cols-2 md:grid-cols-4">
            {filteredTools.map(([source, target]) => (
              <button 
                className="converter-tool-chip border border-slate-800 bg-slate-950/30 text-slate-300 hover:border-indigo-500 hover:bg-slate-900 hover:text-white transition-all duration-150 rounded-lg p-2 flex items-center justify-center gap-2 text-xs font-medium" 
                key={`${source}-${target}`} 
                onClick={() => onNavigate(`/convert/${source}-to-${target}`)} 
                type="button"
              >
                <span>{formatLabel(source)}</span>
                <ArrowRight size={12} className="text-indigo-400" />
                <span>{formatLabel(target)}</span>
              </button>
            ))}
          </div>
        </section>

        <div className="converter-workspace">
          <section className="converter-tool panel border border-slate-850 bg-slate-900/40 backdrop-blur-xl flex flex-col">
            <label
              className={`flex flex-col min-h-[260px] cursor-pointer items-center justify-center gap-3 border-b border-dashed border-slate-800 p-8 text-center transition-all duration-150 bg-slate-950/10 ${
                isDragging ? "border-indigo-500 bg-indigo-500/10" : "hover:bg-slate-950/30"
              }`}
              onDragOver={(event) => {
                event.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
            >
              <input className="sr-only" type="file" accept={ACCEPTED_TYPES} multiple onChange={handleFileInput} />
              <UploadCloud size={34} className="text-indigo-400" />
              <span className="text-lg font-bold text-white">Upload source files</span>
              <span className="max-w-lg text-center text-sm leading-relaxed text-slate-400 font-light">
                Supports PDF, JPG, PNG, WebP, TIFF, BMP, TXT, CSV, and Markdown. Batch files must share a supported output.
              </span>
              {uploadMutation.isPending && (
                <div className="mt-4 w-full max-w-sm">
                  <div className="h-1.5 overflow-hidden rounded-full bg-slate-850">
                    <div className="h-full bg-indigo-500 transition-all duration-300" style={{ width: `${Math.max(progress, 8)}%` }} />
                  </div>
                  <p className="mt-2 text-center text-xs text-slate-400 font-light animate-pulse">Uploading and validating...</p>
                </div>
              )}
            </label>

            {uploadMutation.isError && (
              <p className="m-4 rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">
                {apiErrorMessage(uploadMutation.error)}
              </p>
            )}

            {uploads.length > 0 && (
              <div className="converter-file-list border-b border-slate-900 bg-slate-950/10 p-4 space-y-2">
                {uploads.map((upload) => (
                  <button
                    className={`flex w-full min-h-[48px] items-center gap-3 border rounded-lg px-3 py-2 text-left transition-all duration-150 ${
                      activeUpload?.id === upload.id 
                        ? "border-indigo-500 bg-indigo-500/10 text-white" 
                        : "border-slate-900 bg-slate-950/15 hover:border-slate-800 hover:bg-slate-900/40 text-slate-300"
                    }`}
                    key={upload.id}
                    onClick={() => setActiveUploadId(upload.id)}
                    type="button"
                  >
                    {upload.detected_format === "pdf" || TEXT_FORMATS.has(upload.detected_format) ? (
                      <FileText size={18} className="text-indigo-400 shrink-0" />
                    ) : (
                      <FileImage size={18} className="text-indigo-400 shrink-0" />
                    )}
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-semibold">{upload.original_name}</span>
                      <span className="block truncate text-xs text-slate-500 font-light mt-0.5">{uploadMetadata(upload)}</span>
                    </span>
                    <CheckCircle2 size={17} className="text-emerald-405 shrink-0 ml-auto" />
                  </button>
                ))}
              </div>
            )}

            {activeUpload && (
              <div className="converter-preview border-b border-slate-900 bg-slate-950/5 p-4">
                <div className="flex items-center justify-between gap-12 mb-2 text-slate-400 text-xs font-semibold uppercase tracking-wider">
                  <span>Preview</span>
                  {previewQuery.data?.truncated && <small className="text-slate-505 font-light text-xs normal-case">First section shown</small>}
                </div>
                {previewQuery.isLoading && (
                  <div className="flex min-h-[140px] items-center justify-center gap-2 border border-dashed border-slate-800 rounded-lg bg-slate-950/20 text-slate-500 text-xs font-semibold">
                    <Loader2 className="animate-spin text-indigo-400" size={16} />
                    Loading preview...
                  </div>
                )}
                {previewQuery.isError && (
                  <div className="flex min-h-[140px] items-center justify-center gap-2 border border-dashed border-slate-800 rounded-lg bg-slate-950/20 text-red-400 text-xs font-semibold">
                    {apiErrorMessage(previewQuery.error)}
                  </div>
                )}
                {previewQuery.data?.preview_type === "image" && previewQuery.data.data_url && (
                  <img className="converter-preview__image block max-h-[360px] w-full border border-slate-900 rounded-lg bg-slate-950/40 object-contain" src={previewQuery.data.data_url} alt={`${previewQuery.data.title} preview`} />
                )}
                {previewQuery.data?.preview_type === "text" && (
                  <pre className="max-h-[260px] overflow-auto border border-slate-900 rounded-lg bg-slate-950/40 p-4 text-slate-300 text-xs font-mono whitespace-pre-wrap leading-relaxed">{previewQuery.data.text || ""}</pre>
                )}
                {previewQuery.data?.preview_type === "table" && (
                  <div className="max-h-[260px] overflow-auto border border-slate-900 rounded-lg bg-slate-950/40">
                    <table className="w-full border-collapse text-slate-300 text-xs text-left">
                      <tbody>
                        {(previewQuery.data.rows ?? []).map((row, rowIndex) => (
                          <tr key={`${row.join("-")}-${rowIndex}`}>
                            {row.map((cell, cellIndex) => (
                              <td className="max-w-[240px] border-b border-slate-900 p-2.5 overflow-hidden text-ellipsis whitespace-nowrap text-slate-350" key={`${cell}-${cellIndex}`}>{cell}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            <div className="converter-settings grid gap-4 p-4 border-b border-slate-900 grid-cols-1 sm:grid-cols-2 md:grid-cols-3">
              <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                <span>Output format</span>
                <select 
                  className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                  value={selectedTarget} 
                  onChange={(event) => setSelectedTarget(event.target.value)} 
                  disabled={!uploads.length || !targets.length}
                >
                  {!uploads.length && <option>Upload files first</option>}
                  {uploads.length > 0 && !targets.length && <option>No shared output</option>}
                  {targets.map((target) => (
                    <option value={target} key={target}>
                      {target.toUpperCase()}
                    </option>
                  ))}
                </select>
              </label>
              {showQuality && (
                <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                  <span>Quality</span>
                  <input 
                    className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                    type="number" 
                    min={1} 
                    max={100} 
                    value={quality} 
                    onChange={(event) => setQuality(Number(event.target.value))} 
                  />
                </label>
              )}
              {showDpi && (
                <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                  <span>DPI</span>
                  <input 
                    className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                    type="number" 
                    min={72} 
                    max={300} 
                    value={dpi} 
                    onChange={(event) => setDpi(Number(event.target.value))} 
                  />
                </label>
              )}
              {showPageRange && (
                <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                  <span>Pages</span>
                  <input 
                    className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                    value={pageRange} 
                    onChange={(event) => setPageRange(event.target.value)} 
                    placeholder="All or 1-3,5" 
                  />
                </label>
              )}
              {showPassword && (
                <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                  <span>Password</span>
                  <input 
                    className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                    value={password} 
                    onChange={(event) => setPassword(event.target.value)} 
                    placeholder="For locked PDFs" 
                    type="password" 
                  />
                </label>
              )}
              {showOcrSettings && (
                <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                  <span>OCR language</span>
                  <select 
                    className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                    value={ocrLanguage} 
                    onChange={(event) => setOcrLanguage(event.target.value)}
                  >
                    <option value="eng">English</option>
                    <option value="spa">Spanish</option>
                    <option value="fra">French</option>
                    <option value="deu">German</option>
                    <option value="ara">Arabic</option>
                  </select>
                </label>
              )}
              {showImagePdfLayout && (
                <>
                  <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                    <span>Page size</span>
                    <select 
                      className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                      value={pageSize} 
                      onChange={(event) => setPageSize(event.target.value)}
                    >
                      <option value="auto">Auto</option>
                      <option value="letter">Letter</option>
                      <option value="legal">Legal</option>
                      <option value="a4">A4</option>
                    </select>
                  </label>
                  <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                    <span>Fit</span>
                    <select 
                      className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                      value={fit} 
                      onChange={(event) => setFit(event.target.value)}
                    >
                      <option value="contain">Contain</option>
                      <option value="cover">Cover</option>
                      <option value="stretch">Stretch</option>
                    </select>
                  </label>
                  <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                    <span>Margin</span>
                    <input 
                      className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                      type="number" 
                      min={0} 
                      max={144} 
                      value={margin} 
                      onChange={(event) => setMargin(Number(event.target.value))} 
                    />
                  </label>
                  <label className="flex flex-col gap-1.5 text-slate-450 text-xs font-bold uppercase tracking-wider">
                    <span>Orientation</span>
                    <select 
                      className="bg-slate-950/50 border border-slate-800 text-slate-200 h-9 px-3 rounded-lg focus:outline-none focus:border-indigo-500 text-sm w-full mt-1.5"
                      value={orientation} 
                      onChange={(event) => setOrientation(event.target.value)}
                    >
                      <option value="auto">Auto</option>
                      <option value="portrait">Portrait</option>
                      <option value="landscape">Landscape</option>
                    </select>
                  </label>
                </>
              )}
              {showMetadata && (
                <label className="flex items-center justify-between gap-4 mt-2 sm:mt-6 bg-slate-950/20 px-3 py-2 rounded-lg border border-slate-900 h-9 w-full text-slate-350 text-xs font-bold uppercase tracking-wider cursor-pointer">
                  <span>Remove metadata</span>
                  <input 
                    className="w-4.5 h-4.5 accent-indigo-650 cursor-pointer"
                    checked={removeMetadata} 
                    onChange={(event) => setRemoveMetadata(event.target.checked)} 
                    type="checkbox" 
                  />
                </label>
              )}
            </div>

            <button className="primary-button h-11 w-full text-[15px] font-semibold flex items-center justify-center gap-2 mt-4" disabled={!canConvert} onClick={() => createJobMutation.mutate()}>
              {createJobMutation.isPending ? <Loader2 className="animate-spin" size={17} /> : <RefreshCcw size={17} />}
              {uploads.length > 1 ? "Convert batch" : "Convert file"}
              {!createJobMutation.isPending && <ArrowRight size={17} />}
            </button>

            {createJobMutation.isError && (
              <p className="mx-4 mb-4 rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">
                {apiErrorMessage(createJobMutation.error)}
              </p>
            )}
          </section>

          <aside className="converter-status panel border border-slate-850 bg-slate-900/40 backdrop-blur-xl relative z-10 flex flex-col">
            <div className="border-b border-slate-900 p-4">
              <p className="text-xs font-bold uppercase text-indigo-400 tracking-wider">Job Status</p>
              <h2 className="mt-1 text-xl font-bold text-white">{statusLabel}</h2>
            </div>
            {visibleBatch ? (
              <BatchStatus
                batch={visibleBatch}
                isCanceling={cancelBatchMutation.isPending}
                isRunning={runBatchMutation.isPending}
                error={cancelBatchMutation.error ?? runBatchMutation.error}
                onCancel={() => cancelBatchMutation.mutate(visibleBatch.id)}
                onRun={() => runBatchMutation.mutate(visibleBatch.id)}
              />
            ) : visibleJob ? (
              <JobStatus
                job={visibleJob}
                isCanceling={cancelJobMutation.isPending}
                isRetrying={retryJobMutation.isPending}
                isRunning={runJobMutation.isPending}
                error={cancelJobMutation.error ?? retryJobMutation.error ?? runJobMutation.error}
                onCancel={() => cancelJobMutation.mutate(visibleJob.id)}
                onRetry={() => retryJobMutation.mutate(visibleJob.id)}
                onRun={() => runJobMutation.mutate(visibleJob.id)}
              />
            ) : (
              <div className="flex min-h-[260px] items-center justify-center px-6 text-center text-sm text-slate-500 font-light">
                Conversion details and downloads will appear here.
              </div>
            )}
          </aside>
        </div>

        <section className="converter-history panel border border-slate-855 bg-slate-900/40 backdrop-blur-xl mt-6 relative z-10">
          <div className="flex items-center justify-between border-b border-slate-900 px-4 py-3">
            <h2 className="text-sm font-bold text-white uppercase tracking-wider">Recent Conversions</h2>
            <RefreshCcw size={17} className="text-slate-500 cursor-pointer hover:text-white transition-colors" onClick={() => recentJobsQuery.refetch()} />
          </div>
          <div className="grid gap-2 p-3">
            {recentJobsQuery.data?.length ? (
              recentJobsQuery.data.slice(0, 5).map((recentJob) => (
                <div 
                  className="converter-history-row flex items-center justify-between gap-4 rounded-lg bg-slate-950/15 border border-slate-900 px-4 py-3 text-sm font-medium text-slate-350 hover:border-slate-800 transition-all duration-150 hover:bg-slate-900/40 cursor-pointer" 
                  key={recentJob.id}
                  onClick={() => onNavigate(`/convert/jobs/${recentJob.id}`)}
                >
                  <span className="font-semibold text-slate-200 font-medium">
                    {recentJob.source_format.toUpperCase()} to {recentJob.target_format.toUpperCase()}
                  </span>
                  <span className={`text-xs px-2.5 py-0.5 rounded-full border font-medium ${
                    recentJob.status === "completed" 
                      ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-400" 
                      : recentJob.status === "failed"
                      ? "border-red-500/20 bg-red-500/10 text-red-400"
                      : "border-indigo-500/20 bg-indigo-500/10 text-indigo-405 animate-pulse"
                  }`}>{recentJob.status}</span>
                </div>
              ))
            ) : (
              <p className="p-8 text-center text-sm text-slate-500 font-light">Your conversion history will appear here.</p>
            )}
          </div>
        </section>
      </section>
    </main>
  );
}

function JobStatus({
  job,
  isCanceling,
  isRetrying,
  isRunning,
  error,
  onCancel,
  onRetry,
  onRun,
}: {
  job: ConversionJob;
  isCanceling: boolean;
  isRetrying: boolean;
  isRunning: boolean;
  error: unknown;
  onCancel: () => void;
  onRetry: () => void;
  onRun: () => void;
}) {
  return (
    <div className="space-y-4 p-4">
      <ProgressBar progress={job.progress} />
      <div className="rounded-lg border border-slate-900 bg-slate-950/20 p-4 text-sm">
        <p className="font-semibold text-slate-200">
          {job.source_format.toUpperCase()} to {job.target_format.toUpperCase()}
        </p>
        <p className="mt-1 text-xs text-slate-500 font-light">Engine: {String(job.engine_plan_json.engine ?? "converter")}</p>
      </div>

      {job.status === "pending" && (
        <div className="converter-action-row grid gap-2 grid-cols-2">
          <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onRun}>
            {isRunning ? <Loader2 className="animate-spin" size={16} /> : <RefreshCcw size={16} />}
            Run queued job
          </button>
          <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onCancel}>
            {isCanceling ? <Loader2 className="animate-spin" size={16} /> : <XCircle size={16} />}
            Cancel
          </button>
        </div>
      )}

      {job.status === "running" && (
        <button className="secondary-button h-10 w-full hover:bg-slate-805 transition-all duration-150" onClick={onCancel}>
          {isCanceling ? <Loader2 className="animate-spin" size={16} /> : <XCircle size={16} />}
          Cancel job
        </button>
      )}

      {["failed", "canceled"].includes(job.status) && (
        <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onRetry}>
          {isRetrying ? <Loader2 className="animate-spin" size={16} /> : <RefreshCcw size={16} />}
          Retry conversion
        </button>
      )}

      {job.error_message && <ErrorBox message={job.error_message} />}
      {error ? <ErrorBox message={apiErrorMessage(error)} /> : null}
      <Warnings warnings={job.quality_warnings} />
      <OutputLinks job={job} />
    </div>
  );
}

function BatchStatus({
  batch,
  isCanceling,
  isRunning,
  error,
  onCancel,
  onRun,
}: {
  batch: ConversionBatch;
  isCanceling: boolean;
  isRunning: boolean;
  error: unknown;
  onCancel: () => void;
  onRun: () => void;
}) {
  return (
    <div className="space-y-4 p-4">
      <ProgressBar progress={batch.progress} />
      <div className="rounded-lg border border-slate-900 bg-slate-950/20 p-4 text-sm">
        <p className="font-semibold text-slate-200">
          {batch.job_count} files to {batch.target_format.toUpperCase()}
        </p>
        <p className="mt-1 text-xs text-slate-500 font-light">
          {batch.completed_count} completed · {batch.failed_count} failed
        </p>
      </div>

      {batch.status === "pending" && (
        <div className="converter-action-row grid gap-2 grid-cols-2">
          <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onRun}>
            {isRunning ? <Loader2 className="animate-spin" size={16} /> : <RefreshCcw size={16} />}
            Run batch
          </button>
          <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onCancel}>
            {isCanceling ? <Loader2 className="animate-spin" size={16} /> : <XCircle size={16} />}
            Cancel
          </button>
        </div>
      )}

      {batch.status === "running" && (
        <button className="secondary-button h-10 w-full hover:bg-slate-800 transition-all duration-150" onClick={onCancel}>
          {isCanceling ? <Loader2 className="animate-spin" size={16} /> : <XCircle size={16} />}
          Cancel batch
        </button>
      )}

      {error ? <ErrorBox message={apiErrorMessage(error)} /> : null}
      {batch.zip_download_url && (
        <a className="converter-download flex min-h-[44px] items-center gap-3 border rounded-lg p-3 text-sm font-semibold border-indigo-500/30 bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20 hover:text-indigo-200 transition-all duration-150" href={assetUrl(batch.zip_download_url)} target="_blank" rel="noreferrer">
          <FileArchive size={18} />
          <span className="min-w-0 flex-1 truncate">Download batch ZIP</span>
        </a>
      )}
      <div className="converter-batch-list space-y-2">
        {batch.jobs.map((childJob) => (
          <div className="converter-batch-row flex min-h-[38px] items-center justify-between gap-3 rounded-lg bg-slate-950/15 border border-slate-900 px-3 py-2 text-xs font-medium text-slate-300" key={childJob.id}>
            <span>
              {childJob.source_format.toUpperCase()} to {childJob.target_format.toUpperCase()}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded border font-medium ${
              childJob.status === "completed" 
                ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-400" 
                : childJob.status === "failed"
                ? "border-red-500/20 bg-red-500/10 text-red-400"
                : "border-indigo-500/20 bg-indigo-500/10 text-indigo-405 animate-pulse"
            }`}>{childJob.status}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ProgressBar({ progress }: { progress: number }) {
  return (
    <div className="h-1.5 overflow-hidden rounded-full bg-slate-900">
      <div className="h-full bg-indigo-650 transition-all" style={{ width: `${Math.max((progress ?? 0) * 100, 8)}%` }} />
    </div>
  );
}

function OutputLinks({ job }: { job: ConversionJob }) {
  if (!job.outputs.length) {
    return null;
  }
  return (
    <div className="space-y-2">
      {job.status === "completed" && (
        <a className="converter-download flex min-h-[44px] items-center gap-3 border rounded-lg p-3 text-sm font-semibold border-indigo-500/30 bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20 hover:text-indigo-200 transition-all duration-150" href={assetUrl(converterApi.zipDownloadPath(job.id))} target="_blank" rel="noreferrer">
          <FileArchive size={18} />
          <span className="min-w-0 flex-1 truncate">Download ZIP</span>
        </a>
      )}
      {job.outputs.map((output) => (
        <a
          className="converter-download flex min-h-[44px] items-center gap-3 border rounded-lg p-3 text-sm font-semibold border-indigo-500/30 bg-indigo-500/10 text-indigo-300 hover:bg-indigo-500/20 hover:text-indigo-200 transition-all duration-150"
          href={output.download_url ? assetUrl(output.download_url) : "#"}
          target="_blank"
          rel="noreferrer"
          key={output.id}
        >
          {output.extension === "zip" ? <FileArchive size={18} /> : <Download size={18} />}
          <span className="min-w-0 flex-1 truncate">{output.file_name}</span>
          <span className="text-xs text-slate-500 font-light shrink-0">{fileSize(output.size_bytes)}</span>
        </a>
      ))}
    </div>
  );
}

function Warnings({ warnings }: { warnings: string[] }) {
  return (
    <>
      {warnings.map((warning) => (
        <p className="rounded-lg border border-amber-500/20 bg-amber-500/10 px-3 py-2 text-sm text-amber-400" key={warning}>
          {warning}
        </p>
      ))}
    </>
  );
}

function ErrorBox({ message }: { message: string }) {
  return <p className="rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2 text-sm text-red-400">{message}</p>;
}

function uploadMetadata(upload: ConverterUpload) {
  const parts = [`${upload.detected_format.toUpperCase()}`, fileSize(upload.size_bytes)];
  if (upload.page_count) {
    parts.push(`${upload.page_count} pages`);
  }
  if (upload.image_width && upload.image_height) {
    parts.push(`${upload.image_width}x${upload.image_height}`);
  }
  if (typeof upload.metadata_json.line_count === "number") {
    parts.push(`${upload.metadata_json.line_count} lines`);
  }
  return parts.join(" · ");
}

function buildSettings(values: {
  dpi: number;
  quality: number;
  pageRange: string;
  password: string;
  removeMetadata: boolean;
  ocrLanguage: string;
  pageSize: string;
  orientation: string;
  fit: string;
  margin: number;
}) {
  const settings: Record<string, unknown> = {
    dpi: values.dpi,
    quality: values.quality,
  };
  if (values.pageRange.trim()) {
    settings.page_range = values.pageRange.trim();
  }
  if (values.password) {
    settings.password = values.password;
  }
  if (values.removeMetadata) {
    settings.remove_metadata = true;
  }
  if (values.ocrLanguage) {
    settings.ocr_language = values.ocrLanguage;
  }
  if (values.pageSize !== "auto") {
    settings.page_size = values.pageSize;
  }
  if (values.orientation !== "auto") {
    settings.orientation = values.orientation;
  }
  if (values.fit !== "contain") {
    settings.fit = values.fit;
  }
  if (values.margin !== 24) {
    settings.margin = values.margin;
  }
  return settings;
}

function formatLabel(value: string) {
  return value.replace(/_/g, " ").replace(/-/g, " ").toUpperCase();
}
