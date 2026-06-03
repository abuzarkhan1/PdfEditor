# ExactPDF

ExactPDF is a professional online PDF editor focused on exact-style text editing:

```txt
Upload PDF -> Click Text -> Edit -> Export Professionally
```

This repository now contains a working first implementation slice:

- React + Vite + TypeScript frontend
- FastAPI backend
- SQLAlchemy persistence with PostgreSQL
- Registration/login with signed bearer tokens plus a local development user fallback
- PyMuPDF PDF analysis, rendering, hit testing, and export
- Operation-based text replacement with audit-ready database records
- Persistent processing jobs for PDF analysis, with inline local execution and queued-worker-ready boundaries
- Celery worker wiring for queued analysis, export, and cleanup jobs
- Optional MinIO/S3-compatible object storage with local path caching for the PDF engine
- Short-lived signed URLs for page renders, thumbnails, and export downloads
- Hybrid export engine with conservative true content-stream rewrite for simple text edits and visual fallback for complex PDFs
- Self-hosted OCR path for scanned PDFs, including OCR jobs, clickable OCR text boxes, and scanned-text export reconstruction
- Export quality preview
- Docker Compose with backend, frontend, Celery worker, PostgreSQL, Redis, MinIO, and Nginx
- Alembic migration scaffolding with an initial schema revision

## Local Development

Backend:

```bash
cd pdf-editor-backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd pdf-editor-frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Docker Compose

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/api`
- Nginx: `http://localhost:8080`
- MinIO console: `http://localhost:9001`

## Implementation Notes

The current implementation uses local filesystem object storage by default for direct local development, or MinIO/S3-compatible storage when `STORAGE_BACKEND=minio` or `STORAGE_BACKEND=s3`. Jobs can run inline or through Redis/Celery depending on environment configuration. Database records are now the source of truth for users, documents, pages, processing jobs, operations, export jobs, and audit logs.

The remaining production work is mostly document-engine depth: improve OCR accuracy/layout grouping, add richer inpainting for complex scanned backgrounds, and continue broadening true content-stream rewrite coverage for more complex encodings and fragmented text.
