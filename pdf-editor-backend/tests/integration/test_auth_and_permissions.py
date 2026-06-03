from pathlib import Path
from urllib.parse import urlparse

import fitz
from fastapi.testclient import TestClient

from app.main import create_app


def _make_pdf(path: Path) -> None:
    document = fitz.open()
    page = document.new_page(width=320, height=220)
    page.insert_text((72, 92), "Private Contract", fontsize=12, fontname="helv", color=(0, 0, 0))
    document.save(path)
    document.close()


def _register(client: TestClient, email: str):
    response = client.post(
        "/api/auth/register",
        json={"name": email.split("@")[0], "email": email, "password": "password-123"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_auth_document_isolation_and_asset_token(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_STORAGE_DIR", str(tmp_path / "storage"))
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    client = TestClient(create_app())
    pdf_path = tmp_path / "private.pdf"
    _make_pdf(pdf_path)

    alice_token = _register(client, "alice@example.com")
    bob_token = _register(client, "bob@example.com")

    with pdf_path.open("rb") as pdf_file:
        upload = client.post(
            "/api/documents/upload",
            headers={"Authorization": f"Bearer {alice_token}"},
            files={"file": ("private.pdf", pdf_file, "application/pdf")},
        )

    assert upload.status_code == 200
    document_id = upload.json()["id"]

    alice_documents = client.get("/api/documents", headers={"Authorization": f"Bearer {alice_token}"})
    bob_documents = client.get("/api/documents", headers={"Authorization": f"Bearer {bob_token}"})

    assert len(alice_documents.json()["documents"]) == 1
    assert bob_documents.json()["documents"] == []

    blocked = client.get(f"/api/documents/{document_id}", headers={"Authorization": f"Bearer {bob_token}"})
    assert blocked.status_code == 404

    render = client.get(f"/api/documents/{document_id}/pages/1/render?access_token={alice_token}")
    assert render.status_code == 200
    assert render.headers["content-type"] == "image/png"

    pages = client.get(
        f"/api/documents/{document_id}/pages",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert pages.status_code == 200
    render_url = pages.json()["pages"][0]["render_url"]
    assert "file_token=" in render_url

    signed_render = client.get(render_url)
    assert signed_render.status_code == 200
    assert signed_render.headers["content-type"] == "image/png"

    tampered_asset = render_url.replace("/render?", "/thumbnail?")
    assert urlparse(tampered_asset).path.endswith("/thumbnail")
    tampered = client.get(tampered_asset)
    assert tampered.status_code == 401
