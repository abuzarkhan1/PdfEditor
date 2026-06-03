from __future__ import annotations

from typing import Dict, List

IMAGE_FORMATS = {"jpg", "jpeg", "png", "webp", "tiff", "tif", "bmp"}
NORMALIZED_IMAGE_FORMATS = {"jpg", "png", "webp", "tiff", "bmp"}
PDF_FORMATS = {"pdf"}
TEXT_FORMATS = {"txt", "csv", "md", "markdown"}
NORMALIZED_TEXT_FORMATS = {"txt", "csv", "md"}
OCR_TARGET_FORMATS = {"ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"}
PDF_UTILITY_FORMATS = {"compressed_pdf", "pdfa"}

SUPPORTED_FORMATS: Dict[str, Dict] = {
    "pdf": {
        "targets": ["jpg", "png", "webp", "tiff", "txt", "md", "csv", "compressed_pdf", "pdfa", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["page_range", "dpi", "quality", "password", "remove_metadata", "ocr_language"],
    },
    "txt": {
        "targets": ["pdf", "md", "csv"],
        "supports_batch": True,
        "supports_ocr": False,
        "settings": [],
    },
    "csv": {
        "targets": ["pdf", "txt", "md"],
        "supports_batch": True,
        "supports_ocr": False,
        "settings": ["delimiter", "page_size", "orientation"],
    },
    "md": {
        "targets": ["pdf", "txt", "csv"],
        "supports_batch": True,
        "supports_ocr": False,
        "settings": [],
    },
    "jpg": {
        "targets": ["png", "webp", "pdf", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["quality", "width", "height", "dpi", "page_size", "orientation", "fit", "margin", "ocr_language"],
    },
    "png": {
        "targets": ["jpg", "webp", "pdf", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["quality", "width", "height", "dpi", "background_color", "page_size", "orientation", "fit", "margin", "ocr_language"],
    },
    "webp": {
        "targets": ["jpg", "png", "pdf", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["quality", "width", "height", "dpi", "background_color", "page_size", "orientation", "fit", "margin", "ocr_language"],
    },
    "tiff": {
        "targets": ["jpg", "png", "pdf", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["quality", "width", "height", "dpi", "page_size", "orientation", "fit", "margin", "ocr_language"],
    },
    "bmp": {
        "targets": ["jpg", "png", "pdf", "ocr_txt", "ocr_csv", "ocr_json", "searchable_pdf"],
        "supports_batch": True,
        "supports_ocr": True,
        "settings": ["quality", "width", "height", "dpi", "page_size", "orientation", "fit", "margin", "ocr_language"],
    },
}


def normalize_format(value: str) -> str:
    normalized = value.lower().strip().lstrip(".")
    if normalized == "jpeg":
        return "jpg"
    if normalized in {"tif", "tiff"}:
        return "tiff"
    if normalized == "markdown":
        return "md"
    if normalized in {"compressed-pdf", "compressedpdf"}:
        return "compressed_pdf"
    if normalized in {"pdf-a", "pdf_a"}:
        return "pdfa"
    if normalized in {"ocr-txt", "ocrtext"}:
        return "ocr_txt"
    if normalized in {"ocr-csv"}:
        return "ocr_csv"
    if normalized in {"ocr-json"}:
        return "ocr_json"
    if normalized in {"searchable-pdf", "searchablepdf"}:
        return "searchable_pdf"
    return normalized


def is_supported_source(source: str) -> bool:
    return normalize_format(source) in SUPPORTED_FORMATS


def is_supported_conversion(source: str, target: str) -> bool:
    source = normalize_format(source)
    target = normalize_format(target)
    return target in SUPPORTED_FORMATS.get(source, {}).get("targets", [])


def formats_payload() -> List[Dict]:
    return [
        {
            "source": source,
            "targets": list(metadata["targets"]),
            "supports_batch": bool(metadata["supports_batch"]),
            "supports_ocr": bool(metadata["supports_ocr"]),
            "settings": list(metadata["settings"]),
        }
        for source, metadata in sorted(SUPPORTED_FORMATS.items())
    ]


def engine_plan(source: str, target: str) -> Dict:
    source = normalize_format(source)
    target = normalize_format(target)
    if source == "pdf" and target in NORMALIZED_IMAGE_FORMATS:
        return {"engine": "pymupdf", "operation": "pdf_to_image", "source": source, "target": target}
    if source == "pdf" and target in NORMALIZED_TEXT_FORMATS:
        return {"engine": "pymupdf-text", "operation": "pdf_to_text", "source": source, "target": target}
    if source == "pdf" and target in PDF_UTILITY_FORMATS:
        return {"engine": "pymupdf-pdf", "operation": "pdf_utility", "source": source, "target": target}
    if source in NORMALIZED_IMAGE_FORMATS | PDF_FORMATS and target in OCR_TARGET_FORMATS:
        return {"engine": "tesseract", "operation": "ocr", "source": source, "target": target}
    if source in NORMALIZED_IMAGE_FORMATS and target == "pdf":
        return {"engine": "pillow", "operation": "image_to_pdf", "source": source, "target": target}
    if source in NORMALIZED_IMAGE_FORMATS and target in NORMALIZED_IMAGE_FORMATS:
        return {"engine": "pillow", "operation": "image_to_image", "source": source, "target": target}
    if source in NORMALIZED_TEXT_FORMATS and target in NORMALIZED_TEXT_FORMATS | PDF_FORMATS:
        return {"engine": "text", "operation": "document_to_document", "source": source, "target": target}
    return {"engine": "unsupported", "operation": "unsupported", "source": source, "target": target}
