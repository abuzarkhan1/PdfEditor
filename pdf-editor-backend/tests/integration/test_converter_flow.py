from __future__ import annotations

import zipfile
from pathlib import Path

import fitz
from fastapi.testclient import TestClient
from PIL import Image

from app.db.session import get_session_local
from app.main import create_app
from app.models.user import User


def _make_image(path: Path, image_format: str = "JPEG") -> None:
    image = Image.new("RGB", (80, 48), color=(220, 40, 40))
    image.save(path, image_format)


def _make_pdf(path: Path, pages: int = 2) -> None:
    document = fitz.open()
    for index in range(pages):
        page = document.new_page(width=240, height=160)
        page.insert_text((40, 72), f"Converter page {index + 1}", fontsize=12, fontname="helv")
    document.save(path)
    document.close()


def _client(tmp_path: Path, monkeypatch, *, run_inline: bool = True, auto_delete_hours: int = 24) -> TestClient:
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'converter.db'}")
    monkeypatch.setenv("RUN_JOBS_INLINE", "true" if run_inline else "false")
    monkeypatch.setenv("AUTO_DELETE_HOURS", str(auto_delete_hours))
    return TestClient(create_app())


def _upload(client: TestClient, path: Path, mime_type: str):
    with path.open("rb") as handle:
        response = client.post("/api/converter/uploads", files=[("files", (path.name, handle, mime_type))])
    assert response.status_code == 200, response.text
    return response.json()["uploads"][0]


def _upload_many(client: TestClient, files):
    handles = []
    try:
        multipart = []
        for path, mime_type in files:
            handle = path.open("rb")
            handles.append(handle)
            multipart.append(("files", (path.name, handle, mime_type)))
        response = client.post("/api/converter/uploads", files=multipart)
    finally:
        for handle in handles:
            handle.close()
    assert response.status_code == 200, response.text
    return response.json()["uploads"]


def test_converter_formats_include_phase_one_paths(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)

    response = client.get("/api/converter/formats")

    assert response.status_code == 200
    formats = {item["source"]: item for item in response.json()["formats"]}
    assert "png" in formats["jpg"]["targets"]
    assert "pdf" in formats["png"]["targets"]
    assert "png" in formats["pdf"]["targets"]
    assert "txt" in formats["pdf"]["targets"]
    assert "pdf" in formats["txt"]["targets"]
    assert "md" in formats["csv"]["targets"]
    assert "compressed_pdf" in formats["pdf"]["targets"]
    assert "searchable_pdf" in formats["pdf"]["targets"]
    assert formats["pdf"]["supports_batch"] is True
    assert formats["pdf"]["supports_ocr"] is True
    assert response.json()["limits"]["guest"]["daily_uploads"] > 0


def test_image_to_png_conversion_downloads_output(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    image_path = tmp_path / "source.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")

    create = client.post(
        "/api/converter/jobs",
        json={"upload_ids": [upload["id"]], "target_format": "png", "settings": {"quality": 88}},
    )

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "completed"
    assert job["outputs"][0]["file_name"].endswith(".png")

    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("image/png")
    assert download.content.startswith(b"\x89PNG")


