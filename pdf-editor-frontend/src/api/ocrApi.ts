import { apiClient } from "./client";

export interface ProcessingJob {
  id: string;
  user_id: string;
  document_id?: string | null;
  job_type: string;
  status: string;
  progress: number;
  error_message?: string | null;
  result_json: Record<string, unknown>;
  created_at: string;
  started_at?: string | null;
  updated_at: string;
  completed_at?: string | null;
}

export const ocrApi = {
  async run(documentId: string, force = false) {
    const response = await apiClient.post<ProcessingJob>(`/ocr/${documentId}/run`, { force });
    return response.data;
  },

  async job(jobId: string) {
    const response = await apiClient.get<ProcessingJob>(`/ocr/jobs/${jobId}`);
    return response.data;
  },
};
