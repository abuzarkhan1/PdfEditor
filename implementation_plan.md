# Professional Online PDF Editor — Detailed Implementation Plan

## 1. Product Direction

### 1.1 Product Type

This product is a professional online PDF editor focused on exact-style editing.

The main goal is not to build a basic PDF tool website. The goal is to build a smart PDF editing platform where a user can upload a PDF, click existing text, edit it, and export a final PDF that looks professionally edited with the same font, size, color, spacing, alignment, and layout.

### 1.2 Core Product Promise

```txt
Upload PDF → Click Text → Edit → Export Professionally
```

The user should not feel technical difficulty during editing. The app should automatically handle the hard work:

- PDF structure analysis
- Font detection
- Font size detection
- Color detection
- Text position detection
- Layout risk detection
- Background handling
- Export quality checking
- OCR handling for scanned PDFs later

### 1.3 Main Product Philosophy

The frontend must feel extremely simple.

The backend can be very complex, but the user should only experience:

```txt
Click. Edit. Export. Perfect.
```

### 1.4 Product Differentiation

Most online PDF editors fail in these areas:

- Edited text looks different from the original text.
- Font changes after editing.
- Alignment breaks.
- Tables become messy.
- Scanned PDFs are difficult to edit.
- Users are forced to manually choose fonts and sizes.
- Free tools apply watermarks.
- Privacy and file safety are unclear.

This product will solve these problems by focusing on:

- Same-style text editing
- Automatic style detection
- Smart layout preservation
- Professional export quality
- Simple user experience
- Privacy-first file handling

---

## 2. Fixed Tech Stack

### 2.1 Frontend

```txt
React + Vite
TypeScript
PDF.js
Konva.js or Fabric.js
Tailwind CSS
Zustand
React Query
Axios
```

### 2.2 Backend

```txt
Python
FastAPI
PyMuPDF
pdfminer.six
pikepdf
OCRmyPDF
OpenCV
Pillow
```

### 2.3 Infrastructure

```txt
PostgreSQL
Redis
Celery
MinIO or S3
Docker
Docker Compose
Nginx
```

### 2.4 Future Optional Stack

```txt
PaddleOCR
Tesseract
LibreOffice headless
LangChain / LLM integration for Magic Edit
Prometheus
Grafana
Sentry
OpenTelemetry
```

---

## 3. High-Level System Architecture

```txt
User Browser
    |
    v
React PDF Editor UI
    |
    v
FastAPI Backend
    |
    |----------------------|
    |                      |
    v                      v
PostgreSQL              Redis
Metadata                Job Queue / Cache
    |
    v
MinIO / S3 Storage
Original PDFs
Rendered Pages
Edited PDFs
Thumbnails
    |
    v
Celery Workers
PDF Analysis
OCR
Export
Cleanup
```

### 3.1 Main Request Flow

```txt
1. User uploads PDF.
2. Backend stores original PDF.
3. Backend creates document record.
4. Worker analyzes PDF.
5. Worker extracts pages, text, fonts, layout, and thumbnails.
6. Frontend opens editor when document is ready.
7. User clicks existing text.
8. Backend or frontend hit-test finds selected text span.
9. Editor opens inline text box.
10. User edits text.
11. Edit operation is saved.
12. Backend applies edit using hybrid edit engine.
13. User previews final result.
14. User exports final PDF.
```

---

## 4. Core Features

### 4.1 Upload PDF

User should be able to upload a PDF from the browser.

Responsibilities:

- Validate file extension.
- Validate MIME type.
- Check file size limit.
- Check page count limit.
- Detect encrypted PDF.
- Detect corrupted PDF.
- Store original file.
- Create document database record.
- Start analysis job.

User experience:

```txt
Upload PDF
Analyzing document...
Preparing editor...
Ready to edit
```

### 4.2 PDF Analysis

The analysis engine should extract:

- Page count
- Page width and height
- Page rotation
- Text blocks
- Lines
- Spans
- Words
- Character positions if possible
- Font names
- Font sizes
- Font weights
- Font styles
- Text colors
- Bounding boxes
- Images
- Vector drawings
- Background information
- Page thumbnails
- Rendered page previews

### 4.3 Text Selection / Hit Testing

When user clicks on PDF text, the app should detect the nearest text object.

Hit testing should support:

- Exact span selection
- Word selection
- Line selection
- Text block selection
- Nearest text fallback

User flow:

```txt
User clicks text
    ↓
App detects selected text
    ↓
Editable box opens exactly over the selected text
    ↓
User types replacement
```

### 4.4 Same-Style Editing

When user edits existing text, the app should preserve:

- Font family
- Font size
- Font weight
- Text color
- Baseline
- Position
- Alignment
- Text box width
- Line height
- Nearby layout

### 4.5 Export PDF

Export engine should generate the final PDF.

Export should:

- Apply all edit operations.
- Preserve original pages.
- Preserve original layout.
- Apply replaced text.
- Optimize file size.
- Remove temporary metadata if required.
- Generate downloadable final PDF.