def test_batch_image_conversion_creates_child_jobs_and_downloads_zip(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    first = tmp_path / "first.jpg"
    second = tmp_path / "second.jpg"
    _make_image(first, "JPEG")
    _make_image(second, "JPEG")
    uploads = _upload_many(client, [(first, "image/jpeg"), (second, "image/jpeg")])

    create = client.post(
        "/api/converter/jobs",
        json={"upload_ids": [upload["id"] for upload in uploads], "target_format": "png", "settings": {"quality": 90}},
    )

    assert create.status_code == 200, create.text
    payload = create.json()
    assert payload["job"] is None
    batch = payload["batch"]
    assert batch["status"] == "completed"
    assert batch["job_count"] == 2
    assert batch["completed_count"] == 2
    assert len(batch["jobs"]) == 2
    assert batch["zip_download_url"]

    download = client.get(batch["zip_download_url"])
    assert download.status_code == 200, download.text
    zip_path = tmp_path / "batch.zip"
    zip_path.write_bytes(download.content)
    with zipfile.ZipFile(zip_path) as archive:
        assert sorted(archive.namelist()) == ["first.png", "second.png"]


def test_batch_rejects_unsupported_mixed_target(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    image_path = tmp_path / "source.jpg"
    text_path = tmp_path / "notes.txt"
    _make_image(image_path, "JPEG")
    text_path.write_text("plain text\n", encoding="utf-8")
    uploads = _upload_many(client, [(image_path, "image/jpeg"), (text_path, "text/plain")])

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"] for upload in uploads], "target_format": "png", "settings": {}})

    assert create.status_code == 400
    assert create.json()["code"] == "UNSUPPORTED_CONVERSION"


def test_completed_job_can_download_zip_package(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    image_path = tmp_path / "source.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")
    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "png", "settings": {}})
    job = create.json()["job"]

    download = client.get(f"/api/converter/jobs/{job['id']}/download.zip")

    assert download.status_code == 200, download.text
    assert download.headers["content-type"].startswith("application/zip")
    zip_path = tmp_path / "outputs.zip"
    zip_path.write_bytes(download.content)
    with zipfile.ZipFile(zip_path) as archive:
        assert archive.namelist() == ["source.png"]


