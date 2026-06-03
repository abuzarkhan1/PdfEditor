export interface ConverterFormat {
  source: string;
  targets: string[];
  supports_batch: boolean;
  supports_ocr: boolean;
  settings: string[];
}

export interface ConverterLimits {
  plan?: string | null;
  max_file_size_mb: number;
  max_batch_files: number;
  default_dpi: number;
  daily_uploads?: number | null;
  daily_conversions?: number | null;
  daily_ocr_pages?: number | null;
  retention_hours?: number | null;
}

export interface ConverterFormatsResponse {
  formats: ConverterFormat[];
  limits: Record<string, ConverterLimits>;
}

export interface ConverterUpload {
  id: string;
  user_id: string;
  original_name: string;
  safe_name: string;
  mime_type: string;
  extension: string;
  detected_format: string;
  size_bytes: number;
  page_count?: number | null;
  image_width?: number | null;
  image_height?: number | null;
  is_encrypted: boolean;
  metadata_json: Record<string, unknown>;
  warnings: string[];
  created_at: string;
  expires_at: string;
}

export interface ConverterPreview {
  upload_id: string;
  preview_type: "image" | "text" | "table";
  title: string;
  mime_type: string;
  data_url?: string | null;
  text?: string | null;
  rows?: string[][] | null;
  truncated: boolean;
}

export interface ConvertedFile {
  id: string;
  job_id: string;
  file_name: string;
  mime_type: string;
  extension: string;
  size_bytes: number;
  download_count: number;
  download_url?: string | null;
  created_at: string;
  expires_at: string;
}

export interface ConversionJob {
  id: string;
  user_id: string;
  status: string;
  stage: string;
  source_upload_id: string;
  source_format: string;
  target_format: string;
  settings_json: Record<string, unknown>;
  engine_plan_json: Record<string, unknown>;
  progress: number;
  quality_warnings: string[];
  error_code?: string | null;
  error_message?: string | null;
  outputs: ConvertedFile[];
  created_at: string;
  started_at?: string | null;
  updated_at: string;
  finished_at?: string | null;
  expires_at: string;
}

export interface ConversionBatch {
  id: string;
  user_id: string;
  status: string;
  target_format: string;
  settings_json: Record<string, unknown>;
  progress: number;
  job_count: number;
  completed_count: number;
  failed_count: number;
  summary_json: Record<string, unknown>;
  jobs: ConversionJob[];
  zip_download_url?: string | null;
  created_at: string;
  updated_at: string;
  finished_at?: string | null;
  expires_at: string;
}

export interface ConversionCreateResponse {
  job?: ConversionJob | null;
  batch?: ConversionBatch | null;
}