### 4.6 Undo / Redo

All user actions should be stored as operations.

Example operations:

- Replace text
- Add text
- Move text
- Delete text
- Resize text
- Change color
- Add image
- Delete image

Undo/redo should not directly mutate PDF immediately. It should update the operation stack.

### 4.7 Export Quality Check

Before export, app should show a simple quality status:

```txt
Export Quality: Excellent
```

or

```txt
Export Quality: Good, review recommended
```

Advanced details:

- Font match: Exact / Similar / Fallback
- Layout risk: Low / Medium / High
- Background match: Clean / Complex
- Text overflow: No / Yes
- OCR confidence: High / Medium / Low

---

## 5. Product UX Plan

### 5.1 Main Editor Layout

```txt
┌────────────────────────────────────────────────────────────┐
│ Top Toolbar: Edit Text | Add Text | Image | Sign | Export   │
├───────────────┬──────────────────────────────┬─────────────┤
│ Page          │                              │ Properties  │
│ Thumbnails    │        PDF Canvas             │ Panel       │
│               │                              │             │
├───────────────┴──────────────────────────────┴─────────────┤
│ Bottom Bar: Zoom | Page Number | Quality Status             │
└────────────────────────────────────────────────────────────┘
```

### 5.2 UX Rules

The app must be extremely user-friendly.

Rules:

- Do not show too many tools at once.
- Do not use technical PDF terms in the UI.
- Do not force users to manually choose font and size.
- Auto-detect everything where possible.
- Show simple warnings only when needed.
- Keep advanced options hidden by default.
- Always provide undo/redo.
- Always provide preview before export.
- Keep export process simple.

### 5.3 First-Time User Guide

Show only three steps:

```txt
1. Click any text to edit it.
2. Drag items to adjust position.
3. Export when done.
```

### 5.4 Smart Warnings

Bad technical warning:

```txt
CID font mapping unavailable.
```

Good user-friendly warning:

```txt
Exact font was not available, so we used the closest matching font.
```

Bad technical warning:

```txt
BBox overflow detected.
```

Good user-friendly warning:

```txt
Your new text is longer than the original space.
```

User options:

```txt
Auto-fit text
Wrap text
Keep original size
Cancel
```

### 5.5 Magic Edit Future UX

Future feature:

User writes:

```txt
Change 5000 to 7500
```

App responds:

```txt
Found 2 matches:
- Page 1: Invoice amount
- Page 2: Summary total

Apply changes?
```

---

## 6. Backend Architecture

### 6.1 Backend Folder Structure

```txt
pdf-editor-backend/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── celery_app.py
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── auth_routes.py
│   │   │   ├── document_routes.py
│   │   │   ├── editor_routes.py
│   │   │   ├── export_routes.py
│   │   │   ├── page_routes.py
│   │   │   └── health_routes.py
│   │   │
│   │   └── dependencies.py
│   │
│   ├── core/
│   │   ├── security.py
│   │   ├── storage.py
│   │   ├── file_validation.py
│   │   ├── exceptions.py
│   │   ├── permissions.py
│   │   └── logging.py
│   │
│   ├── db/
│   │   ├── session.py
│   │   ├── base.py
│   │   └── migrations/
│   │
│   ├── models/
│   │   ├── user.py
│   │   ├── document.py
│   │   ├── page.py
│   │   ├── font.py
│   │   ├── edit_operation.py
│   │   ├── export_job.py
│   │   └── audit_log.py
│   │
│   ├── schemas/
│   │   ├── auth_schema.py
│   │   ├── document_schema.py
│   │   ├── page_schema.py
│   │   ├── editor_schema.py
│   │   ├── export_schema.py
│   │   └── common_schema.py
│   │
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── document_service.py
│   │   ├── page_service.py
│   │   ├── editor_service.py
│   │   ├── export_service.py
│   │   └── cleanup_service.py
│   │
│   ├── pdf_engine/
│   │   ├── analyzer.py
│   │   ├── renderer.py
│   │   ├── text_extractor.py
│   │   ├── font_detector.py
│   │   ├── layout_detector.py
│   │   ├── hit_tester.py
│   │   ├── edit_planner.py
│   │   ├── text_rewriter.py
│   │   ├── replacement_layer.py
│   │   ├── content_stream_editor.py
│   │   ├── ocr_processor.py
│   │   ├── image_inpainter.py
│   │   ├── quality_checker.py
│   │   └── exporter.py
│   │
│   ├── jobs/
│   │   ├── analysis_jobs.py
│   │   ├── render_jobs.py
│   │   ├── export_jobs.py
│   │   ├── ocr_jobs.py
│   │   └── cleanup_jobs.py
│   │
│   └── utils/
│       ├── coordinates.py
│       ├── colors.py
│       ├── font_utils.py
│       ├── pdf_utils.py
│       └── file_utils.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
├── alembic.ini
└── README.md
```

