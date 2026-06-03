# ExactPDF Converter Module Implementation Plan

## 1. Executive Summary

ExactPDF should add a professional converter module that handles PDF, image, text, CSV, Markdown, and OCR-based conversion workflows with the same product quality as the editor. The module should support single-file conversion, batch conversion, previews, conversion settings, background jobs, authenticated history, guest limits, secure temporary storage, and ZIP downloads.

The recommended v1 architecture is a modular monolith inside the existing FastAPI backend. Keep the API, authentication, storage, and job tables shared with the current platform, but isolate converter code behind route, service, engine, validation, storage, and worker layers. This gives the team faster delivery now and a clean extraction path if conversion workload later needs a dedicated service.

Observability is intentionally out of scope for this phase. Do not add monitoring dashboards, queue-health observability, performance telemetry, or centralized log exploration now. Keep only the minimum admin and security records needed to manage jobs, limits, files, and cleanup.

## 2. Product Scope

### Core Goals

- Convert common PDFs, images, text files, CSV files, Markdown files, and scanned documents with professional UX and predictable failure states.
- Preserve layout, fonts, images, tables, hyperlinks, headers, footers, margins, columns, page numbers, and metadata where the selected engine supports it.
- Use OCR only when the source requires it or when the user explicitly chooses an OCR conversion path.
- Support drag and drop, file picker, folder upload where browser-supported, page ranges, selected pages, quality levels, OCR language, image DPI, image resize, compression, metadata removal, password-protected PDFs, and ZIP output.
- Support guests with clear limits and logged-in users with conversion history.
- Keep every source, preview, intermediate, and output file access-controlled and automatically expired.

### Explicit Non-Goals For This Pass

- No observability dashboards or monitoring.
- No real-time worker performance charts.
- No full enterprise team administration beyond plan/limit and job/file management foundations.
- No cloud OCR vendor integration in the first implementation; use self-hosted tools first.

## 3. Conversion Feature Matrix

### PDF Conversion Tools

| Source | Targets | Primary Engine Path | Notes |
| --- | --- | --- | --- |
| PDF | JPG/PNG/TIFF/WebP/SVG | PyMuPDF raster/vector export, Pillow for post-processing | Support DPI, page ranges, selected pages, and ZIP for multi-page output. |
| JPG/PNG/TIFF/WebP | PDF | Pillow/PyMuPDF | Support fit modes, margins, page size, orientation, image quality, and batch image to PDF. |
| PDF | TXT/Markdown/CSV | PyMuPDF extraction plus structured text writers | Store extraction warnings for layout-sensitive files. |
| TXT/Markdown/CSV | PDF | PyMuPDF text renderer | Render controlled text/table layouts with clear quality warnings. |
| PDF | Searchable PDF | OCRmyPDF/Tesseract | Preserve image layer; add OCR text layer. |
| Scanned PDF/Image | TXT/CSV/JSON | Tesseract TSV/hOCR plus structured exporters | Confidence and manual review are mandatory. |
| PDF | PDF/A | Ghostscript/qpdf/pikepdf | Validate result and return compliance warning if conversion is imperfect. |
| PDF | Compressed PDF | Ghostscript/qpdf/PyMuPDF | Offer conservative, balanced, and high compression profiles. |

### Text And Data Tools

| Source | Targets | Engine | Notes |
| --- | --- | --- | --- |
| TXT | PDF, Markdown, CSV | PyMuPDF and stdlib CSV | Preserve line structure and render to a readable PDF. |
| Markdown | PDF, TXT, CSV | PyMuPDF and Markdown-safe text handling | Keep Markdown syntax in plain-text exports unless a richer parser is added later. |
| CSV | PDF, TXT, Markdown | stdlib CSV and PyMuPDF | Detect delimiter and encoding; preview first rows. |

### Image Tools

| Source | Targets | Engine | Settings |
| --- | --- | --- | --- |
| JPG | PNG, WebP, PDF | Pillow | Quality, resize, DPI, compression, background fill for transparency. |
| PNG | JPG, WebP, PDF | Pillow | Transparency handling required for JPG/PDF. |
| WebP | JPG, PNG, PDF | Pillow | Animated WebP should export first frame in v1 unless batch frames are requested later. |
| TIFF | JPG, PNG, PDF | Pillow/ImageMagick fallback | Multi-page TIFF should create multi-page PDF or ZIP images. |
| HEIC | JPG, PNG, PDF | `pillow-heif` or ImageMagick | Deployment image must include HEIF support. |
| BMP | JPG, PNG, PDF | Pillow | Straightforward raster conversion. |
| SVG | PNG, JPG, PDF | CairoSVG or ImageMagick sandbox | Sanitize external references; block remote resource fetching. |

### OCR Tools

| Workflow | Engine Path | Output |
| --- | --- | --- |
| Scanned PDF to searchable PDF | OCRmyPDF/Tesseract | PDF with image layer and hidden text layer. |
| Image to text | Tesseract TSV/plain text | TXT/JSON with confidence. |
| Image to CSV | OCR table detection plus stdlib CSV | CSV with confidence per row/cell where available. |
| Receipt/invoice OCR | Tesseract plus rule/model extraction | Structured JSON/CSV; review required. |
| Scanned tables | OCR table parser | CSV with low-confidence flags. |
| Multi-language OCR | Tesseract language packs | Language selection, auto-detect later. |

## 4. User Experience Plan

### Converter Landing Page

- Show grouped tool categories: PDF converters, image converters, text/data converters, OCR converters, and batch tools.
- Each tool card should show input format, output format, whether OCR is supported, and whether batch mode is supported.
- Include search/filter for tools once the matrix grows.
- Use direct CTAs: "Upload file", "Choose files", "Convert batch".

