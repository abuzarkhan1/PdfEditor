import { apiClient } from "./client";
import type { ConversionBatch, ConversionJob } from "../types/converter";

export interface AdminLimit {
  plan: string;
  max_file_size_mb: number;
  max_batch_files: number;
  daily_uploads: number;
  daily_conversions: number;
  daily_ocr_pages: number;
  retention_hours: number;
}

export const adminConverterApi = {
  async jobs(status?: string) {
    const response = await apiClient.get<{ jobs: ConversionJob[] }>("/admin/converter/jobs", {
      params: { status: status || undefined, limit: 100 },
    });
    return response.data.jobs;
  },

  async batches(status?: string) {
    const response = await apiClient.get<{ batches: ConversionBatch[] }>("/admin/converter/batches", {
      params: { status: status || undefined, limit: 100 },
    });
    return response.data.batches;
  },

  async cancelJob(jobId: string) {
    const response = await apiClient.post<ConversionJob>(`/admin/converter/jobs/${jobId}/cancel`);
    return response.data;
  },

  async retryJob(jobId: string) {
    const response = await apiClient.post<{ job?: ConversionJob }>(`/admin/converter/jobs/${jobId}/retry`, {});
    return response.data.job;
  },

  async cancelBatch(batchId: string) {
    const response = await apiClient.post<ConversionBatch>(`/admin/converter/batches/${batchId}/cancel`);
    return response.data;
  },

  async limits() {
    const response = await apiClient.get<{ limits: AdminLimit[] }>("/admin/converter/limits");
    return response.data.limits;
  },

  async updateLimit(plan: string, payload: Partial<AdminLimit>) {
    const response = await apiClient.put<AdminLimit>(`/admin/converter/limits/${plan}`, payload);
    return response.data;
  },

  async cleanupExpired() {
    const response = await apiClient.post<{ deleted_count: number; documents: number; converter_files: number }>("/admin/converter/cleanup-expired");
    return response.data;
  },
};