---

## 7. Frontend Architecture

### 7.1 Frontend Folder Structure

```txt
pdf-editor-frontend/
│
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── routes/
│   │   ├── AppRoutes.tsx
│   │   └── ProtectedRoute.tsx
│   │
│   ├── pages/
│   │   ├── LandingPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── UploadPage.tsx
│   │   ├── EditorPage.tsx
│   │   └── ExportPage.tsx
│   │
│   ├── components/
│   │   ├── layout/
│   │   ├── common/
│   │   ├── upload/
│   │   ├── editor/
│   │   │   ├── EditorShell.tsx
│   │   │   ├── TopToolbar.tsx
│   │   │   ├── PageThumbnails.tsx
│   │   │   ├── PdfCanvas.tsx
│   │   │   ├── TextEditOverlay.tsx
│   │   │   ├── SelectionBox.tsx
│   │   │   ├── PropertiesPanel.tsx
│   │   │   ├── QualityStatus.tsx
│   │   │   ├── ZoomControls.tsx
│   │   │   └── ExportModal.tsx
│   │   └── auth/
│   │
│   ├── hooks/
│   │   ├── useDocument.ts
│   │   ├── useEditorState.ts
│   │   ├── usePdfRenderer.ts
│   │   ├── useHitTest.ts
│   │   ├── useUndoRedo.ts
│   │   └── useExport.ts
│   │
│   ├── store/
│   │   ├── editorStore.ts
│   │   ├── authStore.ts
│   │   └── uiStore.ts
│   │
│   ├── api/
│   │   ├── client.ts
│   │   ├── documentApi.ts
│   │   ├── editorApi.ts
│   │   ├── exportApi.ts
│   │   └── authApi.ts
│   │
│   ├── types/
│   │   ├── document.ts
│   │   ├── editor.ts
│   │   ├── page.ts
│   │   ├── font.ts
│   │   └── api.ts
│   │
│   ├── utils/
│   │   ├── coordinates.ts
│   │   ├── canvas.ts
│   │   ├── colors.ts
│   │   └── formatting.ts
│   │
│   └── styles/
│       └── index.css
│
├── package.json
├── vite.config.ts
├── tsconfig.json
└── tailwind.config.ts
```

---

## 8. Database Design

### 8.1 users

```txt
id
name
email
password_hash
role
created_at
updated_at
```

### 8.2 documents

```txt
id
user_id
file_name
file_size
mime_type
original_file_key
working_file_key
status
page_count
is_encrypted
is_scanned
analysis_status
analysis_error
created_at
updated_at
expires_at
```

Status values:

```txt
uploaded
analyzing
ready
editing
exporting
completed
failed
deleted
```

### 8.3 pages

```txt
id
document_id
page_number
width
height
rotation
thumbnail_key
render_key
structure_json
created_at
updated_at
```

### 8.4 fonts

```txt
id
document_id
page_id
internal_name
normalized_name
font_type
is_embedded
is_subset
font_size_samples
fallback_font
match_confidence
created_at
```

### 8.5 edit_operations

```txt
id
document_id
page_id
operation_type
payload_json
order_index
status
created_at
updated_at
```

Operation types:

```txt
replace_text
add_text
delete_text
move_text
resize_text
change_style
add_image
delete_image
highlight
redact
```

### 8.6 export_jobs

```txt
id
document_id
user_id
status
output_file_key
quality_score
error_message
created_at
completed_at
```

### 8.7 audit_logs

```txt
id
user_id
document_id
action
ip_address
user_agent
metadata_json
created_at
```

---

## 9. API Design

### 9.1 Health APIs

```txt
GET /api/health
GET /api/health/db
GET /api/health/redis
GET /api/health/storage
```

### 9.2 Auth APIs

```txt
POST /api/auth/register
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
POST /api/auth/refresh-token
```

### 9.3 Document APIs

```txt
POST   /api/documents/upload
GET    /api/documents
GET    /api/documents/{document_id}
DELETE /api/documents/{document_id}
GET    /api/documents/{document_id}/status
```

### 9.4 Page APIs

```txt
GET /api/documents/{document_id}/pages
GET /api/documents/{document_id}/pages/{page_number}
GET /api/documents/{document_id}/pages/{page_number}/thumbnail
GET /api/documents/{document_id}/pages/{page_number}/render
GET /api/documents/{document_id}/pages/{page_number}/structure
```

### 9.5 Editor APIs

```txt
POST /api/editor/hit-test
POST /api/editor/operations
GET  /api/editor/operations/{document_id}
PUT  /api/editor/operations/{operation_id}
DELETE /api/editor/operations/{operation_id}
POST /api/editor/undo
POST /api/editor/redo
```

### 9.6 Text Editing APIs

```txt
POST /api/editor/replace-text
POST /api/editor/add-text
POST /api/editor/delete-text
POST /api/editor/move-text
POST /api/editor/update-style
```

### 9.7 Export APIs