### Individual Converter Page

Each conversion page should use the same reusable flow:

1. Header: source format, target format, short promise, supported limits.
2. Upload: drag/drop, file picker, optional folder picker, recent files for authenticated users.
3. Validation: file type, size, page count, encryption, corruption, plan limits.
4. Preview: first pages/images/rows where practical.
5. Settings: page range, selected pages, quality, OCR language, metadata, compression, image DPI, dimensions, password, output naming.
6. Progress: queued, preparing, converting, post-processing, packaging, completed.
7. Result: download file, download ZIP, retry, convert another, save to history.
8. Error: user-friendly message, exact fix when possible, retry if safe.

### Batch Flow

- Users may upload multiple files or a folder.
- Show a table with each file, detected type, target format, validation status, size, and output name.
- Allow removing files before conversion.
- Use one batch job that owns child conversion jobs.
- Show per-file progress and batch progress.
- Produce ZIP when more than one output exists.
- If some files fail, provide partial ZIP plus a failure summary.

### Guest, Logged-In, Premium, Enterprise

| User Type | UX Behavior |
| --- | --- |
| Guest | Allow basic conversion within limits; explain limits before upload; prompt sign-up after success. |
| Free registered | Show history, higher limits, and retained downloads until expiry. |
| Premium | Show higher file/batch/OCR limits and priority queue placement. |
| Enterprise | Show custom retention/limits and team policy messaging when implemented. |

### Mobile UX

- Stack upload, settings, and preview vertically.
- Keep primary action fixed at the bottom only during settings review.
- Use compact progress rows for batch conversions.
- Avoid horizontal tables on mobile; use file rows with expandable details.

## 5. Backend Architecture

### Recommendation: Modular Monolith First

Keep converter APIs in the existing FastAPI backend for v1 because the application already has authentication, document storage patterns, SQLAlchemy models, Celery-style job concepts, and editor-related file handling. Isolate converter internals so the module can later be extracted into a service without rewriting product flows.

Extract to a microservice only when one or more of these become true:

- Conversion workload causes API deployments to scale differently from editor/API traffic.
- OCR or advanced PDF dependencies make the API image too large or operationally awkward.
- Enterprise customers require isolated converter infrastructure.
- Worker queues need independent release cadence from the editor backend.

### Suggested Folder Structure

```text
pdf-editor-backend/app/
  api/routes/converter_routes.py
  api/routes/admin_converter_routes.py
  schemas/converter_schema.py
  models/converter.py
  services/converter_service.py
  services/converter_limit_service.py
  services/converter_history_service.py
  services/converter_cleanup_service.py
  services/file_validation_service.py
  storage/converter_storage.py
  converters/
    base.py
    registry.py
    engine_plan.py
    pdf_engine.py
    image_engine.py
    ocr_engine.py
    text_engine.py
  workers/converter_tasks.py
  workers/converter_progress.py
  workers/converter_cleanup.py
  tests/converter/
```

### Layer Responsibilities

- Routes: validate request shape, resolve current user/guest session, call services, return schemas.
- Service layer: enforce limits, create jobs, build engine plans, move job state, resolve signed downloads.
- Validation layer: detect MIME, extension, signatures, encryption, page count, dimensions, text encoding, and corruption.
- Engine layer: run deterministic conversion adapters with explicit input/output contracts.
- Storage layer: store uploads, previews, intermediates, outputs, ZIPs, retention metadata, and signed URLs.
- Worker layer: execute jobs, update progress, handle retries, clean scratch paths, persist outputs.
- Admin layer: inspect jobs, retry safe failures, manage supported format pairs, adjust plan limits, delete files.

## 6. Public API Design

All endpoints return an app-standard error payload:

```json
{
  "error": {
    "code": "UNSUPPORTED_CONVERSION",
    "message": "PDF to HEIC is not supported yet.",
    "details": {}
  }
}
```

### Supported Formats

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/formats` |
| Auth | Optional |
| Rate limit | 120 requests/minute per IP |
| Response | See below |
| Errors | `RATE_LIMITED` |

```json
{
  "formats": [
    {
      "source": "pdf",
      "targets": ["txt", "csv", "jpg", "png", "searchable_pdf"],
      "supports_batch": true,
      "supports_ocr": true,
      "settings": ["page_range", "quality", "ocr_language", "remove_metadata"]
    }
  ],
  "limits": {
    "guest": { "max_file_size_mb": 25, "max_batch_files": 5 },
    "free": { "max_file_size_mb": 100, "max_batch_files": 20 }
  }
}
```

### Upload Files

| Item | Detail |
| --- | --- |
| Method | `POST` |
| Endpoint | `/api/converter/uploads` |
| Auth | Optional |
| Rate limit | Guest: 20 uploads/day; free: 100/day; premium: 1000/day |
| Body | `multipart/form-data` with `files[]`, optional `folder_path[]`, optional `guest_session_id` |
| Response | Uploaded file metadata |
| Errors | `UNSUPPORTED_FILE_TYPE`, `FILE_TOO_LARGE`, `BATCH_LIMIT_EXCEEDED`, `CORRUPTED_FILE`, `PASSWORD_REQUIRED`, `RATE_LIMITED`, `PLAN_LIMIT_REACHED` |

```json
{
  "uploads": [
    {
      "id": "upl_123",
      "original_name": "invoice.pdf",
      "detected_format": "pdf",
      "mime_type": "application/pdf",
      "size_bytes": 443821,
      "page_count": 2,
      "is_encrypted": false,
      "expires_at": "2026-06-04T00:00:00Z",
      "warnings": []
    }
  ]
}
```

### Start Conversion

| Item | Detail |
| --- | --- |
| Method | `POST` |
| Endpoint | `/api/converter/jobs` |
| Auth | Optional, owner required for history |
| Rate limit | Guest: 10 conversions/day; free: 50/day; premium: 500/day |
| Body | Upload IDs, target format, settings |
| Response | Job or batch job |
| Errors | `UNSUPPORTED_CONVERSION`, `PASSWORD_REQUIRED`, `INVALID_PASSWORD`, `PLAN_LIMIT_REACHED`, `RATE_LIMITED`, `FILE_EXPIRED` |

```json
{
  "upload_ids": ["upl_123"],
  "target_format": "txt",
  "settings": {
    "page_range": "1-2",
    "quality": "balanced",
    "ocr_mode": "auto",
    "ocr_language": ["eng"],
    "remove_metadata": false,
    "password": null
  }
}
```

```json
{
  "job": {
    "id": "job_123",
    "status": "pending",
    "progress": 0,
    "source_format": "pdf",
    "target_format": "txt",
    "estimated_seconds": 20,
    "warnings": ["Layout review may be needed for multi-column pages."],
    "created_at": "2026-06-03T00:00:00Z"
  }
}
```

### Get Job Status

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/jobs/{job_id}` |
| Auth | Owner or signed guest session |
| Rate limit | 120 requests/minute while active |
| Response | Job status, progress, warnings, outputs |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `DOWNLOAD_EXPIRED` |

