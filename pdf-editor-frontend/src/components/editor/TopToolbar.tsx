import { ArrowLeft, Download, Eraser, Highlighter, Image, Move, Palette, PenLine, Redo2, Trash2, Type, Undo2 } from "lucide-react";
import type { PdfDocument } from "../../types/document";
import type { EditOperation, ToolMode } from "../../types/editor";

interface TopToolbarProps {
  document: PdfDocument;
  operations: EditOperation[];
  onCloseDocument: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onOpenExport: () => void;
  toolMode: ToolMode;
  onToolModeChange: (toolMode: ToolMode) => void;
  isBusy: boolean;
}

export function TopToolbar({
  document,
  operations,
  onCloseDocument,
  onUndo,
  onRedo,
  onOpenExport,
  toolMode,
  onToolModeChange,
  isBusy,
}: TopToolbarProps) {
  const activeCount = operations.filter((operation) => operation.status === "active").length;
  const undoneCount = operations.filter((operation) => operation.status === "undone").length;
  const toolButtonClass = (mode: ToolMode) => `tool-button ${toolMode === mode ? "is-active" : ""}`;

  return (
    <header className="flex items-center justify-between bg-slate-950 border-b border-slate-900 px-3">
      <div className="flex min-w-0 items-center gap-2">
        <button className="icon-button" onClick={onCloseDocument} title="Back to upload">
          <ArrowLeft size={18} />
        </button>
        <div className="min-w-0 border-l border-slate-900 pl-3">
          <p className="truncate text-sm font-semibold text-slate-100">{document.file_name}</p>
          <p className="text-xs text-slate-500">{document.page_count} pages</p>
        </div>
      </div>

      <nav className="flex items-center gap-1">
        <button className={toolButtonClass("edit")} title="Edit text" onClick={() => onToolModeChange("edit")}>
          <Type size={17} /> <span>Edit</span>
        </button>
        <button className={toolButtonClass("add")} title="Add text" onClick={() => onToolModeChange("add")}>
          <Type size={17} /> <span>Add</span>
        </button>
        <button className={toolButtonClass("image")} title="Add image" onClick={() => onToolModeChange("image")}>
          <Image size={17} /> <span>Image</span>
        </button>
        <button className={toolButtonClass("sign")} title="Sign" onClick={() => onToolModeChange("sign")}>
          <PenLine size={17} /> <span>Sign</span>
        </button>
        <button className={toolButtonClass("delete")} title="Delete text" onClick={() => onToolModeChange("delete")}>
          <Trash2 size={17} /> <span>Delete</span>
        </button>
        <button className={toolButtonClass("move")} title="Move text" onClick={() => onToolModeChange("move")}>
          <Move size={17} /> <span>Move</span>
        </button>
        <button className={toolButtonClass("style")} title="Style text" onClick={() => onToolModeChange("style")}>
          <Palette size={17} /> <span>Style</span>
        </button>
        <button className={toolButtonClass("highlight")} title="Highlight text" onClick={() => onToolModeChange("highlight")}>
          <Highlighter size={17} /> <span>Mark</span>
        </button>
        <button className={toolButtonClass("redact")} title="Redact text" onClick={() => onToolModeChange("redact")}>
          <Eraser size={17} /> <span>Redact</span>
        </button>
      </nav>

      <div className="flex items-center gap-1">
        <button className="icon-button" onClick={onUndo} disabled={isBusy || activeCount === 0} title="Undo">
          <Undo2 size={18} />
        </button>
        <button className="icon-button" onClick={onRedo} disabled={isBusy || undoneCount === 0} title="Redo">
          <Redo2 size={18} />
        </button>
        <button className="primary-button ml-2" onClick={onOpenExport}>
          <Download size={17} /> Export
        </button>
      </div>
    </header>
  );
}
