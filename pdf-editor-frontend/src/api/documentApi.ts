import { apiClient } from "./client";
import type { DocumentStatus, PdfDocument } from "../types/document";
import type { PageStructure } from "../types/page";

export const documentApi = {
  async upload(file: File, onProgress?: (progress: number) => void) {
    const form = new FormData();
    form.append("file", file);
    const response = await apiClient.post<PdfDocument>("/documents/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (event) => {
        if (event.total && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      },
    });
    return response.data;
  },

  async list() {
    const response = await apiClient.get<{ documents: PdfDocument[] }>("/documents");
    return response.data.documents;
  },

  async get(documentId: string) {
    const response = await apiClient.get<PdfDocument>(`/documents/${documentId}`);
    return response.data;
  },

  async status(documentId: string) {
    const response = await apiClient.get<DocumentStatus>(`/documents/${documentId}/status`);
    return response.data;
  },

  async pages(documentId: string) {
    const response = await apiClient.get<{ pages: PageStructure[] }>(`/documents/${documentId}/pages`);
    return response.data.pages;
  },
};
