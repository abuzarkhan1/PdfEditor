from __future__ import annotations

from fastapi import UploadFile

from app.core.exceptions import FileValidationError


async def validate_pdf_upload(file: UploadFile, max_size_bytes: int) -> bytes:
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise FileValidationError("INVALID_EXTENSION", "Please upload a PDF file.")

    content_type = (file.content_type or "").lower()
    allowed_types = {"application/pdf", "application/x-pdf", "application/octet-stream"}
    if content_type and content_type not in allowed_types:
        raise FileValidationError("INVALID_MIME_TYPE", "Please upload a valid PDF file.")

    data = await file.read()
    if not data:
        raise FileValidationError("EMPTY_FILE", "This PDF appears to be empty.")

    if len(data) > max_size_bytes:
        raise FileValidationError("FILE_TOO_LARGE", "This PDF is larger than the upload limit.")

    if not data.startswith(b"%PDF-"):
        raise FileValidationError("INVALID_PDF", "We could not read this PDF properly.")

    return data

