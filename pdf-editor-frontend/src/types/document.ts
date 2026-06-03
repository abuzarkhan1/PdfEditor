export interface PdfDocument {
  id: string;
  file_name: string;
  file_size: number;
  mime_type: string;
  original_file_key: string;
  working_file_key: string;
  status: string;
  page_count: number;
  is_encrypted: boolean;
  is_scanned: boolean;
  analysis_status: string;
  analysis_error?: string | null;
  created_at: string;
  updated_at: string;
  expires_at: string;
}

export interface DocumentStatus {
  id: string;
  status: string;
  analysis_status: string;
  analysis_error?: string | null;
  page_count: number;
  analysis_job_id?: string | null;
  analysis_progress?: number | null;
  ocr_status?: string | null;
  ocr_job_id?: string | null;
  ocr_progress?: number | null;
  ocr_error?: string | null;
  ocr_confidence?: number | null;
}