```json
{
  "id": "job_123",
  "status": "completed",
  "progress": 1,
  "stage": "completed",
  "source_format": "pdf",
  "target_format": "txt",
  "warnings": [],
  "error": null,
  "outputs": [
    {
      "id": "out_123",
      "file_name": "invoice.txt",
      "mime_type": "text/plain; charset=utf-8",
      "size_bytes": 99120,
      "download_url": "/api/converter/jobs/job_123/download?file_id=out_123",
      "expires_at": "2026-06-04T00:00:00Z"
    }
  ]
}
```

### Download Output

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/jobs/{job_id}/download` |
| Auth | Owner or signed URL token |
| Rate limit | 60 requests/minute |
| Query | `file_id`, optional `token` |
| Response | Binary file stream |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `DOWNLOAD_EXPIRED`, `STORAGE_FAILED` |

### Download Batch ZIP

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/jobs/{job_id}/download.zip` |
| Auth | Owner or signed URL token |
| Rate limit | 20 requests/minute |
| Response | ZIP stream |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `DOWNLOAD_EXPIRED`, `PARTIAL_BATCH_FAILURE` |

### Cancel Job

| Item | Detail |
| --- | --- |
| Method | `POST` |
| Endpoint | `/api/converter/jobs/{job_id}/cancel` |
| Auth | Owner only |
| Rate limit | 30 requests/minute |
| Response | Updated job |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `JOB_NOT_CANCELABLE` |

### Retry Job

| Item | Detail |
| --- | --- |
| Method | `POST` |
| Endpoint | `/api/converter/jobs/{job_id}/retry` |
| Auth | Owner only |
| Rate limit | Same as start conversion |
| Body | Optional settings override |
| Response | New job ID linked to original |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `JOB_NOT_RETRYABLE`, `FILE_EXPIRED`, `PLAN_LIMIT_REACHED` |

### Delete Upload

| Item | Detail |
| --- | --- |
| Method | `DELETE` |
| Endpoint | `/api/converter/uploads/{upload_id}` |
| Auth | Owner or signed guest session |
| Rate limit | 60 requests/minute |
| Response | `{ "deleted": true }` |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `DELETE_FAILED` |

### History

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/history` |
| Auth | Required |
| Rate limit | 60 requests/minute |
| Query | `status`, `source_format`, `target_format`, `limit`, `cursor` |
| Response | Paginated jobs |
| Errors | `UNAUTHORIZED`, `RATE_LIMITED` |

### Preview

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/converter/previews/{file_id}` |
| Auth | Owner or signed guest session |
| Rate limit | 120 requests/minute |
| Response | Image/PDF/text preview stream or JSON preview |
| Errors | `NOT_FOUND`, `FORBIDDEN`, `PREVIEW_NOT_AVAILABLE`, `DOWNLOAD_EXPIRED` |

### OCR Conversion

| Item | Detail |
| --- | --- |
| Method | `POST` |
| Endpoint | `/api/converter/ocr/jobs` |
| Auth | Optional, OCR limits apply |
| Rate limit | Guest: 5 OCR jobs/day; free: 20/day; premium: 300/day |
| Body | Upload IDs, output type, OCR language, correction options |
| Response | OCR job |
| Errors | `OCR_NOT_AVAILABLE`, `OCR_LANGUAGE_NOT_INSTALLED`, `PLAN_LIMIT_REACHED`, `OCR_FAILED` |

```json
{
  "upload_ids": ["upl_123"],
  "output_type": "searchable_pdf",
  "settings": {
    "languages": ["eng", "urd"],
    "deskew": true,
    "rotate_pages": true,
    "preview_before_export": true
  }
}
```

### Admin Conversion Jobs

| Item | Detail |
| --- | --- |
| Method | `GET` |
| Endpoint | `/api/admin/converter/jobs` |
| Auth | Admin |
| Rate limit | 60 requests/minute |
| Query | `status`, `user_id`, `format`, `date_from`, `date_to`, `limit`, `cursor` |
| Response | Jobs with owner, state, errors, and storage expiry |
| Errors | `UNAUTHORIZED`, `FORBIDDEN` |

Admin APIs in this phase are for management and support, not observability.

## 7. Database Design

