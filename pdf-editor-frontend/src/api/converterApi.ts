import { apiClient } from "./client";
import type {
  ConversionBatch,
  ConversionCreateResponse,
  ConversionJob,
  ConverterFormatsResponse,
  ConverterPreview,
  ConverterUpload,
} from "../types/converter";

export const converterApi = {
  async formats() {
    const response = await apiClient.get<ConverterFormatsResponse>("/converter/formats");
    return response.data;
  },

  async upload(files: File | File[], onProgress?: (progress: number) => void) {
    const form = new FormData();
    const fileList = Array.isArray(files) ? files : [files];
    fileList.forEach((file) => form.append("files", file));
    const response = await apiClient.post<{ uploads: ConverterUpload[] }>("/converter/uploads", form, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (event) => {
        if (event.total && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      },
    });
    return response.data.uploads;
  },

  async createJob(payload: { upload_ids: string[]; target_format: string; settings: Record<string, unknown> }) {
    const response = await apiClient.post<ConversionCreateResponse>("/converter/jobs", payload);
    return response.data;
  },

  async previewUpload(uploadId: string) {
    const response = await apiClient.get<ConverterPreview>(`/converter/uploads/${uploadId}/preview`);
    return response.data;
  },

  async getJob(jobId: string) {
    const response = await apiClient.get<ConversionJob>(`/converter/jobs/${jobId}`);
    return response.data;
  },

  async runJob(jobId: string) {
    const response = await apiClient.post<ConversionJob>(`/converter/jobs/${jobId}/run`);
    return response.data;
  },

  async getBatch(batchId: string) {
    const response = await apiClient.get<ConversionBatch>(`/converter/batches/${batchId}`);
    return response.data;
  },

  async runBatch(batchId: string) {
    const response = await apiClient.post<ConversionBatch>(`/converter/batches/${batchId}/run`);
    return response.data;
  },

  async cancelBatch(batchId: string) {
    const response = await apiClient.post<ConversionBatch>(`/converter/batches/${batchId}/cancel`);
    return response.data;
  },

  async cancelJob(jobId: string) {
    const response = await apiClient.post<ConversionJob>(`/converter/jobs/${jobId}/cancel`);
    return response.data;
  },

  async retryJob(jobId: string, settings?: Record<string, unknown>) {
    const response = await apiClient.post<{ job: ConversionJob }>(`/converter/jobs/${jobId}/retry`, { settings });
    return response.data.job;
  },

  zipDownloadPath(jobId: string) {
    return `/api/converter/jobs/${jobId}/download.zip`;
  },

  async history() {
    const response = await apiClient.get<{ jobs: ConversionJob[] }>("/converter/history");
    return response.data.jobs;
  },
};
