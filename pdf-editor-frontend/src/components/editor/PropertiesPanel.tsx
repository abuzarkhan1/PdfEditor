import { AlertTriangle, CheckCircle2, FileScan, Highlighter, Image as ImageIcon, Info, Loader2, Palette, PenLine, Type } from "lucide-react";
import type { PdfDocument, DocumentStatus } from "../../types/document";
import type {
  AddTextDraft,
  EditOperation,
  HighlightDraft,
  ImageDraft,
  SelectedText,
  SelectionMode,
  SignatureDraft,
  StyleDraft,
  ToolMode,
} from "../../types/editor";
import type { PageStructure } from "../../types/page";

interface PropertiesPanelProps {
  document: PdfDocument;
  pages: PageStructure[];
  status?: DocumentStatus;
  selectedText: SelectedText | null;
  operations: EditOperation[];
  toolMode: ToolMode;
  selectionMode: SelectionMode;
  addTextDraft: AddTextDraft;
  highlightDraft: HighlightDraft;
  imageDraft: ImageDraft;
  signatureDraft: SignatureDraft;
  styleDraft: StyleDraft;
  onAddTextDraftChange: (draft: AddTextDraft) => void;
  onSelectionModeChange: (selectionMode: SelectionMode) => void;
  onHighlightDraftChange: (draft: HighlightDraft) => void;
  onImageDraftChange: (draft: ImageDraft) => void;
  onSignatureDraftChange: (draft: SignatureDraft) => void;
  onStyleDraftChange: (draft: StyleDraft) => void;
  onApplyStyle: () => void;
  isApplyingStyle: boolean;
  isRunningOcr: boolean;
  onRunOcr: () => void;
  errorMessage?: string;
}

