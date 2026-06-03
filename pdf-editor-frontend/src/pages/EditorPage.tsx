import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Loader2 } from "lucide-react";
import { apiErrorMessage, assetUrl } from "../api/client";
import { editorApi } from "../api/editorApi";
import { EditorShell } from "../components/editor/EditorShell";
import { ExportModal } from "../components/editor/ExportModal";
import { useDocument } from "../hooks/useDocument";
import { useExport } from "../hooks/useExport";
import { useHitTest } from "../hooks/useHitTest";
import { useOcr } from "../hooks/useOcr";
import { useRedo, useUndo } from "../hooks/useUndoRedo";
import { useEditorStore } from "../store/editorStore";
import type { AddTextDraft, HighlightDraft, ImageDraft, SignatureDraft, StyleDraft } from "../types/editor";
import type { PageStructure } from "../types/page";

interface EditorPageProps {
  documentId: string;
  onCloseDocument: () => void;
}

export function EditorPage({ documentId, onCloseDocument }: EditorPageProps) {
  const queryClient = useQueryClient();
  const { documentQuery, statusQuery, pagesQuery, operationsQuery, qualityQuery } = useDocument(documentId);
  const {
    selectedPage,
    setSelectedPage,
    toolMode,
    setToolMode,
    selectionMode,
    setSelectionMode,
    selectedText,
    setSelectedText,
    exportOpen,
    setExportOpen,
  } = useEditorStore();
  const [addTextDraft, setAddTextDraft] = useState<AddTextDraft>({ text: "New text", font_size: 12, color: "#111827" });
  const [highlightDraft, setHighlightDraft] = useState<HighlightDraft>({ color: "#facc15", opacity: 0.35 });
  const [imageDraft, setImageDraft] = useState<ImageDraft>({ data_url: null, file_name: null, width: 120, height: 80 });
  const [signatureDraft, setSignatureDraft] = useState<SignatureDraft>({ text: "Signature", font_size: 24, color: "#111827" });
  const [styleDraft, setStyleDraft] = useState<StyleDraft>({ font_size: 12, color: "#111827" });
  const hitTestMutation = useHitTest();
  const exportMutation = useExport(documentId);
  const ocrMutation = useOcr(documentId);
  const undoMutation = useUndo(documentId);
  const redoMutation = useRedo(documentId);

  const replaceMutation = useMutation({
    mutationFn: editorApi.replaceText,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const addTextMutation = useMutation({
    mutationFn: editorApi.addText,
    onSuccess: refreshEditingState,
  });

  const addImageMutation = useMutation({
    mutationFn: editorApi.addImage,
    onSuccess: refreshEditingState,
  });

  const addSignatureMutation = useMutation({
    mutationFn: editorApi.addSignature,
    onSuccess: refreshEditingState,
  });

  const deleteTextMutation = useMutation({
    mutationFn: editorApi.deleteText,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const moveTextMutation = useMutation({
    mutationFn: editorApi.moveText,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const styleMutation = useMutation({
    mutationFn: editorApi.updateStyle,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const highlightMutation = useMutation({
    mutationFn: editorApi.highlightText,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const redactMutation = useMutation({
    mutationFn: editorApi.redactText,
    onSuccess: async () => {
      setSelectedText(null);
      await refreshEditingState();
    },
  });

  const pages = pagesQuery.data ?? [];
  const currentPage = pages.find((page) => page.page_number === selectedPage) ?? pages[0];

  useEffect(() => {
    if (pages.length && !pages.some((page) => page.page_number === selectedPage)) {
      setSelectedPage(pages[0].page_number);
    }
  }, [pages, selectedPage, setSelectedPage]);

  useEffect(() => {
    if (!selectedText) {
      return;
    }
    setStyleDraft({
      font_size: Math.round(selectedText.font_size ?? 12),
      color: selectedText.color ?? "#111827",
    });
  }, [selectedText]);

  async function refreshEditingState() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["operations", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["quality", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["document", documentId] }),
    ]);
  }

  async function refreshDocumentState() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["document-status", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["pages", documentId] }),
      queryClient.invalidateQueries({ queryKey: ["document", documentId] }),
    ]);
  }

  async function selectTextAt(page: PageStructure, x: number, y: number) {
    const result = await hitTestMutation.mutateAsync({
      document_id: documentId,
      page_number: page.page_number,
      x,
      y,
      coordinates: "page",
      selection_mode: selectionMode,
    });
    const selection = result.selected ? { ...result, page_number: page.page_number } : null;
    setSelectedText(selection);
    return selection;
  }

  async function handleCanvasPoint(page: PageStructure, x: number, y: number) {
    if (toolMode === "add") {
      const text = addTextDraft.text.trim();
      if (!text) {
        return;
      }
      await addTextMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        x,
        y,
        text,
        font_size: addTextDraft.font_size,
        color: addTextDraft.color,
      });
      return;
    }

    if (toolMode === "image") {
      if (!imageDraft.data_url) {
        return;
      }
      await addImageMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        x,
        y,
        width: imageDraft.width,
        height: imageDraft.height,
        data_url: imageDraft.data_url,
        file_name: imageDraft.file_name,
      });
      return;
    }

    if (toolMode === "sign") {
      const text = signatureDraft.text.trim();
      if (!text) {
        return;
      }
      await addSignatureMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        x,
        y,
        text,
        font_size: signatureDraft.font_size,
        color: signatureDraft.color,
      });
      return;
    }

    if (toolMode === "delete") {
      const selection = await selectTextAt(page, x, y);
      if (!selection?.span_id) {
        return;
      }
      await deleteTextMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        span_id: selection.span_id,
      });
      return;
    }

    if (toolMode === "highlight") {
      const selection = await selectTextAt(page, x, y);
      if (!selection?.span_id) {
        return;
      }
      await highlightMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        span_id: selection.span_id,
        color: highlightDraft.color,
        opacity: highlightDraft.opacity,
      });
      return;
    }

    if (toolMode === "redact") {
      const selection = await selectTextAt(page, x, y);
      if (!selection?.span_id) {
        return;
      }
      await redactMutation.mutateAsync({
        document_id: documentId,
        page_number: page.page_number,
        span_id: selection.span_id,
      });
      return;
    }

    if (toolMode === "move") {
      if (selectedText?.span_id && selectedText.page_number === page.page_number) {
        await moveTextMutation.mutateAsync({
          document_id: documentId,
          page_number: page.page_number,
          span_id: selectedText.span_id,
          x,
          y,
        });
        return;
      }
      await selectTextAt(page, x, y);
      return;
    }

    await selectTextAt(page, x, y);
  }

  async function handleReplace(replacementText: string) {
    if (!selectedText?.span_id) {
      return;
    }
    await replaceMutation.mutateAsync({
      document_id: documentId,
      page_number: selectedText.page_number,
      span_id: selectedText.span_id,
      replacement_text: replacementText,
    });
  }

  async function handleApplyStyle() {
    if (!selectedText?.span_id) {
      return;
    }
    await styleMutation.mutateAsync({
      document_id: documentId,
      page_number: selectedText.page_number,
      span_id: selectedText.span_id,
      font_size: styleDraft.font_size,
      color: styleDraft.color,
    });
  }

  async function handleUndo() {
    await undoMutation.mutateAsync();
    setSelectedText(null);
    await refreshEditingState();
  }

  async function handleRedo() {
    await redoMutation.mutateAsync();
    await refreshEditingState();
  }

  async function handleExport() {
    const job = await exportMutation.mutateAsync();
    await refreshEditingState();
    if (job.download_url) {
      window.open(assetUrl(job.download_url), "_blank", "noopener,noreferrer");
    }
  }

  async function handleRunOcr() {
    await ocrMutation.mutateAsync(false);
    await refreshDocumentState();
  }

  if (documentQuery.isLoading || statusQuery.isLoading || pagesQuery.isLoading || operationsQuery.isLoading || qualityQuery.isLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#070913] text-slate-100 relative selection:bg-indigo-500 selection:text-white">
        <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/10 blur-[100px] pointer-events-none" />
        <div className="flex items-center gap-3 rounded-xl border border-slate-900 bg-slate-950/40 px-5 py-4 backdrop-blur-xl shadow-2xl relative z-10">
          <Loader2 className="animate-spin text-indigo-400" size={20} />
          <span className="text-sm font-semibold text-slate-200">Preparing editor...</span>
        </div>
      </main>
    );
  }

  const loadError = documentQuery.error ?? statusQuery.error ?? pagesQuery.error ?? operationsQuery.error ?? qualityQuery.error;
  if (loadError || !documentQuery.data || !currentPage) {
    if (documentQuery.data && statusQuery.data && statusQuery.data.analysis_status !== "ready") {
      return (
        <main className="flex min-h-screen items-center justify-center bg-[#070913] px-5 text-slate-100 relative selection:bg-indigo-500 selection:text-white">
          <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/10 blur-[100px] pointer-events-none" />
          <div className="border border-slate-850 bg-slate-900/40 backdrop-blur-xl rounded-xl w-full max-w-md p-6 shadow-2xl relative z-10">
            <div className="mb-4 flex items-center gap-3">
              <Loader2 className="animate-spin text-indigo-400" size={22} />
              <div>
                <p className="text-sm font-bold text-white">Preparing editor...</p>
                <p className="text-xs text-slate-400 font-light mt-0.5">Analyzing text and layout</p>
              </div>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-slate-850">
              <div
                className="h-full bg-indigo-500 transition-all duration-300"
                style={{ width: `${Math.max(Math.round((statusQuery.data.analysis_progress ?? 0) * 100), 8)}%` }}
              />
            </div>
            {statusQuery.data.analysis_error && (
              <p className="mt-3 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
                {statusQuery.data.analysis_error}
              </p>
            )}
          </div>
        </main>
      );
    }
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#070913] px-5 text-slate-100 relative selection:bg-indigo-500 selection:text-white">
        <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] rounded-full bg-indigo-900/10 blur-[100px] pointer-events-none" />
        <div className="border border-slate-850 bg-slate-900/40 backdrop-blur-xl rounded-xl max-w-md w-full p-6 text-center shadow-2xl relative z-10">
          <p className="text-sm text-red-400 font-medium">{apiErrorMessage(loadError)}</p>
          <button className="primary-button mt-5 w-full" onClick={onCloseDocument}>
            <ArrowLeft size={16} /> Back to upload
          </button>
        </div>
      </main>
    );
  }

  const isEditingMutationPending =
    replaceMutation.isPending ||
    addTextMutation.isPending ||
    addImageMutation.isPending ||
    addSignatureMutation.isPending ||
    deleteTextMutation.isPending ||
    moveTextMutation.isPending ||
    styleMutation.isPending ||
    highlightMutation.isPending ||
    redactMutation.isPending;
  const editError =
    replaceMutation.error ??
    addTextMutation.error ??
    addImageMutation.error ??
    addSignatureMutation.error ??
    deleteTextMutation.error ??
    moveTextMutation.error ??
    styleMutation.error ??
    highlightMutation.error ??
    redactMutation.error ??
    ocrMutation.error ??
    undoMutation.error ??
    redoMutation.error;

  return (
    <>
      <EditorShell
        document={documentQuery.data}
        pages={pages}
        currentPage={currentPage}
        operations={operationsQuery.data ?? []}
        quality={qualityQuery.data}
        status={statusQuery.data}
        selectedText={selectedText}
        toolMode={toolMode}
        selectionMode={selectionMode}
        addTextDraft={addTextDraft}
        highlightDraft={highlightDraft}
        imageDraft={imageDraft}
        signatureDraft={signatureDraft}
        styleDraft={styleDraft}
        onCloseDocument={onCloseDocument}
        onSelectPage={setSelectedPage}
        onToolModeChange={setToolMode}
        onSelectionModeChange={setSelectionMode}
        onCanvasPoint={handleCanvasPoint}
        onAddTextDraftChange={setAddTextDraft}
        onHighlightDraftChange={setHighlightDraft}
        onImageDraftChange={setImageDraft}
        onSignatureDraftChange={setSignatureDraft}
        onStyleDraftChange={setStyleDraft}
        onApplyStyle={handleApplyStyle}
        onReplace={handleReplace}
        onCancelSelection={() => setSelectedText(null)}
        onUndo={handleUndo}
        onRedo={handleRedo}
        onOpenExport={() => setExportOpen(true)}
        onRunOcr={handleRunOcr}
        isSaving={isEditingMutationPending}
        isBusy={isEditingMutationPending || hitTestMutation.isPending || undoMutation.isPending || redoMutation.isPending || ocrMutation.isPending}
        isRunningOcr={ocrMutation.isPending || statusQuery.data?.ocr_status === "pending" || statusQuery.data?.ocr_status === "running"}
        errorMessage={editError ? apiErrorMessage(editError) : undefined}
      />
      <ExportModal
        open={exportOpen}
        quality={qualityQuery.data}
        isExporting={exportMutation.isPending}
        errorMessage={exportMutation.isError ? apiErrorMessage(exportMutation.error) : undefined}
        onClose={() => setExportOpen(false)}
        onExport={handleExport}
      />
    </>
  );
}
