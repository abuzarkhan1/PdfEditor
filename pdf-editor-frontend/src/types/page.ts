import type { PdfFont } from "./font";

export interface TextSpan {
  id: string;
  text: string;
  bbox: [number, number, number, number];
  font: PdfFont;
  color: string;
  baseline: number;
  confidence: number;
  source?: "pdf" | "ocr";
  ocr?: {
    block_num?: number;
    par_num?: number;
    line_num?: number;
    word_num?: number;
    raw_confidence?: number;
  } | null;
}

export interface TextLine {
  id: string;
  bbox: [number, number, number, number];
  spans: TextSpan[];
}

export interface TextBlock {
  id: string;
  type: string;
  bbox: [number, number, number, number];
  lines: TextLine[];
}

export interface PageStructure {
  page_number: number;
  width: number;
  height: number;
  rotation: number;
  blocks: TextBlock[];
  spans: TextSpan[];
  fonts: PdfFont[];
  images: Array<Record<string, unknown>>;
  ocr?: {
    status: string;
    engine: string;
    confidence: number;
    word_count: number;
    ran_at: string;
  };
  render_url: string;
  thumbnail_url: string;
}
