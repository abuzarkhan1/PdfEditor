import base64
from io import BytesIO
from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image

from app.main import create_app


def _make_pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_text((72, 92), "Invoice 5000", fontsize=12, fontname="helv", color=(0, 0, 0))
    document.save(path)
    document.close()


def _png_data_url() -> str:
    buffer = BytesIO()
    Image.new("RGB", (4, 4), (220, 38, 38)).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def test_upload_hit_replace_export_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    client = TestClient(create_app())
    pdf_path = tmp_path / "simple.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("simple.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]

    status = client.get(f"/api/documents/{document_id}/status")
    assert status.status_code == 200
    assert status.json()["analysis_progress"] == 1

    jobs = client.get("/api/jobs")
    assert jobs.status_code == 200
    assert jobs.json()["jobs"][0]["job_type"] == "analysis"

    pages = client.get(f"/api/documents/{document_id}/pages")
    assert pages.status_code == 200
    first_page = pages.json()["pages"][0]
    span = first_page["spans"][0]
    x = (span["bbox"][0] + span["bbox"][2]) / 2
    y = (span["bbox"][1] + span["bbox"][3]) / 2

    hit = client.post(
        "/api/editor/hit-test",
        json={"document_id": document_id, "page_number": 1, "x": x, "y": y},
    )
    assert hit.status_code == 200
    assert hit.json()["selected"] is True

    replace = client.post(
        "/api/editor/replace-text",
        json={
            "document_id": document_id,
            "page_number": 1,
            "span_id": hit.json()["span_id"],
            "replacement_text": "Invoice 7500",
        },
    )
    assert replace.status_code == 200
    assert replace.json()["status"] == "active"

    update = client.put(
        f"/api/editor/operations/{replace.json()['id']}",
        json={"replacement_text": "Invoice 9000"},
    )
    assert update.status_code == 200
    assert update.json()["replacement"]["text"] == "Invoice 9000"

    quality = client.post(f"/api/export/{document_id}/preview-quality")
    assert quality.status_code == 200
    assert quality.json()["score"] > 0

    export = client.post(f"/api/export/{document_id}")
    assert export.status_code == 200
    assert export.json()["status"] == "completed"

    download = client.get(export.json()["download_url"])
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF-")

    exported_path = tmp_path / "exported.pdf"
    exported_path.write_bytes(download.content)
    with fitz.open(exported_path) as exported:
        exported_text = exported[0].get_text()
    assert "Invoice 9000" in exported_text
    assert "Invoice 5000" not in exported_text


def test_analysis_and_hit_test_selection_modes(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    client = TestClient(create_app())
    pdf_path = tmp_path / "selection.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("selection.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]

    pages = client.get(f"/api/documents/{document_id}/pages")
    assert pages.status_code == 200
    first_page = pages.json()["pages"][0]
    assert first_page["analysis"]["word_count"] >= 2
    assert first_page["analysis"]["char_count"] >= len("Invoice5000")
    assert first_page["words"]
    assert first_page["chars"]

    amount_word = next(word for word in first_page["words"] if word["text"] == "5000")
    x = (amount_word["bbox"][0] + amount_word["bbox"][2]) / 2
    y = (amount_word["bbox"][1] + amount_word["bbox"][3]) / 2

    word_hit = client.post(
        "/api/editor/hit-test",
        json={"document_id": document_id, "page_number": 1, "x": x, "y": y, "selection_mode": "word"},
    )
    assert word_hit.status_code == 200
    assert word_hit.json()["selection_type"] == "word"
    assert word_hit.json()["text"] == "5000"

    line_hit = client.post(
        "/api/editor/hit-test",
        json={"document_id": document_id, "page_number": 1, "x": x, "y": y, "selection_mode": "line"},
    )
    assert line_hit.status_code == 200
    assert line_hit.json()["selection_type"] == "line"
    assert line_hit.json()["text"] == "Invoice 5000"

    block_hit = client.post(
        "/api/editor/hit-test",
        json={"document_id": document_id, "page_number": 1, "x": x, "y": y, "selection_mode": "block"},
    )
    assert block_hit.status_code == 200
    assert block_hit.json()["selection_type"] == "block"
    assert "Invoice 5000" in block_hit.json()["text"]


