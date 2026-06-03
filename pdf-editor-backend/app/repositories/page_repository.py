from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.page import Page


class PageRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def replace_document_pages(self, document_id: str, pages: List[Page]) -> None:
        self.db.query(Page).filter(Page.document_id == document_id).delete()
        self.db.add_all(pages)
        self.db.commit()

    def list_for_document(self, document_id: str) -> List[Page]:
        return self.db.query(Page).filter(Page.document_id == document_id).order_by(Page.page_number.asc()).all()

    def get_by_number(self, document_id: str, page_number: int) -> Optional[Page]:
        return (
            self.db.query(Page)
            .filter(Page.document_id == document_id, Page.page_number == page_number)
            .one_or_none()
        )

    def update(self, page: Page, **fields) -> Page:
        for key, value in fields.items():
            setattr(page, key, value)
        self.db.add(page)
        self.db.commit()
        self.db.refresh(page)
        return page