def test_image_to_pdf_conversion_downloads_pdf(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    image_path = tmp_path / "source.png"
    _make_image(image_path, "PNG")
    upload = _upload(client, image_path, "image/png")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "pdf", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "completed"
    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/pdf")
    assert download.content.startswith(b"%PDF")


def test_upload_preview_returns_image_data_url(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    image_path = tmp_path / "preview.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")

    preview = client.get(f"/api/converter/uploads/{upload['id']}/preview")

    assert preview.status_code == 200, preview.text
    payload = preview.json()
    assert payload["preview_type"] == "image"
    assert payload["data_url"].startswith("data:image/png;base64,")


def test_pdf_preview_renders_first_page(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    pdf_path = tmp_path / "preview.pdf"
    _make_pdf(pdf_path, pages=2)
    upload = _upload(client, pdf_path, "application/pdf")

    preview = client.get(f"/api/converter/previews/{upload['id']}")

    assert preview.status_code == 200, preview.text
    payload = preview.json()
    assert payload["preview_type"] == "image"
    assert payload["data_url"].startswith("data:image/png;base64,")
    assert payload["truncated"] is True


def test_pdf_to_png_multi_page_returns_zip(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    pdf_path = tmp_path / "source.pdf"
    _make_pdf(pdf_path, pages=2)
    upload = _upload(client, pdf_path, "application/pdf")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "png", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    output = job["outputs"][0]
    assert output["extension"] == "zip"
    assert "Multi-page PDF output" in job["quality_warnings"][0]

    download = client.get(output["download_url"])
    assert download.status_code == 200
    zip_path = tmp_path / "pages.zip"
    zip_path.write_bytes(download.content)
    with zipfile.ZipFile(zip_path) as archive:
        assert sorted(archive.namelist()) == ["source-page-1.png", "source-page-2.png"]


def test_pdf_to_txt_downloads_extracted_text(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    pdf_path = tmp_path / "source.pdf"
    _make_pdf(pdf_path, pages=2)
    upload = _upload(client, pdf_path, "application/pdf")

    create = client.post(
        "/api/converter/jobs",
        json={"upload_ids": [upload["id"]], "target_format": "txt", "settings": {"page_range": "2"}},
    )

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "completed"
    assert job["engine_plan_json"]["operation"] == "pdf_to_text"
    assert job["outputs"][0]["file_name"].endswith(".txt")
    assert "PDF text extraction" in job["quality_warnings"][0]

    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("text/plain")
    assert "Converter page 2" in download.text
    assert "Converter page 1" not in download.text


def test_txt_to_pdf_downloads_pdf(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    text_path = tmp_path / "notes.txt"
    text_path.write_text("Alpha line\nBeta line\n", encoding="utf-8")
    upload = _upload(client, text_path, "text/plain")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "pdf", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "completed"
    assert job["engine_plan_json"]["engine"] == "text"

    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert download.headers["content-type"].startswith("application/pdf")
    assert download.content.startswith(b"%PDF")


def test_text_preview_returns_truncated_text(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    text_path = tmp_path / "notes.txt"
    text_path.write_text("Alpha line\nBeta line\n", encoding="utf-8")
    upload = _upload(client, text_path, "text/plain")

    preview = client.get(f"/api/converter/uploads/{upload['id']}/preview")

    assert preview.status_code == 200, preview.text
    payload = preview.json()
    assert payload["preview_type"] == "text"
    assert "Alpha line" in payload["text"]
    assert payload["truncated"] is False


def test_csv_to_markdown_downloads_table(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    csv_path = tmp_path / "invoice.csv"
    csv_path.write_text("name,amount\nEditing,12\nOCR,18\n", encoding="utf-8")
    upload = _upload(client, csv_path, "text/csv")

    assert upload["metadata_json"]["row_count"] == 3
    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "md", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "completed"

    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert "| name | amount |" in download.text
    assert "| Editing | 12 |" in download.text


def test_csv_preview_returns_rows(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    csv_path = tmp_path / "invoice.csv"
    csv_path.write_text("name,amount\nEditing,12\nOCR,18\n", encoding="utf-8")
    upload = _upload(client, csv_path, "text/csv")

    preview = client.get(f"/api/converter/uploads/{upload['id']}/preview")

    assert preview.status_code == 200, preview.text
    payload = preview.json()
    assert payload["preview_type"] == "table"
    assert payload["rows"][:2] == [["name", "amount"], ["Editing", "12"]]


def test_semicolon_csv_preview_uses_detected_delimiter(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    csv_path = tmp_path / "regional.csv"
    csv_path.write_text("name;amount\nEditing;12\nOCR;18\n", encoding="utf-8")
    upload = _upload(client, csv_path, "text/csv")

    preview = client.get(f"/api/converter/uploads/{upload['id']}/preview")

    assert preview.status_code == 200, preview.text
    assert upload["metadata_json"]["delimiter"] == ";"
    assert preview.json()["rows"][:2] == [["name", "amount"], ["Editing", "12"]]


def test_malware_signature_upload_is_blocked(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    eicar = tmp_path / "eicar.txt"
    eicar.write_text("X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!", encoding="utf-8")

    with eicar.open("rb") as handle:
        response = client.post("/api/converter/uploads", files=[("files", ("eicar.txt", handle, "text/plain"))])

    assert response.status_code == 400
    assert response.json()["code"] == "MALWARE_DETECTED"


def test_pdf_compressed_pdf_conversion_downloads_pdf(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch)
    pdf_path = tmp_path / "utility.pdf"
    _make_pdf(pdf_path, pages=1)
    upload = _upload(client, pdf_path, "application/pdf")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "compressed_pdf", "settings": {"remove_metadata": True}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["engine_plan_json"]["operation"] == "pdf_utility"
    assert job["outputs"][0]["file_name"].endswith(".pdf")
    download = client.get(job["outputs"][0]["download_url"])
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")


def test_admin_limits_and_cleanup_require_admin_role(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, auto_delete_hours=0)

    blocked = client.get("/api/admin/converter/limits")
    assert blocked.status_code == 403

    session = get_session_local()()
    try:
        user = session.query(User).filter(User.id == "local-user").one()
        user.role = "admin"
        session.add(user)
        session.commit()
    finally:
        session.close()

    limits = client.get("/api/admin/converter/limits")
    assert limits.status_code == 200, limits.text
    assert {item["plan"] for item in limits.json()["limits"]} >= {"guest", "free", "admin"}

    image_path = tmp_path / "expired.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")
    cleanup = client.post("/api/admin/converter/cleanup-expired")

    assert cleanup.status_code == 200, cleanup.text
    assert cleanup.json()["converter_files"] >= 1
    deleted = client.get(f"/api/converter/uploads/{upload['id']}/preview")
    assert deleted.status_code in {404, 410}


def test_queued_conversion_job_can_be_run_later(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, run_inline=False)
    image_path = tmp_path / "queued.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "png", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "pending"

    run = client.post(f"/api/converter/jobs/{job['id']}/run")
    assert run.status_code == 200, run.text
    assert run.json()["status"] == "completed"
    assert run.json()["outputs"][0]["download_url"]


def test_queued_batch_can_be_run_later(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, run_inline=False)
    first = tmp_path / "queued-one.jpg"
    second = tmp_path / "queued-two.jpg"
    _make_image(first, "JPEG")
    _make_image(second, "JPEG")
    uploads = _upload_many(client, [(first, "image/jpeg"), (second, "image/jpeg")])

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"] for upload in uploads], "target_format": "png", "settings": {}})

    assert create.status_code == 200, create.text
    batch = create.json()["batch"]
    assert batch["status"] == "pending"
    assert len(batch["jobs"]) == 2

    run = client.post(f"/api/converter/batches/{batch['id']}/run")

    assert run.status_code == 200, run.text
    completed = run.json()
    assert completed["status"] == "completed"
    assert completed["completed_count"] == 2
    assert completed["zip_download_url"]


def test_pending_batch_can_be_canceled(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, run_inline=False)
    first = tmp_path / "cancel-one.jpg"
    second = tmp_path / "cancel-two.jpg"
    _make_image(first, "JPEG")
    _make_image(second, "JPEG")
    uploads = _upload_many(client, [(first, "image/jpeg"), (second, "image/jpeg")])
    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"] for upload in uploads], "target_format": "png", "settings": {}})
    batch = create.json()["batch"]

    cancel = client.post(f"/api/converter/batches/{batch['id']}/cancel")

    assert cancel.status_code == 200, cancel.text
    payload = cancel.json()
    assert payload["status"] == "canceled"
    assert all(job["status"] == "canceled" for job in payload["jobs"])


def test_pending_conversion_job_can_be_canceled_and_retried(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, run_inline=False)
    image_path = tmp_path / "cancel.jpg"
    _make_image(image_path, "JPEG")
    upload = _upload(client, image_path, "image/jpeg")
    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "png", "settings": {}})
    job = create.json()["job"]

    cancel = client.post(f"/api/converter/jobs/{job['id']}/cancel")

    assert cancel.status_code == 200, cancel.text
    assert cancel.json()["status"] == "canceled"

    retry = client.post(f"/api/converter/jobs/{job['id']}/retry", json={"settings": {"quality": 80}})

    assert retry.status_code == 200, retry.text
    retry_job = retry.json()["job"]
    assert retry_job["status"] == "pending"
    assert retry_job["settings_json"]["quality"] == 80


def test_queued_text_conversion_job_can_be_run_later(tmp_path, monkeypatch):
    client = _client(tmp_path, monkeypatch, run_inline=False)
    text_path = tmp_path / "queued.txt"
    text_path.write_text("Queued converter text\n", encoding="utf-8")
    upload = _upload(client, text_path, "text/plain")

    create = client.post("/api/converter/jobs", json={"upload_ids": [upload["id"]], "target_format": "md", "settings": {}})

    assert create.status_code == 200, create.text
    job = create.json()["job"]
    assert job["status"] == "pending"

    run = client.post(f"/api/converter/jobs/{job['id']}/run")
    assert run.status_code == 200, run.text
    assert run.json()["status"] == "completed"
    assert run.json()["outputs"][0]["file_name"].endswith(".md")