```txt
POST /api/export/{document_id}
GET  /api/export/jobs/{job_id}
GET  /api/export/jobs/{job_id}/download
POST /api/export/{document_id}/preview-quality
```

### 9.8 OCR APIs

```txt
POST /api/ocr/{document_id}/run
GET  /api/ocr/jobs/{job_id}
```

---

## 10. PDF Engine Design

### 10.1 Analyzer Engine

File:

```txt
app/pdf_engine/analyzer.py
```

Responsibilities:

- Open PDF safely.
- Detect page count.
- Detect page dimensions.
- Extract text structure.
- Extract fonts.
- Extract images.
- Detect scanned pages.
- Save normalized structure JSON.

Output:

```json
{
  "document_id": "uuid",
  "pages": [
    {
      "page_number": 1,
      "width": 595,
      "height": 842,
      "blocks": [],
      "fonts": [],
      "images": []
    }
  ]
}
```

### 10.2 Text Extractor

File:

```txt
app/pdf_engine/text_extractor.py
```

Responsibilities:

- Extract blocks.
- Extract lines.
- Extract spans.
- Extract words.
- Extract bounding boxes.
- Extract colors.
- Extract font sizes.

Text hierarchy:

```txt
Page
  Block
    Line
      Span
        Word
          Character
```

### 10.3 Font Detector

File:

```txt
app/pdf_engine/font_detector.py
```

Responsibilities:

- Detect internal font names.
- Normalize subset font names.
- Detect bold/italic.
- Detect serif/sans-serif if possible.
- Detect exact or fallback font.
- Assign font confidence.

Example:

```txt
ABCDEE+Inter-Regular → Inter Regular
XYZABC+Roboto-Bold → Roboto Bold
F1 → Unknown fallback
```

### 10.4 Layout Detector

File:

```txt
app/pdf_engine/layout_detector.py
```

Responsibilities:

- Detect text alignment.
- Detect paragraphs.
- Detect table-like structures.
- Detect nearby objects.
- Detect overlap risks.
- Detect page regions.
- Detect whitespace around selected text.

### 10.5 Hit Tester

File:

```txt
app/pdf_engine/hit_tester.py
```

Responsibilities:

- Receive page number and coordinates.
- Find matching text span.
- If exact match not found, find nearest word/span.
- Return selected text and style.

Input:

```json
{
  "document_id": "uuid",
  "page_number": 1,
  "x": 120,
  "y": 450,
  "zoom": 1.25
}
```

Output:

```json
{
  "selected": true,
  "text": "5000",
  "bbox": [120, 450, 160, 466],
  "font": "Helvetica",
  "font_size": 12,
  "color": "#111111",
  "confidence": 0.98
}
```

### 10.6 Edit Planner

File:

```txt
app/pdf_engine/edit_planner.py
```

Responsibilities:

- Decide editing strategy.
- Check if true rewrite is possible.
- Check if replacement layer is safer.
- Check text overflow.
- Check background complexity.
- Generate edit plan.

Strategies:

```txt
true_content_stream_rewrite
intelligent_replacement_layer
ocr_image_reconstruction
manual_review_required
```

### 10.7 Text Rewriter

File:

```txt
app/pdf_engine/text_rewriter.py
```

Responsibilities:

- Try to modify existing PDF text commands.
- Preserve selectable text.
- Preserve original structure where possible.
- Handle simple digitally generated PDFs.

This module is hard and should be built gradually.

### 10.8 Replacement Layer

File:

```txt
app/pdf_engine/replacement_layer.py
```

Responsibilities:

- Hide old text area.
- Detect background color.
- Patch background.
- Draw replacement text.
- Use same style.
- Preserve visual quality.

This will be the main practical fallback strategy.

### 10.9 OCR Processor

File:

```txt
app/pdf_engine/ocr_processor.py
```

Responsibilities:

- Detect scanned PDF pages.
- Run OCR.
- Extract OCR text boxes.
- Generate searchable text layer.
- Support scanned PDF editing later.

### 10.10 Image Inpainter

File:

```txt
app/pdf_engine/image_inpainter.py
```

Responsibilities:

- Remove old text from scanned image areas.
- Repair background.
- Preserve borders.
- Preserve images.
- Re-render edited text.

### 10.11 Quality Checker

File:

```txt
app/pdf_engine/quality_checker.py
```

Responsibilities:

- Calculate style match score.
- Detect layout risks.
- Detect font fallback.
- Detect text overflow.
- Detect background mismatch.
- Generate user-friendly warnings.

### 10.12 Exporter

File:

```txt
app/pdf_engine/exporter.py
```

Responsibilities:

- Load original PDF.
- Load edit operations.
- Apply operations in order.
- Run quality check.
- Optimize final PDF.
- Save output PDF.
- Return download file.

---

## 11. Coordinate System Plan

PDF coordinate systems can be confusing.

Frontend canvas coordinates and PDF coordinates are different.

### 11.1 Required Coordinate Conversion