Use the existing user table. Add converter tables with strict ownership, TTL cleanup, and storage metadata.

### `uploaded_files`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `owner_user_id` | UUID nullable | FK to users for authenticated uploads. |
| `guest_session_id` | string nullable | Signed anonymous session ID. |
| `original_name` | string | Display only; never used as filesystem path. |
| `safe_name` | string | Sanitized output base name. |
| `storage_key` | string | Object/local storage key. |
| `mime_type` | string | Detected MIME. |
| `extension` | string | Normalized extension. |
| `detected_format` | string | Internal format ID. |
| `size_bytes` | integer | Uploaded size. |
| `sha256` | string | Deduplication/integrity. |
| `page_count` | integer nullable | PDFs where available. |
| `image_width` / `image_height` | integer nullable | Image files. |
| `is_encrypted` | boolean | PDF password state. |
| `metadata_json` | JSON | Extracted safe metadata. |
| `created_at` / `expires_at` / `deleted_at` | datetime | TTL and cleanup. |

Indexes: `(owner_user_id, created_at)`, `(guest_session_id, created_at)`, `(sha256)`, `(expires_at)`, `(deleted_at)`.

### `conversion_jobs`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `owner_user_id` | UUID nullable | FK to users. |
| `guest_session_id` | string nullable | Guest owner. |
| `batch_id` | UUID nullable | FK to batch job. |
| `status` | enum | `pending`, `queued`, `running`, `completed`, `failed`, `canceled`, `expired`. |
| `stage` | string | `validating`, `preparing`, `converting`, `ocr`, `post_processing`, `packaging`, `completed`. |
| `source_upload_id` | UUID | FK uploaded file. |
| `source_format` | string | Normalized source. |
| `target_format` | string | Normalized target. |
| `settings_json` | JSON | Conversion settings. |
| `engine_plan_json` | JSON | Selected engine and fallback path. |
| `progress` | numeric | 0 to 1. |
| `quality_warnings_json` | JSON | User-facing warnings. |
| `error_code` / `error_message` | string nullable | App error. |
| `retry_of_job_id` | UUID nullable | Retry lineage. |
| `started_at` / `finished_at` | datetime nullable | Runtime state. |
| `created_at` / `expires_at` | datetime | History and TTL. |

Indexes: `(owner_user_id, status, created_at)`, `(guest_session_id, status, created_at)`, `(status, created_at)`, `(batch_id)`, `(expires_at)`.

### `batch_jobs`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `owner_user_id` / `guest_session_id` | UUID/string nullable | Owner. |
| `status` | enum | Aggregate status. |
| `settings_json` | JSON | Shared settings. |
| `job_count` / `completed_count` / `failed_count` | integer | Batch progress. |
| `zip_storage_key` | string nullable | ZIP output. |
| `summary_json` | JSON | Per-file success/failure summary. |
| `created_at` / `expires_at` / `deleted_at` | datetime | TTL. |

Indexes: `(owner_user_id, created_at)`, `(guest_session_id, created_at)`, `(status, created_at)`, `(expires_at)`.

### `converted_files`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `job_id` | UUID | FK conversion job. |
| `storage_key` | string | Output object key. |
| `file_name` | string | Download name. |
| `mime_type` / `extension` | string | Output type. |
| `size_bytes` | integer | Output size. |
| `checksum` | string | Integrity. |
| `download_count` | integer | Product/admin usage, not observability dashboarding. |
| `created_at` / `expires_at` / `deleted_at` | datetime | TTL. |

Indexes: `(job_id)`, `(expires_at)`.

### `conversion_previews`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `upload_id` / `job_id` | UUID nullable | Source or output preview. |
| `preview_type` | string | `image`, `pdf`, `text`, `table`, `thumbnail`. |
| `storage_key` | string nullable | Streamable preview asset. |
| `preview_json` | JSON nullable | Text/table preview. |
| `created_at` / `expires_at` | datetime | TTL. |

### `ocr_results`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `job_id` | UUID | FK conversion job. |
| `engine` | string | `tesseract`, `ocrmypdf`, future engine. |
| `languages` | JSON | Requested languages. |
| `confidence` | numeric nullable | Average confidence. |
| `word_count` / `page_count` | integer | OCR metrics. |
| `text_storage_key` | string nullable | TXT/hOCR/TSV output. |
| `structure_json` | JSON | Blocks, lines, words, tables, fields. |
| `corrections_json` | JSON nullable | Manual correction layer. |
| `created_at` / `expires_at` | datetime | TTL. |

Indexes: `(job_id)`, `(confidence)`, `(expires_at)`.

### `usage_records`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `owner_user_id` / `guest_session_id` | UUID/string nullable | Subject. |
| `event_type` | string | `upload`, `conversion_started`, `ocr_page`, `download`, `cleanup`. |
| `source_format` / `target_format` | string nullable | Usage grouping. |
| `file_count` / `page_count` / `total_bytes` | integer | Limit enforcement. |
| `created_at` | datetime | Rolling window. |

Indexes: `(owner_user_id, created_at)`, `(guest_session_id, created_at)`, `(event_type, created_at)`.

### `subscription_limits`

| Field | Type | Notes |
| --- | --- | --- |
| `id` | UUID | Primary key. |
| `plan` | enum | `guest`, `free`, `premium`, `enterprise`. |
| `max_file_size_mb` | integer | Per file. |
| `daily_conversions` | integer | Conversion count. |
| `daily_ocr_pages` | integer | OCR page quota. |
| `batch_file_limit` | integer | Max files per batch. |
| `retention_hours` | integer | Output retention. |
| `priority` | integer | Queue priority. |
| `created_at` / `updated_at` | datetime | Admin updates. |