def test_text_operation_endpoints_and_add_text_export(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    client = TestClient(create_app())
    pdf_path = tmp_path / "simple.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("simple.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]

    pages = client.get(f"/api/documents/{document_id}/pages")
    assert pages.status_code == 200
    span = pages.json()["pages"][0]["spans"][0]

    add = client.post(
        "/api/editor/add-text",
        json={
            "document_id": document_id,
            "page_number": 1,
            "x": 72,
            "y": 130,
            "text": "Approved",
            "font_size": 12,
            "color": "#166534",
        },
    )
    assert add.status_code == 200
    assert add.json()["operation_type"] == "add_text"

    update_add = client.put(
        f"/api/editor/operations/{add.json()['id']}",
        json={"replacement_text": "Approved 2026", "font_size": 14, "color": "#15803d"},
    )
    assert update_add.status_code == 200
    assert update_add.json()["replacement"]["text"] == "Approved 2026"
    assert update_add.json()["replacement"]["font_size"] == 14

    delete = client.post(
        "/api/editor/delete-text",
        json={"document_id": document_id, "page_number": 1, "span_id": span["id"]},
    )
    assert delete.status_code == 200
    assert delete.json()["operation_type"] == "delete_text"

    move = client.post(
        "/api/editor/move-text",
        json={"document_id": document_id, "page_number": 1, "span_id": span["id"], "x": 90, "y": 150},
    )
    assert move.status_code == 200
    assert move.json()["operation_type"] == "move_text"
    assert move.json()["replacement"]["bbox"][0] == 90

    style = client.post(
        "/api/editor/update-style",
        json={"document_id": document_id, "page_number": 1, "span_id": span["id"], "font_size": 16, "color": "#b91c1c"},
    )
    assert style.status_code == 200
    assert style.json()["operation_type"] == "change_style"
    assert style.json()["replacement"]["color"] == "#b91c1c"

    operations = client.get(f"/api/editor/operations/{document_id}")
    assert operations.status_code == 200
    assert [operation["operation_type"] for operation in operations.json()["operations"]] == [
        "add_text",
        "delete_text",
        "move_text",
        "change_style",
    ]

    quality = client.post(f"/api/export/{document_id}/preview-quality")
    assert quality.status_code == 200
    assert quality.json()["score"] > 0

    export = client.post(f"/api/export/{document_id}")
    assert export.status_code == 200
    assert export.json()["status"] == "completed"

    download = client.get(export.json()["download_url"])
    assert download.status_code == 200
    exported_path = tmp_path / "operations-exported.pdf"
    exported_path.write_bytes(download.content)
    with fitz.open(exported_path) as exported:
        exported_text = exported[0].get_text()
    assert "Approved 2026" in exported_text


def test_highlight_and_redact_export_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    client = TestClient(create_app())
    pdf_path = tmp_path / "redact.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("redact.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]

    pages = client.get(f"/api/documents/{document_id}/pages")
    assert pages.status_code == 200
    span = pages.json()["pages"][0]["spans"][0]

    highlight = client.post(
        "/api/editor/highlight",
        json={
            "document_id": document_id,
            "page_number": 1,
            "span_id": span["id"],
            "color": "#fde047",
            "opacity": 0.4,
        },
    )
    assert highlight.status_code == 200
    assert highlight.json()["operation_type"] == "highlight"
    assert highlight.json()["replacement"]["opacity"] == 0.4

    redact = client.post(
        "/api/editor/redact",
        json={
            "document_id": document_id,
            "page_number": 1,
            "span_id": span["id"],
        },
    )
    assert redact.status_code == 200
    assert redact.json()["operation_type"] == "redact"
    assert redact.json()["strategy"] == "pdf_native_redaction"

    quality = client.post(f"/api/export/{document_id}/preview-quality")
    assert quality.status_code == 200
    assert "Redacted text will be permanently removed from the exported PDF." in quality.json()["warnings"]

    export = client.post(f"/api/export/{document_id}")
    assert export.status_code == 200
    download = client.get(export.json()["download_url"])
    assert download.status_code == 200

    exported_path = tmp_path / "redacted-exported.pdf"
    exported_path.write_bytes(download.content)
    with fitz.open(exported_path) as exported:
        exported_text = exported[0].get_text()
    assert "Invoice 5000" not in exported_text


def test_image_and_signature_export_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    client = TestClient(create_app())
    pdf_path = tmp_path / "image-signature.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("image-signature.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]
    png_data_url = _png_data_url()

    image = client.post(
        "/api/editor/add-image",
        json={
            "document_id": document_id,
            "page_number": 1,
            "x": 190,
            "y": 120,
            "width": 24,
            "height": 24,
            "data_url": png_data_url,
            "file_name": "stamp.png",
        },
    )
    assert image.status_code == 200
    assert image.json()["operation_type"] == "add_image"
    assert image.json()["replacement"]["asset_url"].startswith("/api/editor/assets/")

    asset = client.get(image.json()["replacement"]["asset_url"])
    assert asset.status_code == 200
    assert asset.content.startswith(b"\x89PNG")

    signature = client.post(
        "/api/editor/add-signature",
        json={
            "document_id": document_id,
            "page_number": 1,
            "x": 72,
            "y": 162,
            "text": "A. Example",
            "font_size": 18,
            "color": "#111111",
        },
    )
    assert signature.status_code == 200
    assert signature.json()["operation_type"] == "signature"

    export = client.post(f"/api/export/{document_id}")
    assert export.status_code == 200
    download = client.get(export.json()["download_url"])
    assert download.status_code == 200

    exported_path = tmp_path / "image-signature-exported.pdf"
    exported_path.write_bytes(download.content)
    with fitz.open(exported_path) as exported:
        page = exported[0]
        exported_text = page.get_text()
        images = page.get_images()
    assert "A. Example" in exported_text
    assert images
