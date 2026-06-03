# ExactPDF Backend

FastAPI backend for the first ExactPDF implementation slice.

This backend keeps the original PDF immutable, stores product metadata in SQLAlchemy models, renders page images with PyMuPDF, and exports by replaying active edit operations onto a fresh copy of the original PDF. Simple text edits now attempt true content-stream rewrite first, preserving selectable text, with an automatic visual replacement fallback for unsafe PDFs. Scanned PDFs can be OCR-processed into clickable word boxes and exported with patched scanned-text replacements.

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## Test

```bash
pytest
```

## Implemented API Surface

- `POST /api/auth/register`
- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/documents/upload`
- `GET /api/documents`
- `GET /api/documents/{document_id}`
- `GET /api/documents/{document_id}/pages`
- `GET /api/documents/{document_id}/pages/{page_number}/render`
- `POST /api/editor/hit-test`
- `POST /api/editor/replace-text`
- `POST /api/editor/undo`
- `POST /api/editor/redo`
- `POST /api/export/{document_id}/preview-quality`
- `POST /api/export/{document_id}`
- `GET /api/export/jobs/{job_id}/download`
- `GET /api/jobs`
- `GET /api/jobs/{job_id}`
- `POST /api/jobs/{job_id}/run`
- `POST /api/ocr/{document_id}/run`
- `GET /api/ocr/jobs/{job_id}`
- `POST /api/maintenance/cleanup-expired`

## Persistence

Local development and Docker Compose use PostgreSQL. Alembic migration files live under `app/db/migrations`.

## Object Storage

Local development defaults to filesystem storage under `APP_STORAGE_DIR`. Set `STORAGE_BACKEND=minio` or `STORAGE_BACKEND=s3` to mirror originals, rendered pages, thumbnails, page JSON, and exports to an S3-compatible bucket. The PDF engine still reads and writes local cached paths, which keeps PyMuPDF operations fast and worker-friendly.

Relevant settings:

- `OBJECT_STORAGE_BUCKET`
- `OBJECT_STORAGE_REGION`
- `MINIO_ENDPOINT`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`

## Job Execution

`RUN_JOBS_INLINE=true` keeps local development simple by executing analysis/export work during the request after creating durable job records. Set `RUN_JOBS_INLINE=false` to leave jobs pending for manual execution via `POST /api/jobs/{job_id}/run`.

Set both `RUN_JOBS_INLINE=false` and `ENQUEUE_JOBS=true` to dispatch analysis/export work through Celery:

```bash
celery -A app.celery_app.celery_app worker --loglevel=info --concurrency=2
```

Page image URLs and export download URLs are returned as short-lived signed links. Tune their lifetime with `SIGNED_URL_EXPIRE_SECONDS`.

## Remaining Production Depth

OCR, scanned-PDF reconstruction, and true content stream rewriting are represented in the architecture and project structure. The current running implementation keeps local filesystem storage as the easiest default while Docker Compose exercises PostgreSQL, Redis/Celery, and MinIO.
OCR and scanned-PDF reconstruction remain the largest document-engine gaps. True content-stream rewrite currently covers simple exact text-showing streams and should be expanded gradually for complex encodings, split glyph runs, and transformed text.
OCR is self-hosted through Tesseract. Local development returns `OCR_NOT_AVAILABLE` until the Tesseract binary is installed; Docker images install `tesseract-ocr`.
