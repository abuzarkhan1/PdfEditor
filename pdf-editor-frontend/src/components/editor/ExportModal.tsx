import { AlertTriangle, Download, X } from "lucide-react";
import type { QualitySummary } from "../../types/editor";

interface ExportModalProps {
  open: boolean;
  quality?: QualitySummary;
  isExporting: boolean;
  errorMessage?: string;
  onClose: () => void;
  onExport: () => void;
}

export function ExportModal({ open, quality, isExporting, errorMessage, onClose, onExport }: ExportModalProps) {
  if (!open) {
    return null;
  }

  const warnings = quality?.warnings ?? [];
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/35 px-4">
      <section className="w-full max-w-md rounded-md bg-white shadow-panel">
        <header className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
          <div>
            <h2 className="text-sm font-semibold">Export PDF</h2>
            <p className="text-xs text-slate-500">Export Quality: {quality?.status ?? "Excellent"}</p>
          </div>
          <button className="icon-button h-8 w-8" onClick={onClose} title="Close">
            <X size={16} />
          </button>
        </header>
        <div className="space-y-3 p-4">
          {warnings.length ? (
            <div className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm text-amber-800">
              <div className="mb-1 flex items-center gap-2 font-semibold">
                <AlertTriangle size={16} /> Review recommended
              </div>
              {warnings.map((warning) => (
                <p key={warning}>{warning}</p>
              ))}
            </div>
          ) : (
            <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
              No major issues found.
            </div>
          )}
          {errorMessage && <p className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">{errorMessage}</p>}
        </div>
        <footer className="flex justify-end gap-2 border-t border-slate-200 px-4 py-3">
          <button className="secondary-button" onClick={onClose}>
            Cancel
          </button>
          <button className="primary-button" onClick={onExport} disabled={isExporting}>
            <Download size={17} /> {isExporting ? "Exporting..." : "Download PDF"}
          </button>
        </footer>
      </section>
    </div>
  );
}

