from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from sqlalchemy.orm import Session

from app.config import Settings
from app.core.exceptions import NotFoundError
from app.core.security import create_file_token
from app.core.storage import LocalStorage
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.repositories.page_repository import PageRepository
from app.utils.serializers import page_to_dict


class PageService:
    def __init__(self, storage: LocalStorage, settings: Settings, db: Session) -> None:
        self.storage = storage
        self.settings = settings
        self.documents = DocumentRepository(db)
        self.pages = PageRepository(db)

    def list_pages(self, document_id: str, user: User) -> List[Dict]:
        self._document_for_user(document_id, user)
        return [self._with_signed_asset_urls(page_to_dict(page), document_id, page.page_number, user) for page in self.pages.list_for_document(document_id)]

    def get_page(self, document_id: str, page_number: int, user: User) -> Dict:
        self._document_for_user(document_id, user)
        page = self.pages.get_by_number(document_id, page_number)
        if not page:
            raise NotFoundError("The requested page could not be found.")
        return self._with_signed_asset_urls(page_to_dict(page), document_id, page_number, user)

    def get_render_path(self, document_id: str, page_number: int, user: User) -> Path:
        self._document_for_user(document_id, user)
        return self._existing(self.storage.render_path(document_id, page_number))

    def get_thumbnail_path(self, document_id: str, page_number: int, user: User) -> Path:
        self._document_for_user(document_id, user)
        return self._existing(self.storage.thumbnail_path(document_id, page_number))

    def get_structure(self, document_id: str, page_number: int, user: User) -> Dict:
        return self.get_page(document_id, page_number, user)

    @staticmethod
    def _existing(path: Path) -> Path:
        if not path.exists():
            raise NotFoundError("The requested page image could not be found.")
        return path

    def _document_for_user(self, document_id: str, user: User):
        document = self.documents.get_for_user(document_id, user.id)
        if not document:
            raise NotFoundError("The requested document could not be found.")
        return document

    def _with_signed_asset_urls(self, page: Dict, document_id: str, page_number: int, user: User) -> Dict:
        render_resource = f"documents/{document_id}/pages/{page_number}/render"
        thumbnail_resource = f"documents/{document_id}/pages/{page_number}/thumbnail"
        render_token = create_file_token(user.id, render_resource, self.settings.jwt_secret_key, self.settings.signed_url_expire_seconds)
        thumbnail_token = create_file_token(
            user.id,
            thumbnail_resource,
            self.settings.jwt_secret_key,
            self.settings.signed_url_expire_seconds,
        )
        page["render_url"] = f"/api/documents/{document_id}/pages/{page_number}/render?file_token={render_token}"
        page["thumbnail_url"] = f"/api/documents/{document_id}/pages/{page_number}/thumbnail?file_token={thumbnail_token}"
        return page
