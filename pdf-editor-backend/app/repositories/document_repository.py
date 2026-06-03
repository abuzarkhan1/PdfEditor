from __future__ import annotations

from typing import Iterable, List, Optional

from sqlalchemy.orm import Session

from app.models.document import Document


class DocumentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, document: Document) -> Document:
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def get_for_user(self, document_id: str, user_id: str) -> Optional[Document]:
        return (
            self.db.query(Document)
            .filter(Document.id == document_id, Document.user_id == user_id, Document.status != "deleted")
            .one_or_none()
        )

    def list_for_user(self, user_id: str) -> List[Document]:
        return (
            self.db.query(Document)
            .filter(Document.user_id == user_id, Document.status != "deleted")
            .order_by(Document.created_at.desc())
            .all()
        )

    def update(self, document: Document, **fields) -> Document:
        for key, value in fields.items():
            setattr(document, key, value)
        self.db.add(document)
        self.db.commit()
        self.db.refresh(document)
        return document

    def mark_deleted(self, document: Document) -> Document:
        return self.update(document, status="deleted")