Frontend uses:

```txt
x = left to right
y = top to bottom
```

PDF uses:

```txt
x = left to right
y = bottom to top
```

Conversion utility is required.

Frontend utility:

```txt
canvasToPdfCoordinates()
pdfToCanvasCoordinates()
```

Backend utility:

```txt
screen_to_pdf_coordinates()
pdf_to_screen_coordinates()
```

### 11.2 Data Contract

Every page should expose:

```json
{
  "page_number": 1,
  "width": 595,
  "height": 842,
  "scale": 1,
  "rotation": 0
}
```

All edit operations should store PDF-native coordinates, not screen coordinates.

---

## 12. Editing Strategy

### 12.1 Hybrid Editing Engine

The app should use a hybrid editing engine.

```txt
Simple PDF text → True content stream rewrite
Complex PDF text → Intelligent replacement layer
Scanned PDF text → OCR + image reconstruction
```

### 12.2 Strategy Decision Rules

Use true content stream rewrite when:

- Text is simple.
- Font encoding is understandable.
- Text is not split into many fragments.
- Replacement text length is similar.
- No complex transformations.
- No rotated/skewed text.

Use replacement layer when:

- Font encoding is complex.
- Text is fragmented.
- Embedded font cannot be reused.
- Background is simple.
- Visual quality can be preserved.

Use OCR reconstruction when:

- Page is scanned.
- No real text is extracted.
- OCR confidence is acceptable.

### 12.3 User Should Not See These Technical Terms

Frontend should only show:

```txt
Exact edit
Smart edit
Review recommended
```

---

## 13. Worker Jobs

### 13.1 Analysis Job

Trigger:

```txt
After PDF upload
```

Responsibilities:

- Analyze PDF.
- Extract text/layout/fonts.
- Generate thumbnails.
- Generate page renders.
- Save structure JSON.
- Update document status.

### 13.2 Render Job

Trigger:

```txt
After upload or when page render is missing
```

Responsibilities:

- Render PDF page to image.
- Save PNG/JPEG.
- Generate thumbnail.
- Store in MinIO/S3.

### 13.3 Export Job

Trigger:

```txt
When user clicks Export
```

Responsibilities:

- Load original PDF.
- Load edit operations.
- Apply changes.
- Run quality checks.
- Save output PDF.
- Update export status.

### 13.4 OCR Job

Trigger:

```txt
When scanned PDF is detected or user chooses scanned edit
```

Responsibilities:

- Run OCR.
- Extract OCR text boxes.
- Save OCR structure.
- Generate searchable/editable text layer.

### 13.5 Cleanup Job

Trigger:

```txt
Scheduled job
```

Responsibilities:

- Delete expired files.
- Delete old thumbnails.
- Delete old renders.
- Delete failed temporary exports.
- Mark documents deleted.

---

## 14. Storage Plan

Use MinIO locally and S3 in production.

### 14.1 Buckets

```txt
original-pdfs
working-pdfs
page-renders
thumbnails
exports
temporary-files
font-files
```

### 14.2 File Key Format

```txt
users/{user_id}/documents/{document_id}/original.pdf
users/{user_id}/documents/{document_id}/pages/page-1.png
users/{user_id}/documents/{document_id}/thumbnails/page-1.jpg
users/{user_id}/documents/{document_id}/exports/export-{job_id}.pdf
```

### 14.3 File Privacy

- No public bucket access.
- Download only through signed URLs.
- Expiring download links.
- User can delete file immediately.
- Auto-delete old documents.

---

## 15. Security Plan

### 15.1 Upload Security

- Check extension.
- Check MIME type.
- Check magic bytes.
- Limit file size.
- Limit page count.
- Reject executable content.
- Scan for suspicious embedded files where possible.
- Sandbox PDF processing.

### 15.2 User Security

- JWT authentication.
- Refresh token rotation.
- Password hashing.
- Rate limiting.
- Account-level document isolation.

### 15.3 Document Privacy

- Private file storage.
- Signed URLs.
- Auto-delete documents after configured time.
- Delete now button.
- Audit logs.
- No public file links.

### 15.4 Backend Security

- CORS restricted.
- Security headers.
- Input validation with Pydantic.
- SQL injection protection using ORM.
- Structured error responses.
- Never expose internal file paths.

---

## 16. Frontend Editor UX Details

### 16.1 Upload Screen

Elements:

- Drag and drop area
- Browse file button
- Supported file info
- Privacy note
- Upload progress
- Error messages

Example message:

```txt
Your file is private and will be automatically deleted after 24 hours.
```

### 16.2 Preparing Editor Screen

During analysis:

```txt
Analyzing text and layout...
Detecting fonts...
Preparing pages...
Almost ready...
```

### 16.3 Editor Screen

Main components:

- Top toolbar
- Page thumbnails
- PDF canvas
- Text edit overlay
- Properties panel
- Quality status
- Export modal
- Undo/redo buttons

