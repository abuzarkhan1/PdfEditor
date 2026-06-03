export type ToolMode = "edit" | "add" | "image" | "sign" | "delete" | "move" | "style" | "highlight" | "redact";
export type SelectionMode = "span" | "word" | "line" | "block";

export interface AddTextDraft {
  text: string;
  font_size: number;
  color: string;
}

export interface StyleDraft {
  font_size: number;
  color: string;
}

export interface HighlightDraft {
  color: string;
  opacity: number;
}

export interface ImageDraft {
  data_url: string | null;
  file_name: string | null;
  width: number;
  height: number;
}

export interface SignatureDraft {
  text: string;
  font_size: number;
  color: string;
}

export interface HitTestResult {
  selected: boolean;
  span_id?: string | null;
  selection_id?: string | null;
  selection_type?: SelectionMode | null;
  text?: string | null;
  bbox?: [number, number, number, number] | null;
  font?: string | null;
  font_size?: number | null;
  font_weight?: string | null;
  font_style?: string | null;
  color?: string | null;
  baseline?: number | null;
  confidence: number;
  source?: "pdf" | "ocr" | "user" | null;
  ocr?: {
    block_num?: number;
    par_num?: number;
    line_num?: number;
    word_num?: number;
    raw_confidence?: number;
  } | null;
}

export interface SelectedText extends HitTestResult {
  page_number: number;
}

export interface EditOperation {
  id: string;
  document_id: string;
  page_number: number;
  operation_type: string;
  target: {
    span_id: string;
    bbox: [number, number, number, number];
    old_text: string;
    baseline: number;
    source?: "pdf" | "ocr" | "user";
    confidence?: number;
    ocr?: Record<string, unknown> | null;
  };
  replacement: {
    text: string;
    font: string;
    font_size: number;
    color: string;
    opacity?: number;
    alignment: string;
    x?: number;
    y?: number;
    width?: number;
    height?: number;
    bbox?: [number, number, number, number];
    baseline?: number;
    asset_key?: string;
    asset_url?: string;
    mime_type?: string;
    file_name?: string;
  };
  strategy: string;
  strategy_label: string;
  quality: {
    font_match: string;
    layout_risk: string;
    background_match: string;
    text_overflow: boolean;
    style_score: number;
    warnings: string[];
    ocr_confidence?: number | null;
  };
  order_index: number;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface QualitySummary {
  status: string;
  score: number;
  font_match: string;
  layout_risk: string;
  background_match: string;
  text_overflow: boolean;
  warnings: string[];
}

export interface ExportJob {
  id: string;
  document_id: string;
  status: string;
  output_file_key?: string | null;
  quality_score: number;
  error_message?: string | null;
  download_url?: string | null;
  created_at: string;
  completed_at?: string | null;
}