### `file_deletion_logs`

Use this for cleanup accountability, not monitoring.

- `id`, `storage_key`, `file_type`, `owner_user_id`, `guest_session_id`, `reason`, `deleted_at`, `error_message`.
- Indexes: `(deleted_at)`, `(owner_user_id)`.

## 8. Queue and Worker Design

### Queue Recommendation

Use Celery with Redis for v1. It fits the existing Python/FastAPI stack, supports separate workers, explicit queues, retry policies, and task timeouts. RQ is simpler but weaker for complex routing, retries, priorities, and task orchestration. BullMQ is excellent in Node environments but adds a second runtime.

### Queues

| Queue | Workload | Worker Dependencies |
| --- | --- | --- |
| `conversion.fast` | Small image, TXT, CSV, Markdown, metadata, ZIP packaging | Pillow, PyMuPDF, stdlib CSV/ZIP |
| `conversion.pdf` | PDF render, PDF compression, PDF/A, PDF extraction | PyMuPDF, qpdf, pikepdf, Ghostscript |
| `conversion.ocr` | OCR and searchable PDF | Tesseract, OCRmyPDF, language packs |
| `conversion.batch` | Batch orchestration and ZIP finalization | Storage client, job service |

### Progress Contract

Workers should update:

- `status`: queued/running/completed/failed/canceled.
- `stage`: validating/preparing/converting/ocr/post_processing/packaging.
- `progress`: 0 to 1.
- `quality_warnings_json`: warnings safe for users.
- `error_code` and `error_message`: on failure.

### Retry Strategy

- Retry transient storage failures, temporary PDF/OCR tool failures, and worker interruption up to 2 times with exponential backoff.
- Do not retry deterministic failures such as unsupported type, invalid password, file too large, corrupted source, missing OCR language, and plan limit reached.
- Preserve failed job output/debug artifacts only in short-lived scratch storage if needed for support; delete with normal cleanup.

### Cancellation

- Pending jobs can be canceled immediately.
- Running jobs set `cancel_requested=true`; worker checks before stages and stops safely.
- External processes must run in their own process group so the worker can terminate them on cancellation or timeout.

### Resource Control

- Set hard and soft timeouts by queue.
- Run each job in an isolated temp directory.
- Limit concurrent OCR and advanced PDF workers more aggressively than image/text workers.
- Reject or defer oversized jobs before worker execution.
- Clean scratch directories in `finally` blocks.

### Dead Letter Handling

- Move repeatedly failed transient jobs to a failed state with `error_code=WORKER_FAILED`.
- Admins can retry only when source files still exist and the error is retryable.
- This is job management, not an observability dashboard.

## 9. Storage Strategy

### Recommendation

Use S3-compatible object storage in production and local disk only for worker scratch space. Use MinIO for local/staging if production will use S3/R2. The API should depend on a storage abstraction so the same code works for local, MinIO, R2, and S3.

### Storage Comparison

| Option | Pros | Cons | Use When |
| --- | --- | --- | --- |
| Local disk | Simple and fast for development | Hard to scale horizontally; cleanup risk; not durable | Local dev and tests only. |
| MinIO | S3-compatible, local/staging friendly | Must operate storage service | Development, staging, self-hosted deployments. |
| Cloudflare R2 | Low egress cost, S3-compatible | Some AWS ecosystem gaps | Download-heavy SaaS with global users. |
| AWS S3 | Mature, durable, lifecycle rules, compliance integrations | Higher cost and setup complexity | Production SaaS needing broad cloud maturity. |

### Storage Prefixes

- `converter/uploads/{owner_or_guest}/{upload_id}/source`
- `converter/previews/{file_id}/...`
- `converter/intermediate/{job_id}/...`
- `converter/outputs/{job_id}/...`
- `converter/batches/{batch_id}/outputs.zip`
- `converter/ocr/{job_id}/...`

### Retention Defaults

| Plan | Upload Retention | Output Retention | History Row Retention |
| --- | --- | --- | --- |
| Guest | 24 hours | 24 hours | 24 hours |
| Free | 24 hours | 7 days | 90 days |
| Premium | 72 hours | 30 days | 1 year |
| Enterprise | Configurable | Configurable | Configurable |

## 10. Recommended Libraries and Tools

| Tool | Used For | Pros | Cons | When To Use | Production Concerns | Accuracy/Performance |
| --- | --- | --- | --- | --- | --- | --- |
| PyMuPDF/MuPDF | PDF render, images, text geometry, previews | Fast, strong PDF APIs | Extraction can be imperfect for complex PDFs | PDF preview, raster export, text extraction | Validate encrypted/corrupt PDFs | Fast; high render quality. |
| Poppler | PDF rendering/extraction | Mature CLI tools | External binaries | Fallback rendering/extraction | Install exact version in images | Good quality, moderate speed. |
| Python csv module | CSV preview, validation, and export | Built in, deterministic | Not a spreadsheet renderer | CSV/TXT/Markdown conversions | Validate UTF-8 and row sizes | Fast and reliable for plain CSV. |
| Pillow | Image conversion | Safe, common, Python-native | Limited vector/HEIC without plugins | JPG/PNG/WebP/TIFF/BMP | Avoid decompression bombs; set max pixels | Fast and reliable. |
| ImageMagick | Broad image conversion | Huge format coverage | Security history, policy complexity | Fallback for SVG/HEIC/TIFF edge cases | Strict policy.xml, sandbox, no remote reads | Powerful, moderate speed. |
| CairoSVG | SVG to PNG/PDF | Focused SVG rendering | SVG compatibility limits | Sanitized SVG conversion | Disable unsafe external resources | Good for simple SVG, fast. |
| Tesseract OCR | OCR words/text | Self-hosted, mature, language packs | Accuracy varies by scan quality | Primary OCR engine v1 | Install language packs, tune DPI | Good for clean scans, CPU-bound. |
| OCRmyPDF | Searchable PDF | Best wrapper for PDF OCR layer | Depends on Tesseract/Ghostscript | Scanned PDF to searchable PDF | Timeout and temp storage | High practical quality, slower. |
| EasyOCR | OCR fallback | Neural OCR, many languages | Heavy dependencies | Future fallback experiments | GPU/CPU planning | Good for some scripts, slower CPU. |
| PaddleOCR | OCR/table fallback | Strong OCR/table ecosystem | Heavy runtime | Future enterprise OCR | Model management | High potential accuracy, heavier. |
| qpdf | PDF encryption/repair/linearization | Mature PDF CLI | CLI dependency | Password handling, repair | Secure args, timeout | Fast. |
| pikepdf | PDF manipulation | Pythonic qpdf wrapper | Needs qpdf | Metadata, encryption, cleanup | Careful incremental saves | Fast for structural operations. |
| Ghostscript | PDF/A, compression, repair | Mature and powerful | Quality/security flags matter | PDF/A/compression fallback | Strict sandbox flags | Good, can be slow on large PDFs. |

