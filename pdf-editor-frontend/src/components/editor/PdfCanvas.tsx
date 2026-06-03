import type { PointerEvent } from "react";
import { assetUrl } from "../../api/client";
import { useEditorStore } from "../../store/editorStore";
import type { EditOperation, SelectedText, ToolMode } from "../../types/editor";
import type { PageStructure } from "../../types/page";
import { SelectionBox } from "./SelectionBox";
import { TextEditOverlay } from "./TextEditOverlay";

interface PdfCanvasProps {
  page: PageStructure;
  operations: EditOperation[];
  selectedText: SelectedText | null;
  toolMode: ToolMode;
  onCanvasPoint: (page: PageStructure, x: number, y: number) => void;
  onReplace: (replacementText: string) => void;
  onCancelSelection: () => void;
  isSaving: boolean;
}

export function PdfCanvas({
  page,
  operations,
  selectedText,
  toolMode,
  onCanvasPoint,
  onReplace,
  onCancelSelection,
  isSaving,
}: PdfCanvasProps) {
  const zoom = useEditorStore((state) => state.zoom);
  const activeOperations = operations.filter(
    (operation) => operation.status === "active" && operation.page_number === page.page_number,
  );
  const pageWidth = page.width * zoom;
  const pageHeight = page.height * zoom;

  function handlePointerDown(event: PointerEvent<HTMLDivElement>) {
    if ((event.target as HTMLElement).closest("[data-editor-overlay='true']")) {
      return;
    }
    const rect = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - rect.left) / zoom;
    const y = (event.clientY - rect.top) / zoom;
    onCanvasPoint(page, x, y);
  }

  return (
    <section className="pdf-scrollbar min-w-0 overflow-auto bg-slate-200 p-6">
      <div className="mx-auto w-fit">
        <div
          className={`relative bg-white shadow-panel ${toolMode === "edit" ? "" : "cursor-crosshair"}`}
          style={{ width: pageWidth, height: pageHeight }}
          onPointerDown={handlePointerDown}
        >
          <img
            className="absolute inset-0 h-full w-full select-none"
            src={assetUrl(page.render_url)}
            alt={`Page ${page.page_number}`}
            draggable={false}
          />
          {activeOperations.map((operation) => (
            <OperationPreview key={operation.id} operation={operation} zoom={zoom} />
          ))}
          {selectedText?.page_number === page.page_number && selectedText.bbox && <SelectionBox bbox={selectedText.bbox} zoom={zoom} />}
          {toolMode === "edit" && selectedText?.page_number === page.page_number && selectedText.bbox && (
            <TextEditOverlay
              selectedText={selectedText}
              zoom={zoom}
              isSaving={isSaving}
              onCommit={onReplace}
              onCancel={onCancelSelection}
            />
          )}
        </div>
      </div>
    </section>
  );
}

function OperationPreview({ operation, zoom }: { operation: EditOperation; zoom: number }) {
  if (operation.operation_type === "highlight") {
    return (
      <MarkupBox
        bbox={operation.target.bbox}
        zoom={zoom}
        color={operation.replacement.color || "#facc15"}
        opacity={operation.replacement.opacity ?? 0.35}
      />
    );
  }

  if (operation.operation_type === "redact") {
    return <MarkupBox bbox={operation.target.bbox} zoom={zoom} color={operation.replacement.color || "#000000"} opacity={1} />;
  }

  if (operation.operation_type === "add_image") {
    return <ImagePreview operation={operation} zoom={zoom} />;
  }

  const shouldPatch = operation.operation_type !== "add_text" && operation.operation_type !== "signature";
  const shouldDrawText = operation.operation_type !== "delete_text" && Boolean(operation.replacement.text);
  const patchBox = operation.target.bbox;
  const textBox = operation.replacement.bbox ?? operation.target.bbox;

  return (
    <>
      {shouldPatch && <PatchBox bbox={patchBox} zoom={zoom} />}
      {shouldDrawText && <TextPreview operation={operation} bbox={textBox} zoom={zoom} />}
    </>
  );
}

function ImagePreview({ operation, zoom }: { operation: EditOperation; zoom: number }) {
  const bbox = operation.replacement.bbox ?? operation.target.bbox;
  const [x0, y0, x1, y1] = bbox;
  if (!operation.replacement.asset_url) {
    return null;
  }
  return (
    <img
      className="pointer-events-none absolute object-fill"
      src={assetUrl(operation.replacement.asset_url)}
      alt={operation.replacement.file_name ?? "Inserted image"}
      style={{
        left: x0 * zoom,
        top: y0 * zoom,
        width: Math.max((x1 - x0) * zoom, 4),
        height: Math.max((y1 - y0) * zoom, 4),
      }}
    />
  );
}

function MarkupBox({
  bbox,
  zoom,
  color,
  opacity,
}: {
  bbox: [number, number, number, number];
  zoom: number;
  color: string;
  opacity: number;
}) {
  const [x0, y0, x1, y1] = bbox;
  return (
    <div
      className="pointer-events-none absolute"
      style={{
        left: x0 * zoom,
        top: y0 * zoom,
        width: Math.max((x1 - x0) * zoom, 12),
        height: Math.max((y1 - y0) * zoom, 8),
        backgroundColor: color,
        opacity,
      }}
    />
  );
}

function PatchBox({ bbox, zoom }: { bbox: [number, number, number, number]; zoom: number }) {
  const [x0, y0, x1, y1] = bbox;
  return (
    <div
      className="pointer-events-none absolute bg-white"
      style={{
        left: x0 * zoom,
        top: y0 * zoom - 1,
        width: Math.max((x1 - x0) * zoom, 12),
        height: Math.max((y1 - y0) * zoom + 2, 8),
      }}
    />
  );
}

function TextPreview({
  operation,
  bbox,
  zoom,
}: {
  operation: EditOperation;
  bbox: [number, number, number, number];
  zoom: number;
}) {
  const [x0, y0, x1, y1] = bbox;
  return (
    <div
      className="pointer-events-none absolute overflow-visible px-px"
      style={{
        left: x0 * zoom,
        top: y0 * zoom - 1,
        minWidth: Math.max((x1 - x0) * zoom, 12),
        minHeight: Math.max((y1 - y0) * zoom, 8),
        color: operation.replacement.color,
        fontSize: `${operation.replacement.font_size * zoom}px`,
        lineHeight: 1,
        fontFamily: "Arial, Helvetica, sans-serif",
        whiteSpace: "pre",
      }}
    >
      {operation.replacement.text}
    </div>
  );
}
