import { useMutation } from "@tanstack/react-query";
import { editorApi } from "../api/editorApi";

export function useUndo(documentId: string) {
  return useMutation({ mutationFn: () => editorApi.undo(documentId) });
}

export function useRedo(documentId: string) {
  return useMutation({ mutationFn: () => editorApi.redo(documentId) });
}