## 11. Conversion Quality Strategy

- Detect document class before conversion: digital PDF, scanned PDF, hybrid PDF, image, text, CSV, Markdown, encrypted, corrupted, large, batch.
- Store an engine plan before running work so the user and admin records can explain how conversion was attempted.
- Use digital extraction for digital PDFs and OCR only for scanned or OCR-requested workflows.
- Keep page ranges and selected pages applied before expensive conversion whenever possible.
- Normalize DPI for OCR to 300 DPI unless source quality suggests a different safe value.
- Preserve fonts when embedded or available; substitute with warning when missing.
- Preserve transparent image backgrounds by asking for output background color when converting to JPG/PDF.
- Preserve tables through dedicated table extraction where possible; flag low-confidence output when the requested output is CSV.
- Preserve metadata by default for authenticated users unless they select remove metadata; for security-sensitive workflows expose removal prominently.
- For right-to-left languages and Urdu/Arabic:
  - Install Tesseract language packs.
  - Store text direction metadata where available.
  - Warn that OCR review is recommended.
  - Use fonts with Urdu/Arabic coverage in generated PDF/text-preview outputs.
- Score quality after conversion where possible: output exists, page count matches, file size is plausible, extracted text count is plausible, OCR confidence is above threshold.
- Add warnings instead of silently claiming perfect conversion.

## 12. File Security Plan

- Validate by extension, MIME type, and magic bytes.
- Enforce allowlists per endpoint and per conversion pair.
- Reject path traversal and never use original filenames for storage paths.
- Sanitize display filenames separately from storage keys.
- Set max file size, page count, pixel count, batch count, and OCR page limits before storage/processing.
- Detect encrypted PDFs early and require password only for the conversion request that needs it.
- Never persist passwords; pass them only to the worker through encrypted/short-lived job context or re-fetch from secure request context if supported.
- Reject unsupported binary document formats before storage.
- Disable external network access for HTML/SVG conversion unless explicitly trusted later.
- Use isolated temp directories for every worker job.
- Run external binaries with argument arrays, not shell-concatenated strings.
- Apply process timeouts and kill child process groups on timeout.
- Use signed download URLs with expiration.
- Auto-delete uploads, previews, OCR intermediates, outputs, and ZIPs.
- Add malware scanning before opening conversion to production users at scale.
- Keep security event records for blocked file, failed password, deleted file, and admin delete. Broader observability is deferred.

## 13. Pricing and Limits Strategy

Initial limits should be configurable from `subscription_limits`, not hard-coded.

| Plan | Max File | Daily Conversions | Batch Files | OCR Pages/Day | Output Retention | Queue Priority |
| --- | --- | --- | --- | --- | --- | --- |
| Guest | 25 MB | 10 | 5 | 20 | 24 hours | Normal |
| Free | 100 MB | 50 | 20 | 100 | 7 days | Normal |
| Premium | 500 MB | 500 | 100 | 2000 | 30 days | High |
| Enterprise | Custom | Custom | Custom | Custom | Custom | Highest |

Paywall/upgrade prompts:

- Before upload when file size clearly exceeds limit.
- Before conversion when daily/batch/OCR limits are exceeded.
- After successful guest conversion as a soft sign-up prompt.
- On history page when expired outputs are visible but unavailable.

Watermarks:

- Do not watermark edited PDFs by default.
- If conversion watermarking is introduced, apply only to guest/free conversion outputs where product strategy requires it and disclose before conversion.

Ads:

- Avoid ads in the editor/converter workspace for professional trust.

## 14. Admin Panel Plan

Admin features for this phase are management-focused:

- View all conversion jobs by status, user, guest session, format pair, created date, and expiry.
- View failed conversions with error code, user-facing message, retryability, and source availability.
- Retry safe failures.
- Cancel pending/running jobs where supported.
- Delete uploads, outputs, previews, OCR intermediates, and ZIPs.
- View and update supported format pairs.
- View and update plan limits.
- Block abusive users or guest sessions.
- View cleanup queue results and deletion failures.
- View user usage records for support and limit disputes.

Deferred until observability work resumes:

- Worker health dashboards.
- Queue depth dashboards.
- System performance monitoring.
- OCR usage graphs.
- Centralized log search.

## 15. Error Handling Plan

