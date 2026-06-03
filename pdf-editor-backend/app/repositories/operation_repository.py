from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.edit_operation import EditOperation


class OperationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_document(self, document_id: str) -> List[EditOperation]:
        return (
            self.db.query(EditOperation)
            .filter(EditOperation.document_id == document_id, EditOperation.status != "deleted")
            .order_by(EditOperation.order_index.asc())
            .all()
        )

    def create(self, operation: EditOperation) -> EditOperation:
        self.db.add(operation)
        self.db.commit()
        self.db.refresh(operation)
        return operation

    def update(self, operation: EditOperation, **fields) -> EditOperation:
        for key, value in fields.items():
            setattr(operation, key, value)
        self.db.add(operation)
        self.db.commit()
        self.db.refresh(operation)
        return operation

    def get(self, operation_id: str) -> Optional[EditOperation]:
        return self.db.get(EditOperation, operation_id)

