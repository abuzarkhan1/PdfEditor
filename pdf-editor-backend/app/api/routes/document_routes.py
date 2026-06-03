from __future__ import annotations

from fastapi import APIRouter, Depends, File, UploadFile

from app.api.dependencies import get_current_user, get_document_service
from app.models.user import User
from app.schemas.document_schema import DocumentListRead, DocumentRead, DocumentStatusRead
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentRead)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
    current_user: User = Depends(get_current_user),
):
    return await service.upload_document(file, current_user)


@router.get("", response_model=DocumentListRead)
def list_documents(
    service: DocumentService = Depends(get_document_service),
    current_user: User = Depends(get_current_user),
):
    return {"documents": service.list_documents(current_user)}


@router.get("/{document_id}/status", response_model=DocumentStatusRead)
def get_document_status(
    document_id: str,
    service: DocumentService = Depends(get_document_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_status(document_id, current_user)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: str,
    service: DocumentService = Depends(get_document_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_document(document_id, current_user)


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    service: DocumentService = Depends(get_document_service),
    current_user: User = Depends(get_current_user),
):
    return service.delete_document(document_id, current_user)