### 16.4 Text Editing Interaction

Flow:

```txt
User clicks text
    ↓
Selected text is highlighted
    ↓
Inline edit box opens
    ↓
User types
    ↓
App live previews replacement
    ↓
User confirms
    ↓
Operation saved
```

### 16.5 Properties Panel

Default hidden.

When text selected:

```txt
Text
Style: Auto matched
Font: Detected font
Size: Detected size
Color: Detected color
Advanced settings
```

### 16.6 Export Modal

Show:

```txt
Export Quality: Excellent
No major issues found.
Download PDF
```

If issues:

```txt
Export Quality: Review recommended
1 text edit may not perfectly match the original font.
Review before download.
```

---

## 17. Data Contracts

### 17.1 Page Structure JSON

```json
{
  "page_number": 1,
  "width": 595,
  "height": 842,
  "rotation": 0,
  "blocks": [
    {
      "id": "block_1",
      "type": "text",
      "bbox": [72, 120, 420, 145],
      "lines": [
        {
          "id": "line_1",
          "bbox": [72, 120, 420, 145],
          "spans": [
            {
              "id": "span_1",
              "text": "Invoice Number",
              "bbox": [72, 120, 160, 135],
              "font": {
                "internal_name": "ABCDEE+Inter-Regular",
                "normalized_name": "Inter Regular",
                "size": 12,
                "weight": "regular",
                "style": "normal",
                "is_embedded": true
              },
              "color": "#111111",
              "baseline": 132,
              "confidence": 0.98
            }
          ]
        }
      ]
    }
  ]
}
```

### 17.2 Edit Operation JSON

```json
{
  "id": "operation_uuid",
  "document_id": "document_uuid",
  "page_number": 1,
  "operation_type": "replace_text",
  "target": {
    "span_id": "span_1",
    "bbox": [72, 120, 160, 135],
    "old_text": "Invoice Number"
  },
  "replacement": {
    "text": "Bill Number",
    "font": "Inter Regular",
    "font_size": 12,
    "color": "#111111",
    "alignment": "left"
  },
  "strategy": "intelligent_replacement_layer",
  "quality": {
    "font_match": "exact",
    "layout_risk": "low",
    "style_score": 0.96
  }
}
```

---

## 18. Error Handling Plan

### 18.1 User-Friendly Error Messages

Backend error:

```txt
PDF_PARSE_FAILED
```

Frontend message:

```txt
We could not read this PDF properly. Please try another file.
```

Backend error:

```txt
ENCRYPTED_PDF
```

Frontend message:

```txt
This PDF is password protected. Please unlock it before uploading.
```

Backend error:

```txt
TEXT_OVERFLOW
```

Frontend message:

```txt
Your new text is longer than the original space.
```

### 18.2 Error Categories

```txt
upload_error
analysis_error
render_error
edit_error
export_error
ocr_error
storage_error
permission_error
```

---

## 19. Testing Plan

### 19.1 Backend Unit Tests

Test:

- File validation
- Coordinate conversion
- Font name normalization
- Color conversion
- Hit testing
- Edit planner decisions
- Quality checker
- Storage service
- API validation

### 19.2 Backend Integration Tests

Test:

- Upload PDF
- Analyze PDF
- Render pages
- Select text
- Replace text
- Export PDF
- Download export
- Delete document

### 19.3 PDF Fixture Test Cases

Create a test PDF collection:

```txt
simple_text.pdf
invoice.pdf
table_layout.pdf
multi_font.pdf
bold_italic.pdf
colored_text.pdf
rotated_text.pdf
scanned_document.pdf
image_background.pdf
form_document.pdf
large_document.pdf
encrypted.pdf
corrupted.pdf
```

### 19.4 Frontend Tests

Test:

- Upload screen
- Editor load
- Page thumbnails
- Text selection
- Text edit overlay
- Undo/redo
- Export modal
- Error states

### 19.5 Visual Regression Tests

Very important for this product.

Test:

- Original page render
- Edited page render
- Compare visual difference
- Verify text position
- Verify font size
- Verify layout shift

### 19.6 Manual QA Checklist

For every PDF:

- Upload works.
- Analysis completes.
- Pages render correctly.
- Text click works.
- Detected text is correct.
- Font size looks same.
- Color looks same.
- Replacement does not overlap.
- Export works.
- Final PDF opens in browser.
- Final PDF opens in Adobe Reader.
- Final PDF opens in Preview on macOS.

---

## 20. DevOps Plan

### 20.1 Local Docker Compose Services

```txt
frontend
backend
worker
postgres
redis
minio
nginx
```

### 20.2 Docker Compose Flow

```txt
docker compose up --build
```

Services:

- Frontend on port 5173
- Backend on port 8000
- PostgreSQL on port 5432
- Redis on port 6379
- MinIO on port 9000 / 9001
- Worker connected to Redis

### 20.3 Environment Variables

Backend:

