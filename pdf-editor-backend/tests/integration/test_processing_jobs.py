from pathlib import Path

import fitz
from fastapi.testclient import TestClient

from app.main import create_app


def _make_pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_text((72, 92), "Queued Analysis", fontsize=12, fontname="helv", color=(0, 0, 0))
    document.save(path)
    document.close()


def test_queued_analysis_job_can_be_run_later(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'jobs.db'}")
    monkeypatch.setenv("RUN_JOBS_INLINE", "false")
    client = TestClient(create_app())
    pdf_path = tmp_path / "queued.pdf"
    _make_pdf(pdf_path)

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            files={"file": ("queued.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]
    assert upload.json()["status"] == "uploaded"
    assert upload.json()["analysis_status"] == "pending"

    status = client.get(f"/api/documents/{document_id}/status")
    assert status.status_code == 200
    job_id = status.json()["analysis_job_id"]
    assert status.json()["analysis_progress"] == 0

    job = client.get(f"/api/jobs/{job_id}")
    assert job.status_code == 200
    assert job.json()["status"] == "pending"

    run = client.post(f"/api/jobs/{job_id}/run")
    assert run.status_code == 200
    assert run.json()["status"] == "completed"
    assert run.json()["progress"] == 1

    ready = client.get(f"/api/documents/{document_id}/status")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"
    assert ready.json()["page_count"] == 1

