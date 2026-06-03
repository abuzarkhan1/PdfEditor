import { KeyboardEvent, useEffect, useRef, useState } from "react";
import { Check, X } from "lucide-react";
import type { SelectedText } from "../../types/editor";

interface TextEditOverlayProps {
  selectedText: SelectedText;
  zoom: number;
  isSaving: boolean;
  onCommit: (replacementText: string) => void;
  onCancel: () => void;
}

export function TextEditOverlay({ selectedText, zoom, isSaving, onCommit, onCancel }: TextEditOverlayProps) {
  const [draft, setDraft] = useState(selectedText.text ?? "");
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const bbox = selectedText.bbox ?? [0, 0, 120, 24];
  const [x0, y0, x1, y1] = bbox;

  useEffect(() => {
    setDraft(selectedText.text ?? "");
    requestAnimationFrame(() => textareaRef.current?.focus());
  }, [selectedText.span_id, selectedText.text]);

  function commit() {
    const nextText = draft.trim();
    if (nextText) {
      onCommit(nextText);
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      commit();
    }
    if (event.key === "Escape") {
      onCancel();
    }
  }

  return (
    <div
      data-editor-overlay="true"
      className="absolute z-10 rounded-md border border-blue-600 bg-white p-1 shadow-panel"
      style={{
        left: x0 * zoom,
        top: y0 * zoom,
        width: Math.max((x1 - x0) * zoom + 72, 180),
      }}
    >
      <textarea
        ref={textareaRef}
        className="h-10 w-full resize-none rounded border border-slate-200 px-2 py-1 text-sm outline-none focus:border-blue-600"
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={handleKeyDown}
        style={{
          fontSize: Math.max((selectedText.font_size ?? 12) * zoom, 12),
          color: selectedText.color ?? "#000000",
          minHeight: Math.max((y1 - y0) * zoom + 14, 38),
        }}
      />
      <div className="mt-1 flex justify-end gap-1">
        <button className="icon-button h-8 w-8" onClick={onCancel} title="Cancel" disabled={isSaving}>
          <X size={16} />
        </button>
        <button className="icon-button h-8 w-8 border-blue-700 bg-blue-700 text-white" onClick={commit} title="Apply" disabled={isSaving}>
          <Check size={16} />
        </button>
      </div>
    </div>
  );
}