```env
APP_ENV=development
APP_NAME=ExactPDF
DATABASE_URL=postgresql://postgres:postgres@postgres:5432/pdf_editor
REDIS_URL=redis://redis:6379/0
MINIO_ENDPOINT=minio:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_ORIGINAL=original-pdfs
MINIO_BUCKET_EXPORTS=exports
JWT_SECRET_KEY=change_me
ACCESS_TOKEN_EXPIRE_MINUTES=30
MAX_FILE_SIZE_MB=50
MAX_PAGE_COUNT=100
AUTO_DELETE_HOURS=24
```

Frontend:

```env
VITE_API_URL=http://localhost:8000/api
VITE_APP_NAME=ExactPDF
```

### 20.4 CI/CD Pipeline

Pipeline stages:

```txt
Backend lint
Backend tests
Frontend lint
Frontend tests
Docker build
Security scan
Deploy
```

### 20.5 Monitoring

Future production monitoring:

- FastAPI request metrics
- Worker job metrics
- Redis queue length
- Export job failures
- Storage usage
- Average PDF analysis time
- Average export time
- Error logs
- User activity logs

---

## 21. Implementation Phases

### Phase 1 — Project Setup

Goal:

Create backend, frontend, Docker Compose, database, Redis, MinIO.

Tasks:

- Create monorepo.
- Setup FastAPI backend.
- Setup React Vite frontend.
- Setup PostgreSQL.
- Setup Redis.
- Setup MinIO.
- Setup Docker Compose.
- Setup basic health APIs.
- Setup frontend API client.
- Setup environment variables.
- Setup basic auth placeholder or full auth.

Deliverable:

```txt
Full local development environment running.
```

### Phase 2 — Upload and Storage

Goal:

Allow users to upload PDFs securely.

Tasks:

- Create upload API.
- Validate PDF file.
- Store original PDF in MinIO.
- Create document record.
- Return document ID.
- Show upload progress in frontend.
- Show document status.

Deliverable:

```txt
User can upload PDF and see document record.
```

### Phase 3 — PDF Analysis Engine

Goal:

Analyze uploaded PDF and extract structure.

Tasks:

- Open PDF with PyMuPDF.
- Extract page count.
- Extract page sizes.
- Extract blocks.
- Extract lines.
- Extract spans.
- Extract font info.
- Extract colors.
- Extract bounding boxes.
- Save structure JSON.
- Update document status.

Deliverable:

```txt
Backend can extract useful PDF structure for editing.
```

### Phase 4 — Rendering and Thumbnails

Goal:

Prepare pages visually for editor.

Tasks:

- Render each page as image.
- Generate thumbnails.
- Store page renders.
- Store thumbnail images.
- Show thumbnails in frontend.
- Show selected page in editor.

Deliverable:

```txt
User can visually open PDF in editor.
```

### Phase 5 — Text Hit Testing

Goal:

User can click existing text and app detects it.

Tasks:

- Build coordinate conversion utilities.
- Create hit-test API.
- Send click coordinates from frontend.
- Detect matching text span.
- Return selected text and style.
- Highlight selected text.
- Open text edit overlay.

Deliverable:

```txt
User can click PDF text and edit box opens.
```

### Phase 6 — Edit Operation System

Goal:

Save user edits as structured operations.

Tasks:

- Create edit operation model.
- Create operation APIs.
- Save replace text operation.
- Build undo/redo stack.
- Show pending edits on frontend.
- Persist operations.

Deliverable:

```txt
User edits are stored safely and can be undone/redone.
```

### Phase 7 — Same-Style Replacement Layer

Goal:

Visually replace old text with new text using same style.

Tasks:

- Detect old text bbox.
- Detect background color.
- Hide old text area.
- Draw new text.
- Match font size.
- Match color.
- Match alignment.
- Handle short/long replacement.
- Generate preview.

Deliverable:

```txt
User can replace text and see professional visual result.
```

### Phase 8 — Export Engine

Goal:

Generate final downloadable PDF.

Tasks:

- Load original PDF.
- Load edit operations.
- Apply replacement edits.
- Save output PDF.
- Store in MinIO.
- Create export job record.
- Return download link.
- Add export modal in frontend.

Deliverable:

```txt
User can download edited PDF.
```

### Phase 9 — Quality Checker

Goal:

Warn user if edit quality may be imperfect.

Tasks:

- Detect font match quality.
- Detect overflow.
- Detect nearby overlap.
- Detect background complexity.
- Generate style score.
- Show export quality badge.
- Show simple warnings.

Deliverable:

```txt
User sees export quality before downloading.
```

### Phase 10 — True Content Stream Rewrite

Goal:

Support real PDF text rewriting where possible.

Tasks:

- Analyze PDF content streams.
- Identify simple text drawing commands.
- Replace text safely.
- Preserve selectable text.
- Fallback to replacement layer when unsafe.
- Test on simple PDFs.

Deliverable:

```txt
Simple PDFs support true text rewrite.
```

