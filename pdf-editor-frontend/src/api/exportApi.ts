import { apiClient } from "./client";
import type { ExportJob, QualitySummary } from "../types/editor";

export const exportApi = {
  async previewQuality(documentId: string) {
    const response = await apiClient.post<QualitySummary>(`/export/${documentId}/preview-quality`);
    return response.data;
  },

  async exportDocument(documentId: string) {
    const response = await apiClient.post<ExportJob>(`/export/${documentId}`);
    return response.data;
  },

  async job(jobId: string) {
    const response = await apiClient.get<ExportJob>(`/export/jobs/${jobId}`);
    return response.data;
  },
};

