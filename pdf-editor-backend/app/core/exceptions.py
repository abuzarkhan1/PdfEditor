from __future__ import annotations

from fastapi import status


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        category: str,
        http_status: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        self.code = code
        self.message = message
        self.category = category
        self.http_status = http_status
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, message: str = "The requested item was not found.") -> None:
        super().__init__("NOT_FOUND", message, "permission_error", status.HTTP_404_NOT_FOUND)


class FileValidationError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message, "upload_error", status.HTTP_400_BAD_REQUEST)

