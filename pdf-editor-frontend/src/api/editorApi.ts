import { apiClient } from "./client";
import type { EditOperation, HitTestResult, SelectionMode } from "../types/editor";

export const editorApi = {
  async hitTest(payload: {
    document_id: string;
    page_number: number;
    x: number;
    y: number;
    zoom?: number;
    coordinates?: "page" | "screen";
    selection_mode?: SelectionMode;
  }) {
    const response = await apiClient.post<HitTestResult>("/editor/hit-test", payload);
    return response.data;
  },

  async replaceText(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
    replacement_text: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/replace-text", payload);
    return response.data;
  },

  async addText(payload: {
    document_id: string;
    page_number: number;
    x: number;
    y: number;
    text: string;
    font_size: number;
    color: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/add-text", payload);
    return response.data;
  },

  async addImage(payload: {
    document_id: string;
    page_number: number;
    x: number;
    y: number;
    width: number;
    height: number;
    data_url: string;
    file_name?: string | null;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/add-image", payload);
    return response.data;
  },

  async addSignature(payload: {
    document_id: string;
    page_number: number;
    x: number;
    y: number;
    text: string;
    font_size: number;
    color: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/add-signature", payload);
    return response.data;
  },

  async deleteText(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/delete-text", payload);
    return response.data;
  },

  async moveText(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
    x: number;
    y: number;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/move-text", payload);
    return response.data;
  },

  async updateStyle(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
    font_size?: number;
    color?: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/update-style", payload);
    return response.data;
  },

  async highlightText(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
    color: string;
    opacity: number;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/highlight", payload);
    return response.data;
  },

  async redactText(payload: {
    document_id: string;
    page_number: number;
    span_id: string;
    color?: string;
  }) {
    const response = await apiClient.post<EditOperation>("/editor/redact", payload);
    return response.data;
  },

  async updateOperation(
    operationId: string,
    payload: {
      replacement_text?: string;
      x?: number;
      y?: number;
      font_size?: number;
      color?: string;
    },
  ) {
    const response = await apiClient.put<EditOperation>(`/editor/operations/${operationId}`, payload);
    return response.data;
  },

  async operations(documentId: string) {
    const response = await apiClient.get<{ operations: EditOperation[] }>(`/editor/operations/${documentId}`);
    return response.data.operations;
  },

  async undo(documentId: string) {
    const response = await apiClient.post<EditOperation>("/editor/undo", { document_id: documentId });
    return response.data;
  },

  async redo(documentId: string) {
    const response = await apiClient.post<EditOperation>("/editor/redo", { document_id: documentId });
    return response.data;
  },
};