export function PropertiesPanel({
  document,
  pages,
  status,
  selectedText,
  operations,
  toolMode,
  selectionMode,
  addTextDraft,
  highlightDraft,
  imageDraft,
  signatureDraft,
  styleDraft,
  onAddTextDraftChange,
  onSelectionModeChange,
  onHighlightDraftChange,
  onImageDraftChange,
  onSignatureDraftChange,
  onStyleDraftChange,
  onApplyStyle,
  isApplyingStyle,
  isRunningOcr,
  onRunOcr,
  errorMessage,
}: PropertiesPanelProps) {
  const activeOperations = operations.filter((operation) => operation.status === "active");
  const latestWarning = activeOperations.flatMap((operation) => operation.quality.warnings)[0];
  const hasOcrText = pages.some((page) => page.spans.some((span) => span.source === "ocr"));
  const showOcrAction = document.is_scanned && !hasOcrText;
  const ocrProgress = Math.round((status?.ocr_progress ?? 0) * 100);

  function handleImageFile(file: File | undefined) {
    if (!file) {
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      onImageDraftChange({
        ...imageDraft,
        data_url: String(reader.result ?? ""),
        file_name: file.name,
      });
    };
    reader.readAsDataURL(file);
  }

  return (
    <aside className="overflow-auto border-l border-slate-900 bg-slate-950/20 backdrop-blur-xl">
      <div className="border-b border-slate-900 px-4 py-3">
        <h2 className="text-sm font-semibold text-slate-100">Properties</h2>
      </div>
      <div className="space-y-4 p-4">
        <section>
          <h3 className="mb-3 text-xs font-semibold uppercase text-slate-400">Selection</h3>
          <div className="grid grid-cols-4 rounded-md border border-slate-900 bg-slate-950/40 p-1">
            {(["span", "word", "line", "block"] as SelectionMode[]).map((mode) => (
              <button
                key={mode}
                className={`h-8 rounded text-xs font-semibold capitalize transition-all duration-150 ${
                  selectionMode === mode ? "bg-indigo-600 text-white shadow-sm" : "text-slate-400 hover:text-slate-200"
                }`}
                onClick={() => onSelectionModeChange(mode)}
              >
                {mode === "span" ? "Text" : mode}
              </button>
            ))}
          </div>
        </section>

        {toolMode === "add" && (
          <section>
            <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase text-slate-400">
              <Type size={14} /> Add Text
            </h3>
            <div className="space-y-3">
              <textarea
                className="min-h-[72px] w-full resize-none rounded-md border border-slate-900 bg-slate-950/40 px-3 py-2 text-sm text-slate-200 outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
                value={addTextDraft.text}
                onChange={(event) => onAddTextDraftChange({ ...addTextDraft, text: event.target.value })}
              />
              <div className="grid grid-cols-[1fr_52px] gap-2">
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Size
                  <input
                    className="text-input mt-1"
                    type="number"
                    min={4}
                    max={120}
                    value={addTextDraft.font_size}
                    onChange={(event) =>
                      onAddTextDraftChange({ ...addTextDraft, font_size: Number(event.target.value) || addTextDraft.font_size })
                    }
                  />
                </label>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Color
                  <input
                    className="mt-1 h-9 w-full rounded-md border border-slate-900 bg-slate-950/40 p-1 cursor-pointer"
                    type="color"
                    value={addTextDraft.color}
                    onChange={(event) => onAddTextDraftChange({ ...addTextDraft, color: event.target.value })}
                  />
                </label>
              </div>
            </div>
          </section>
        )}

        {toolMode === "highlight" && (
          <section>
            <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase text-slate-400">
              <Highlighter size={14} /> Highlight
            </h3>
            <div className="space-y-3">
              <div className="grid grid-cols-[52px_1fr] gap-2">
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Color
                  <input
                    className="mt-1 h-9 w-full rounded-md border border-slate-900 bg-slate-950/40 p-1 cursor-pointer"
                    type="color"
                    value={highlightDraft.color}
                    onChange={(event) => onHighlightDraftChange({ ...highlightDraft, color: event.target.value })}
                  />
                </label>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Opacity
                  <input
                    className="mt-3 w-full accent-indigo-600"
                    type="range"
                    min={10}
                    max={85}
                    value={Math.round(highlightDraft.opacity * 100)}
                    onChange={(event) =>
                      onHighlightDraftChange({ ...highlightDraft, opacity: Number(event.target.value) / 100 })
                    }
                  />
                </label>
              </div>
            </div>
          </section>
        )}

        {toolMode === "redact" && (
          <section className="rounded-md border border-slate-900 bg-slate-950/20 p-3 text-sm">
            <div className="flex items-center gap-2 font-semibold text-slate-200">
              <AlertTriangle size={16} className="text-amber-500" /> Redaction
            </div>
            <p className="mt-1 text-slate-400">Removed from exported PDF.</p>
          </section>
        )}

        {toolMode === "image" && (
          <section>
            <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase text-slate-400">
              <ImageIcon size={14} /> Image
            </h3>
            <div className="space-y-3">
              <input
                className="block w-full text-sm text-slate-450 file:mr-3 file:h-9 file:rounded-md file:border file:border-slate-900 file:bg-slate-950/40 file:px-3 file:text-sm file:font-semibold file:text-slate-300 file:hover:bg-slate-900 cursor-pointer"
                type="file"
                accept="image/png,image/jpeg"
                onChange={(event) => handleImageFile(event.target.files?.[0])}
              />
              <div className="grid grid-cols-2 gap-2">
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Width
                  <input
                    className="text-input mt-1"
                    type="number"
                    min={4}
                    max={1200}
                    value={imageDraft.width}
                    onChange={(event) => onImageDraftChange({ ...imageDraft, width: Number(event.target.value) || imageDraft.width })}
                  />
                </label>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Height
                  <input
                    className="text-input mt-1"
                    type="number"
                    min={4}
                    max={1200}
                    value={imageDraft.height}
                    onChange={(event) => onImageDraftChange({ ...imageDraft, height: Number(event.target.value) || imageDraft.height })}
                  />
                </label>
              </div>
              {imageDraft.data_url && (
                <div className="h-20 overflow-hidden rounded-md border border-slate-900 bg-slate-950/20">
                  <img className="h-full w-full object-contain" src={imageDraft.data_url} alt={imageDraft.file_name ?? "Selected image"} />
                </div>
              )}
            </div>
          </section>
        )}

        {toolMode === "sign" && (
          <section>
            <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase text-slate-400">
              <PenLine size={14} /> Sign
            </h3>
            <div className="space-y-3">
              <input
                className="text-input"
                value={signatureDraft.text}
                onChange={(event) => onSignatureDraftChange({ ...signatureDraft, text: event.target.value })}
              />
              <div className="grid grid-cols-[1fr_52px] gap-2">
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Size
                  <input
                    className="text-input mt-1"
                    type="number"
                    min={4}
                    max={120}
                    value={signatureDraft.font_size}
                    onChange={(event) =>
                      onSignatureDraftChange({ ...signatureDraft, font_size: Number(event.target.value) || signatureDraft.font_size })
                    }
                  />
                </label>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Color
                  <input
                    className="mt-1 h-9 w-full rounded-md border border-slate-900 bg-slate-950/40 p-1 cursor-pointer"
                    type="color"
                    value={signatureDraft.color}
                    onChange={(event) => onSignatureDraftChange({ ...signatureDraft, color: event.target.value })}
                  />
                </label>
              </div>
            </div>
          </section>
        )}

        {selectedText ? (
          <section>
            <h3 className="mb-3 text-xs font-semibold uppercase text-slate-400">Text</h3>
            <div className="space-y-2 text-sm">
              <Property label="Style" value="Auto matched" />
              <Property label="Font" value={selectedText.font ?? "Detected font"} />
              <Property label="Size" value={`${Math.round(selectedText.font_size ?? 12)} px`} />
              <Property label="Color" value={selectedText.color ?? "#000000"} />
              {selectedText.selection_type && <Property label="Selected" value={selectedText.selection_type} />}
              {selectedText.source === "ocr" && <Property label="OCR" value={`${Math.round(selectedText.confidence * 100)}%`} />}
            </div>
          </section>
        ) : (
          <section className="rounded-md border border-slate-900 bg-slate-950/20 p-3">
            <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
              <Info size={16} className="text-indigo-400" /> First edit
            </div>
            <ol className="space-y-1 text-sm text-slate-400">
              <li>1. Click any text to edit it.</li>
              <li>2. Drag items to adjust position.</li>
              <li>3. Export when done.</li>
            </ol>
          </section>
        )}

        {toolMode === "style" && selectedText && (
          <section>
            <h3 className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase text-slate-400">
              <Palette size={14} /> Style
            </h3>
            <div className="space-y-3">
              <div className="grid grid-cols-[1fr_52px] gap-2">
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Size
                  <input
                    className="text-input mt-1"
                    type="number"
                    min={4}
                    max={120}
                    value={styleDraft.font_size}
                    onChange={(event) =>
                      onStyleDraftChange({ ...styleDraft, font_size: Number(event.target.value) || styleDraft.font_size })
                    }
                  />
                </label>
                <label className="text-xs font-semibold uppercase text-slate-400">
                  Color
                  <input
                    className="mt-1 h-9 w-full rounded-md border border-slate-900 bg-slate-950/40 p-1 cursor-pointer"
                    type="color"
                    value={styleDraft.color}
                    onChange={(event) => onStyleDraftChange({ ...styleDraft, color: event.target.value })}
                  />
                </label>
              </div>
              <button className="primary-button w-full" onClick={onApplyStyle} disabled={isApplyingStyle}>
                Apply Style
              </button>
            </div>
          </section>
        )}

        {showOcrAction && (
          <section className="rounded-md border border-slate-900 bg-slate-950/20 p-3">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-sm font-semibold">
                {isRunningOcr ? <Loader2 size={16} className="animate-spin text-indigo-400" /> : <FileScan size={16} className="text-indigo-400" />}
                <span>{isRunningOcr ? "OCR running" : "Scanned PDF"}</span>
              </div>
              <button className="secondary-button h-8" onClick={onRunOcr} disabled={isRunningOcr}>
                OCR
              </button>
            </div>
            {isRunningOcr && (
              <div className="h-2 overflow-hidden rounded-full bg-slate-900">
                <div className="h-full bg-indigo-600 transition-all" style={{ width: `${Math.max(ocrProgress, 8)}%` }} />
              </div>
            )}
            {status?.ocr_error && <p className="mt-2 text-sm text-red-450">{status.ocr_error}</p>}
          </section>
        )}

        {document.is_scanned && hasOcrText && status?.ocr_confidence !== undefined && status.ocr_confidence !== null && (
          <section className="rounded-md border border-emerald-950/30 bg-emerald-950/10 p-3 text-sm text-emerald-450">
            <div className="flex items-center gap-2 font-semibold">
              <CheckCircle2 size={16} /> OCR ready
            </div>
            <p className="mt-1 font-light">Confidence {Math.round(status.ocr_confidence * 100)}%</p>
          </section>
        )}

        <section>
          <h3 className="mb-3 text-xs font-semibold uppercase text-slate-400">Edit Stack</h3>
          <div className="flex items-center gap-2 rounded-md border border-slate-900 bg-slate-950/20 px-3 py-2 text-sm text-slate-300">
            <CheckCircle2 size={16} className="text-emerald-450" />
            <span>{activeOperations.length} active edits</span>
          </div>
        </section>

        {(latestWarning || errorMessage) && (
          <section className="rounded-md border border-amber-950/30 bg-amber-950/10 p-3 text-sm text-amber-400">
            <div className="mb-1 flex items-center gap-2 font-semibold">
              <AlertTriangle size={16} /> Review
            </div>
            <p>{errorMessage ?? latestWarning}</p>
          </section>
        )}
      </div>
    </aside>
  );
}

function Property({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4 border-b border-slate-900 py-1.5">
      <span className="text-slate-450 font-light">{label}</span>
      <span className="max-w-[160px] truncate font-semibold text-slate-205">{value}</span>
    </div>
  );
}
