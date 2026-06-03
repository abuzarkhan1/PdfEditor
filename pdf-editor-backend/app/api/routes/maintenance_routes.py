from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.dependencies import get_cleanup_service, get_current_user
from app.core.exceptions import AppError
from app.models.user import User
from app.services.cleanup_service import CleanupService

router = APIRouter(prefix="/maintenance", tags=["maintenance"])


@router.post("/cleanup-expired")
def cleanup_expired_documents(
    service: CleanupService = Depends(get_cleanup_service),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise AppError("ADMIN_REQUIRED", "This maintenance action requires an admin account.", "permission_error", 403)
    return service.cleanup_all_expired()
