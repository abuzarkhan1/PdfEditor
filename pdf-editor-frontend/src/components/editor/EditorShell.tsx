import type { PdfDocument } from "../../types/document";
import type { DocumentStatus } from "../../types/document";
import type {
  AddTextDraft,
  EditOperation,
  HighlightDraft,
  ImageDraft,
  QualitySummary,
  SelectedText,
  SelectionMode,
  SignatureDraft,
  StyleDraft,
  ToolMode,
} from "../../types/editor";
import type { PageStructure } from "../../types/page";
import { PageThumbnails } from "./PageThumbnails";
import { PdfCanvas } from "./PdfCanvas";
import { PropertiesPanel } from "./PropertiesPanel";
import { QualityStatus } from "./QualityStatus";
import { TopToolbar } from "./TopToolbar";
import { ZoomControls } from "./ZoomControls";

interface EditorShellProps {
  document: PdfDocument;
  pages: PageStructure[];
  currentPage: PageStructure;
  operations: EditOperation[];
  quality?: QualitySummary;
  status?: DocumentStatus;
  selectedText: SelectedText | null;
  toolMode: ToolMode;
  selectionMode: SelectionMode;
  addTextDraft: AddTextDraft;
  highlightDraft: HighlightDraft;
  imageDraft: ImageDraft;
  signatureDraft: SignatureDraft;
  styleDraft: StyleDraft;
  onCloseDocument: () => void;
  onSelectPage: (page: number) => void;
  onToolModeChange: (toolMode: ToolMode) => void;
  onSelectionModeChange: (selectionMode: SelectionMode) => void;
  onCanvasPoint: (page: PageStructure, x: number, y: number) => void;
  onAddTextDraftChange: (draft: AddTextDraft) => void;
  onHighlightDraftChange: (draft: HighlightDraft) => void;
  onImageDraftChange: (draft: ImageDraft) => void;
  onSignatureDraftChange: (draft: SignatureDraft) => void;
  onStyleDraftChange: (draft: StyleDraft) => void;
  onApplyStyle: () => void;
  onReplace: (replacementText: string) => void;
  onCancelSelection: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onOpenExport: () => void;
  onRunOcr: () => void;
  isSaving: boolean;
  isBusy: boolean;
  isRunningOcr: boolean;
  errorMessage?: string;
}

export function EditorShell(props: EditorShellProps) {
  return (
    <main className="grid h-screen grid-rows-[56px_minmax(0,1fr)_42px] bg-[#070913] text-slate-100 selection:bg-indigo-500 selection:text-white">
      <TopToolbar
        document={props.document}
        operations={props.operations}
        onCloseDocument={props.onCloseDocument}
        onUndo={props.onUndo}
        onRedo={props.onRedo}
        onOpenExport={props.onOpenExport}
        toolMode={props.toolMode}
        onToolModeChange={props.onToolModeChange}
        isBusy={props.isBusy}
      />
      <section className="grid min-h-0 grid-cols-[160px_minmax(0,1fr)_300px] border-y border-slate-900">
        <PageThumbnails pages={props.pages} selectedPage={props.currentPage.page_number} onSelectPage={props.onSelectPage} />
        <PdfCanvas
          page={props.currentPage}
          operations={props.operations}
          selectedText={props.selectedText}
          toolMode={props.toolMode}
          onCanvasPoint={props.onCanvasPoint}
          onReplace={props.onReplace}
          onCancelSelection={props.onCancelSelection}
          isSaving={props.isSaving}
        />
        <PropertiesPanel
          document={props.document}
          pages={props.pages}
          status={props.status}
          selectedText={props.selectedText}
          operations={props.operations}
          toolMode={props.toolMode}
          selectionMode={props.selectionMode}
          addTextDraft={props.addTextDraft}
          highlightDraft={props.highlightDraft}
          imageDraft={props.imageDraft}
          signatureDraft={props.signatureDraft}
          styleDraft={props.styleDraft}
          onAddTextDraftChange={props.onAddTextDraftChange}
          onSelectionModeChange={props.onSelectionModeChange}
          onHighlightDraftChange={props.onHighlightDraftChange}
          onImageDraftChange={props.onImageDraftChange}
          onSignatureDraftChange={props.onSignatureDraftChange}
          onStyleDraftChange={props.onStyleDraftChange}
          onApplyStyle={props.onApplyStyle}
          isApplyingStyle={props.isSaving}
          isRunningOcr={props.isRunningOcr}
          onRunOcr={props.onRunOcr}
          errorMessage={props.errorMessage}
        />
      </section>
      <footer className="flex items-center justify-between bg-slate-950 border-t border-slate-900 px-3 text-slate-400">
        <ZoomControls />
        <QualityStatus quality={props.quality} />
      </footer>
    </main>
  );
}
