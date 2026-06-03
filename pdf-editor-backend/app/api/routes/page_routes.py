from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse

from app.config import get_settings
from app.api.dependencies import get_current_user, get_page_service
from app.core.security import verify_file_token_resource
from app.models.user import User
from app.schemas.page_schema import PageListRead, PageRead
from app.services.page_service import PageService

router = APIRouter(prefix="/documents/{document_id}/pages", tags=["pages"])


@router.get("", response_model=PageListRead)
def list_pages(
    document_id: str,
    service: PageService = Depends(get_page_service),
    current_user: User = Depends(get_current_user),
):
    return {"pages": service.list_pages(document_id, current_user)}


@router.get("/{page_number}", response_model=PageRead)
def get_page(
    document_id: str,
    page_number: int,
    service: PageService = Depends(get_page_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_page(document_id, page_number, current_user)


@router.get("/{page_number}/thumbnail")
def get_thumbnail(
    document_id: str,
    page_number: int,
    file_token: Optional[str] = Query(default=None),
    service: PageService = Depends(get_page_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(
            file_token,
            f"documents/{document_id}/pages/{page_number}/thumbnail",
            get_settings().jwt_secret_key,
        )
    return FileResponse(service.get_thumbnail_path(document_id, page_number, current_user), media_type="image/png")


@router.get("/{page_number}/render")
def get_render(
    document_id: str,
    page_number: int,
    file_token: Optional[str] = Query(default=None),
    service: PageService = Depends(get_page_service),
    current_user: User = Depends(get_current_user),
):
    if file_token:
        verify_file_token_resource(
            file_token,
            f"documents/{document_id}/pages/{page_number}/render",
            get_settings().jwt_secret_key,
        )
    return FileResponse(service.get_render_path(document_id, page_number, current_user), media_type="image/png")


@router.get("/{page_number}/structure")
def get_structure(
    document_id: str,
    page_number: int,
    service: PageService = Depends(get_page_service),
    current_user: User = Depends(get_current_user),
):
    return service.get_structure(document_id, page_number, current_user)
