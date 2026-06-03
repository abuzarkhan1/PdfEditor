from __future__ import annotations

import os
from pathlib import Path
from typing import List


class Settings:
    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "development")
        self.app_name = os.getenv("APP_NAME", "ExactPDF")
        self.api_prefix = "/api"
        self.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
        self.max_page_count = int(os.getenv("MAX_PAGE_COUNT", "100"))
        self.auto_delete_hours = int(os.getenv("AUTO_DELETE_HOURS", "24"))
        self.converter_max_batch_files = int(os.getenv("CONVERTER_MAX_BATCH_FILES", "5"))
        self.converter_default_dpi = int(os.getenv("CONVERTER_DEFAULT_DPI", "144"))
        self.converter_max_image_pixels = int(os.getenv("CONVERTER_MAX_IMAGE_PIXELS", "50000000"))
        self.converter_daily_uploads = int(os.getenv("CONVERTER_DAILY_UPLOADS", "50"))
        self.converter_daily_conversions = int(os.getenv("CONVERTER_DAILY_CONVERSIONS", "100"))
        self.converter_daily_ocr_pages = int(os.getenv("CONVERTER_DAILY_OCR_PAGES", "50"))
        self.converter_guest_daily_uploads = int(os.getenv("CONVERTER_GUEST_DAILY_UPLOADS", "10"))
        self.converter_guest_daily_conversions = int(os.getenv("CONVERTER_GUEST_DAILY_CONVERSIONS", "20"))
        self.converter_guest_daily_ocr_pages = int(os.getenv("CONVERTER_GUEST_DAILY_OCR_PAGES", "10"))
        self.converter_max_pdf_pages = int(os.getenv("CONVERTER_MAX_PDF_PAGES", str(self.max_page_count)))
        self.converter_job_timeout_seconds = int(os.getenv("CONVERTER_JOB_TIMEOUT_SECONDS", "180"))
        self.malware_scan_enabled = os.getenv("MALWARE_SCAN_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
        self.jwt_secret_key = os.getenv("JWT_SECRET_KEY", "change_me")
        backend_root = Path(__file__).resolve().parents[1]
        self.storage_dir = Path(os.getenv("APP_STORAGE_DIR", backend_root / "storage"))
        default_database_url = "postgresql://postgres:postgres@localhost:5432/pdf_editor"
        self.database_url = os.getenv("DATABASE_URL", default_database_url)
        self.redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
        self.storage_backend = os.getenv("STORAGE_BACKEND", "local").lower()
        self.object_storage_bucket = os.getenv("OBJECT_STORAGE_BUCKET", "exactpdf")
        self.object_storage_region = os.getenv("OBJECT_STORAGE_REGION", "us-east-1")
        self.minio_endpoint = os.getenv("MINIO_ENDPOINT", "minio:9000")
        self.minio_access_key = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
        self.minio_secret_key = os.getenv("MINIO_SECRET_KEY", "minioadmin")

        self.render_scale = float(os.getenv("PDF_RENDER_SCALE", "2"))
        self.thumbnail_width = int(os.getenv("PDF_THUMBNAIL_WIDTH", "220"))
        self.ocr_enabled = os.getenv("OCR_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
        self.ocr_render_scale = float(os.getenv("OCR_RENDER_SCALE", str(self.render_scale)))
        self.ocr_min_confidence = float(os.getenv("OCR_MIN_CONFIDENCE", "45"))
        self.tesseract_cmd = os.getenv("TESSERACT_CMD", "tesseract")
        self.access_token_expire_minutes = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "240"))
        self.run_jobs_inline = os.getenv("RUN_JOBS_INLINE", "true").lower() in {"1", "true", "yes", "on"}
        self.enqueue_jobs = os.getenv("ENQUEUE_JOBS", "false").lower() in {"1", "true", "yes", "on"}
        self.signed_url_expire_seconds = int(os.getenv("SIGNED_URL_EXPIRE_SECONDS", "900"))
        self.cors_origins = self._csv(
            os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        )

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @staticmethod
    def _csv(value: str) -> List[str]:
        return [part.strip() for part in value.split(",") if part.strip()]


def get_settings() -> Settings:
    return Settings()