### Phase 11 — OCR Scanned PDF Editing

Goal:

Support scanned PDF editing.

Tasks:

- Detect scanned pages.
- Run OCR.
- Extract OCR text boxes.
- Show OCR text boxes in editor.
- Allow editing OCR text.
- Remove old text from image area.
- Inpaint background.
- Draw new text.
- Rebuild page/PDF.

Deliverable:

```txt
Scanned PDFs can be edited visually.
```

### Phase 12 — Professional UX Polish

Goal:

Make editor super user-friendly.

Tasks:

- Improve selection UI.
- Add snapping guides.
- Add alignment helpers.
- Add zoom controls.
- Add keyboard shortcuts.
- Add loading states.
- Add better warnings.
- Add before/after preview.
- Add empty states.
- Improve mobile responsiveness for dashboard.

Deliverable:

```txt
Editor feels premium, simple, and professional.
```

### Phase 13 — Security and Cleanup

Goal:

Make system safer for real users.

Tasks:

- Add auto-delete job.
- Add signed download URLs.
- Add document delete button.
- Add rate limiting.
- Add audit logs.
- Add file access permissions.
- Add upload abuse protection.
- Add secure headers.

Deliverable:

```txt
Files are private, secure, and automatically cleaned.
```

### Phase 14 — Production Readiness

Goal:

Prepare app for deployment.

Tasks:

- Add logging.
- Add error monitoring.
- Add metrics.
- Add CI/CD.
- Add Docker production builds.
- Add Nginx reverse proxy.
- Add SSL setup.
- Add database migrations.
- Add backup plan.
- Add worker scaling plan.

Deliverable:

```txt
App is ready for controlled production deployment.
```

---

## 22. Development Order

Recommended order:

```txt
1. Backend setup
2. Frontend setup
3. Docker Compose setup
4. Upload API
5. Storage service
6. Document model
7. Analysis worker
8. Page render worker
9. Frontend editor shell
10. Page thumbnails
11. PDF canvas
12. Hit testing
13. Text edit overlay
14. Edit operations
15. Replacement layer
16. Export engine
17. Quality checker
18. Undo/redo
19. Cleanup/security
20. OCR
21. True rewrite
22. UX polish
```

---

## 23. Important Engineering Rules

### 23.1 Never Directly Mutate Original PDF

Always keep original PDF safe.

Use:

```txt
original file
working file
exported file
```

### 23.2 Store Edits as Operations

Do not immediately permanently apply edits.

Store:

```txt
operation type
page
target bbox
style
replacement text
order
```

### 23.3 Export Should Be Rebuildable

Final PDF should be generated by replaying all operations on original PDF.

### 23.4 Frontend Should Be Simple

Do not expose backend complexity to users.

### 23.5 Every PDF Edge Case Needs Fixture

Whenever a bug is found in a PDF, save that PDF as a fixture test case.

---

## 24. Risks and Solutions

### Risk 1: Exact font not available

Solution:

- Detect font.
- Use embedded font if possible.
- Use closest fallback.
- Show simple warning.

### Risk 2: Text replacement is longer than original

Solution:

- Auto-fit text.
- Wrap text.
- Keep original size.
- Warn user.

### Risk 3: Background is complex

Solution:

- Use image sampling.
- Use OpenCV inpainting.
- Show review warning.

### Risk 4: PDF text is fragmented

Solution:

- Merge spans intelligently.
- Use word-level hit testing.
- Use replacement layer.

### Risk 5: PDF has weird encoding

Solution:

- Try pdfminer extraction.
- Try PyMuPDF extraction.
- Fallback to OCR.
- Fallback to visual replacement.

### Risk 6: Large PDFs are slow

Solution:

- Use background workers.
- Analyze pages progressively.
- Lazy render pages.
- Cache page structure.
- Limit file size/page count.

---

## 25. Future Features After Core Engine

After the core editor is working, add:

```txt
OCR scanned PDF editing
AI Magic Edit
Smart Find and Replace
PDF redaction
Signature tool
Form filling
Merge PDF
Split PDF
Compress PDF
Page reorder
Version history
Team workspace
Role-based permissions
Browser extension
Mobile app
API access for developers
```

---

## 26. Success Criteria

The core product is successful when:

```txt
1. User uploads a digitally generated PDF.
2. App extracts text and font information.
3. User clicks existing text.
4. App opens edit box at exact position.
5. User changes text.
6. App preserves font size, color, and layout.
7. User exports PDF.
8. Final PDF looks professionally edited.
9. User does not need technical knowledge.
```

---

## 27. Final Product Statement

```txt
ExactPDF is a professional online PDF editor that lets users edit existing PDF text with smart font, size, color, and layout matching. It hides PDF complexity behind a simple click-to-edit experience and produces clean, professional exports.
```

---

## 28. Final Rule

The product must always follow this principle:

```txt
Backend intelligence should handle complexity.
Frontend experience should feel effortless.
```

The user should never feel that PDF editing is hard.