| Code | User Message | Retry? | Notes |
| --- | --- | --- | --- |
| `UNSUPPORTED_FILE_TYPE` | "This file type is not supported for conversion yet." | No | Show supported types. |
| `UNSUPPORTED_CONVERSION` | "This conversion path is not available yet." | No | Suggest closest supported target. |
| `FILE_TOO_LARGE` | "This file is larger than your current plan allows." | No | Show plan limit. |
| `BATCH_LIMIT_EXCEEDED` | "This batch has too many files for your current plan." | No | Let user remove files. |
| `CORRUPTED_FILE` | "We could not read this file. It may be damaged." | No | Suggest re-export/upload. |
| `PASSWORD_REQUIRED` | "This PDF is password-protected. Enter the password to continue." | Yes | Do not store password. |
| `INVALID_PASSWORD` | "That password did not unlock the file." | Yes | Allow re-entry. |
| `OCR_NOT_AVAILABLE` | "OCR is not available on this server right now." | Later | Configuration/dependency error. |
| `OCR_LANGUAGE_NOT_INSTALLED` | "The selected OCR language is not installed yet." | No | Offer installed languages. |
| `OCR_FAILED` | "OCR could not read enough text from this file." | Maybe | Suggest clearer scan/language. |
| `CONVERSION_TIMEOUT` | "This conversion took too long and was stopped." | Maybe | Offer lower page range/quality. |
| `CONVERSION_FAILED` | "The conversion failed. Try another quality setting or output format." | Maybe | Generic engine failure. |
| `WORKER_FAILED` | "The conversion worker stopped before finishing this file." | Yes | Retryable if source exists. |
| `STORAGE_FAILED` | "We could not store the converted file. Please try again." | Yes | Transient. |
| `DOWNLOAD_EXPIRED` | "This download has expired. Run the conversion again." | No | Source may also be expired. |
| `RATE_LIMITED` | "Too many requests. Please wait a moment and try again." | Yes | Include retry-after. |
| `PLAN_LIMIT_REACHED` | "You have reached your conversion limit for today." | No | Upgrade/sign-in prompt. |
| `PARTIAL_BATCH_FAILURE` | "Some files converted successfully, but a few failed." | Partial | Provide per-file result. |
| `FORBIDDEN` | "You do not have access to this file or job." | No | Ownership check. |
| `FILE_EXPIRED` | "The source file has expired. Upload it again to continue." | No | Cleanup already happened. |

## 16. Frontend Implementation Plan

### Routes

- `/convert`: converter landing page.
- `/convert/:source-to-:target`: individual converter page, e.g. `/convert/pdf-to-word`.
- `/convert/jobs/:jobId`: progress/result page.
- `/app/history/conversions`: authenticated conversion history.

### Shared Components

- `ConverterToolGrid`: grouped tool discovery.
- `ConversionUploadZone`: drag/drop, file picker, folder picker.
- `ConversionFileList`: batch validation and per-file controls.
- `ConversionSettingsPanel`: dynamic settings from `/api/converter/formats`.
- `ConversionPreview`: image/PDF/text/table preview.
- `ConversionProgress`: stage, progress, warnings, per-file batch progress.
- `ConversionResult`: download, ZIP, retry, convert another.
- `ConversionErrorState`: user-friendly errors and recovery.
- `ConversionHistoryTable`: authenticated history.

### State and Polling

- Use React Query for uploads, start job, status polling, retry, cancel, and history.
- Poll active jobs every 1-2 seconds, back off after completion/failure.
- Stop polling expired/canceled jobs.
- Keep guest session ID in localStorage with a signed/opaque server value.

## 17. Backend Implementation Phases

### Phase 1: Foundation and Image/PDF Basics

- Add converter models, schemas, routes, service layer, storage abstraction, and supported format registry.
- Implement upload validation and local/S3-compatible storage interface.
- Implement image conversions with Pillow.
- Implement PDF to image with PyMuPDF.
- Implement image to PDF.
- Add job polling, downloads, ZIP packaging, cleanup, and history.
- Add frontend converter landing and reusable conversion page.

Acceptance criteria:

- Guest can convert PNG to JPG, JPG to PDF, and PDF to PNG.
- Logged-in user sees conversion history.
- Multi-page PDF to images returns ZIP.
- Expired downloads are blocked and cleaned up.

### Phase 2: Structured PDF, Image, And Text Conversion

- Add PDF to TXT/Markdown/CSV extraction.
- Add TXT/Markdown/CSV to PDF rendering.
- Add CSV delimiter detection and stronger table previews.
- Add image batch conversion and batch ZIP packaging.
- Add PDF compression and PDF/A path.

Acceptance criteria:

- PDF to TXT extracts text with page-range support.
- CSV to PDF renders a readable controlled layout.
- Batch image conversion returns per-file statuses and a ZIP.
- PDF compression produces smaller output with a quality warning profile.

### Phase 3: OCR-Based Conversion

- Add OCRmyPDF/Tesseract worker dependencies and language pack configuration.
- Add scanned PDF to searchable PDF.
- Add image/scanned PDF to TXT.
- Add OCR to TXT/CSV/JSON.
- Add OCR confidence, preview, and correction-layer data model.
- Add Urdu/Arabic OCR test fixtures and language selection.

Acceptance criteria:

- Searchable PDF output contains extractable text.
- OCR confidence is returned and shown in UI.
- Low-confidence OCR triggers review warning.
- Scanned table fixture exports to CSV with flagged low-confidence cells.

### Phase 4: Production Hardening

- Add malware scanning.
- Add stronger sandboxing and resource controls.
- Add admin management screens.
- Add broader fixture suite and load/performance tests.
- Add storage lifecycle rules.
- Keep observability deferred until explicitly requested.

