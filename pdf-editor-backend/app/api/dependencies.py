from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.exceptions import AppError
from app.core.security import decode_access_token, decode_file_token
from app.core.storage import LocalStorage, create_storage
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService
from app.services.cleanup_service import CleanupService
from app.services.converter_service import ConverterService
from app.services.document_service import DocumentService
from app.services.editor_service import EditorService
from app.services.export_service import ExportService
from app.services.job_service import JobService
from app.services.ocr_service import OcrService
from app.services.page_service import PageService


def get_storage() -> LocalStorage:
    settings = get_settings()
    return create_storage(settings)


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db, get_settings())


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    access_token: Optional[str] = Query(default=None),
    file_token: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> User:
    auth_service = AuthService(db, get_settings())
    if not authorization and not access_token and not file_token:
        return auth_service.ensure_local_user()

    if file_token:
        payload = decode_file_token(file_token, get_settings().jwt_secret_key)
        user = UserRepository(db).get(payload["sub"])
        if not user:
            raise AppError("INVALID_TOKEN", "Please sign in again.", "permission_error", 401)
        return user

    if access_token:
        token = access_token
    else:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise AppError("INVALID_AUTH_HEADER", "Please sign in again.", "permission_error", 401)

    payload = decode_access_token(token, get_settings().jwt_secret_key)
    user = UserRepository(db).get(payload["sub"])
    if not user:
        raise AppError("INVALID_TOKEN", "Please sign in again.", "permission_error", 401)
    return user


def get_document_service(db: Session = Depends(get_db)) -> DocumentService:
    return DocumentService(get_storage(), get_settings(), db)


def get_page_service(db: Session = Depends(get_db)) -> PageService:
    return PageService(get_storage(), get_settings(), db)


def get_editor_service(db: Session = Depends(get_db)) -> EditorService:
    return EditorService(get_storage(), db)


def get_export_service(db: Session = Depends(get_db)) -> ExportService:
    return ExportService(get_storage(), db)


def get_job_service(db: Session = Depends(get_db)) -> JobService:
    return JobService(db)


def get_ocr_service(db: Session = Depends(get_db)) -> OcrService:
    return OcrService(get_storage(), get_settings(), db)


def get_cleanup_service(db: Session = Depends(get_db)) -> CleanupService:
    return CleanupService(get_storage(), db)


def get_converter_service(db: Session = Depends(get_db)) -> ConverterService:
    return ConverterService(get_storage(), get_settings(), db)
