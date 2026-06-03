from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.main import create_app
from app.pdf_engine.ocr_processor import OcrProcessor


def _make_scanned_pdf(path: Path) -> None:
    image_path = path.with_suffix(".png")
    image = Image.new("RGB", (320, 220), "white")
    draw = ImageDraw.Draw(image)
    draw.text((72, 80), "Invoice 5000", fill="black")
    image.save(image_path)

    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_image(page.rect, filename=image_path)
    document.save(path)
    document.close()


def _ocr_tsv() -> str:
    return "\n".join(
        [
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
            "5\t1\t1\t1\t1\t1\t144\t160\t88\t32\t92\tInvoice",
            "5\t1\t1\t1\t1\t2\t248\t160\t72\t32\t91\t5000",
        ]
    )


def _mock_ocr(monkeypatch):
    monkeypatch.setattr(OcrProcessor, "available", lambda self: True)
    monkeypatch.setattr(OcrProcessor, "run_tesseract", lambda self, image_path: _ocr_tsv())


def test_scanned_pdf_ocr_edit_and_export_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'ocr.db'}")
    _mock_ocr(monkeypatch)
    client = TestClient(create_app())
    pdf_path = tmp_path / "scanned.pdf"
    _make_scanned_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("scanned.pdf", pdf_file, "application/pdf")},
        )
    assert upload.status_code == 200
    assert upload.json()["is_scanned"] is True
    document_id = upload.json()["id"]

    ocr = client.post(f"/api/ocr/{document_id}/run", json={"force": False})
    assert ocr.status_code == 200
    assert ocr.json()["status"] == "completed"
    assert ocr.json()["result_json"]["word_count"] == 2

    status = client.get(f"/api/documents/{document_id}/status")
    assert status.status_code == 200
    assert status.json()["ocr_status"] == "ready"
    assert status.json()["ocr_confidence"] > 0.9

    pages = client.get(f"/api/documents/{document_id}/pages")
    assert pages.status_code == 200
    first_page = pages.json()["pages"][0]
    assert first_page["ocr"]["word_count"] == 2
    span = first_page["spans"][0]
    assert span["source"] == "ocr"

    x = (span["bbox"][0] + span["bbox"][2]) / 2
    y = (span["bbox"][1] + span["bbox"][3]) / 2
    hit = client.post(
        "/api/editor/hit-test",
        json={"document_id": document_id, "page_number": 1, "x": x, "y": y},
    )
    assert hit.status_code == 200
    assert hit.json()["selected"] is True
    assert hit.json()["source"] == "ocr"

    replace = client.post(
        "/api/editor/replace-text",
        json={
            "document_id": document_id,
            "page_number": 1,
            "span_id": hit.json()["span_id"],
            "replacement_text": "Receipt",
        },
    )
    assert replace.status_code == 200
    assert replace.json()["strategy"] == "ocr_image_reconstruction"

    export = client.post(f"/api/export/{document_id}")
    assert export.status_code == 200
    download = client.get(export.json()["download_url"])
    assert download.status_code == 200

    exported_path = tmp_path / "ocr-export.pdf"
    exported_path.write_bytes(download.content)
    with fitz.open(exported_path) as exported:
        assert "Receipt" in exported[0].get_text()


def test_queued_ocr_job_can_be_run_later(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'queued-ocr.db'}")
    monkeypatch.setenv("RUN_JOBS_INLINE", "false")
    monkeypatch.setenv("ENQUEUE_JOBS", "false")
    _mock_ocr(monkeypatch)
    client = TestClient(create_app())
    pdf_path = tmp_path / "queued-scanned.pdf"
    _make_scanned_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("queued-scanned.pdf", pdf_file, "application/pdf")},
        )
    assert upload.status_code == 200
    document_id = upload.json()["id"]
    queued_status = client.get(f"/api/documents/{document_id}/status")
    assert queued_status.status_code == 200
    analysis_job_id = queued_status.json()["analysis_job_id"]

    analysis = client.post(f"/api/jobs/{analysis_job_id}/run")
    assert analysis.status_code == 200
    assert analysis.json()["status"] == "completed"

    pending = client.post(f"/api/ocr/{document_id}/run", json={"force": False})
    assert pending.status_code == 200
    assert pending.json()["job_type"] == "ocr"
    assert pending.json()["status"] == "pending"

    run = client.post(f"/api/jobs/{pending.json()['id']}/run")
    assert run.status_code == 200
    assert run.json()["status"] == "completed"
    assert run.json()["result_json"]["word_count"] == 2