## 18. Testing Strategy

### Unit Tests

| Area | Test | Expected Result |
| --- | --- | --- |
| File validation | Extension/MIME/signature mismatch | Reject with `UNSUPPORTED_FILE_TYPE`. |
| File validation | Oversized upload | Reject with `FILE_TOO_LARGE`. |
| PDF validation | Password-protected PDF without password | Return `PASSWORD_REQUIRED`. |
| Conversion matrix | Unsupported target | Return `UNSUPPORTED_CONVERSION`. |
| Settings | Invalid page range | Return validation error before worker job. |
| Engine planning | Scanned PDF to TXT | Select OCR text path. |
| Engine planning | Digital PDF to TXT | Select PyMuPDF text path. |
| Storage | Unsafe filename | Generate safe storage key. |
| Cleanup | Expired output | Delete object and mark row deleted. |

### API Tests

- Upload single valid file.
- Upload batch within and above limits.
- Start conversion with valid settings.
- Fetch pending/running/completed/failed job.
- Download output and ZIP.
- Retry retryable failure.
- Reject retry when source expired.
- Cancel pending job.
- Enforce guest and authenticated ownership.
- List conversion history for owner only.
- Delete upload and block later conversion.

### Worker Tests

- JPG to PNG, PNG to JPG, WebP to PNG, TIFF to PDF, HEIC to JPG where dependency installed.
- PDF to PNG across page ranges and DPI settings.
- Multi-page PDF to ZIP images.
- TXT/CSV/Markdown to PDF through structured fixtures.
- PDF to TXT/CSV/Markdown across simple and layout-sensitive fixtures.
- PDF compression and PDF/A conversion.
- OCR searchable PDF with mocked and real small fixtures.
- Timeout and cancellation.
- Partial batch success.

### Quality Regression Fixtures

- Simple digital PDF.
- Multi-column report.
- Invoice with tables.
- Spreadsheet with multiple sheets.
- Slide deck with images.
- Scanned black-and-white PDF.
- Skewed low-quality scan.
- Urdu/Arabic sample.
- Corrupted PDF.
- Password-protected PDF.
- Large PDF near plan limit.

### Frontend Tests

- Converter landing renders tool groups.
- Individual converter page displays accepted formats and settings.
- Drag/drop and file picker update upload state.
- Validation errors show user-friendly messages.
- Progress screen updates stages.
- Success screen exposes download/ZIP.
- Partial batch failure shows successful and failed rows.
- Mobile layout does not overlap text or controls.

## 19. Deployment Plan

### Docker Images

- API image: FastAPI application and lightweight validation libraries.
- Worker base image: shared app code and storage clients.
- PDF worker image: PyMuPDF dependencies, qpdf, pikepdf, Ghostscript, Poppler if used.
- OCR worker image: Tesseract, OCRmyPDF, language packs, image preprocessing libraries.
- Image worker image: Pillow, pillow-heif, ImageMagick/CairoSVG when enabled.
- Text worker image: PyMuPDF and standard Python text/CSV libraries.

### Services

- FastAPI API.
- Redis broker.
- Database.
- Object storage or local storage in development.
- Worker pools per queue.
- Cleanup worker/scheduler.
- Reverse proxy.

### Docker Compose

- Add worker services by queue.
- Add Redis if not already present.
- Add MinIO for local S3-compatible storage if production object storage is planned.
- Mount temp volumes for workers only.

### Kubernetes-Ready Shape

- Separate deployments for API and each worker type.
- Horizontal scaling by queue.
- Resource requests/limits per worker type.
- Persistent object storage, not pod filesystem.
- CronJob for cleanup.
- Secrets for storage credentials and signing keys.

### Backups and Retention

- Back up database rows for history and billing/usage.
- Do not back up short-lived temporary files unless enterprise retention requires it.
- Use object storage lifecycle rules as a second layer behind cleanup jobs.

## 20. Final Deliverables

### Engineering Deliverables

- Supported conversion matrix registry.
- Converter route group and schemas.
- Upload validation service.
- Storage abstraction and signed downloads.
- Conversion job, batch job, output file, OCR result, usage, limit, and cleanup models.
- Celery task definitions and queue routing.
- Engine adapters for PDF, image, text/CSV/Markdown, and OCR workflows.
- Cleanup scheduler.
- Admin management APIs.
- Frontend converter landing, tool page, upload/settings/progress/result/error flows.
- Authenticated history.
- Guest session support and limits.
- Fixture-based test suite.
- Docker/deployment updates.

### Product Deliverables

- Converter landing page.
- Individual conversion pages.
- Batch conversion flow.
- OCR conversion flow with preview and confidence.
- Download and ZIP experience.
- Conversion history.
- Clear error states and recovery paths.
- Guest/free/premium/enterprise limit messaging.

### Security Deliverables

- File signature validation.
- MIME/extension allowlist.
- Size/page/pixel/batch limits.
- Password-protected PDF handling.
- Temporary file isolation.
- Signed downloads.
- Auto deletion.
- Metadata removal setting.
- Unsupported binary document rejection policy.
- Malware scanning before broad production use.

## 21. Build Order For The Team

1. Add models, storage abstraction, supported-format registry, and upload validation.
2. Ship image conversion and PDF-to-image as the first thin vertical slice.
3. Add job polling, downloads, ZIP packaging, history, limits, and cleanup.
4. Add converter frontend flow and connect it to the thin slice.
5. Add batch orchestration, limits, cleanup, and admin management.
6. Add PDF compression/PDF-A and OCR conversion engines with confidence review.
7. Add production hardening.
8. Revisit observability only when explicitly prioritized.
