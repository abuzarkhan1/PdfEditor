from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, time, timezone
from typing import Dict
from uuid import uuid4

from sqlalchemy.orm import Session

from app.config import Settings
from app.core.exceptions import AppError, FileValidationError
from app.models.converter import SubscriptionLimit, UsageRecord
from app.models.user import User
from app.repositories.converter_repository import ConverterRepository


@dataclass(frozen=True)
class PlanLimit:
    plan: str
    max_file_size_mb: int
    max_batch_files: int
    daily_uploads: int
    daily_conversions: int
    daily_ocr_pages: int
    retention_hours: int
    default_dpi: int

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


class ConverterLimitService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.settings = settings
        self.repository = ConverterRepository(db)

    def plan_for_user(self, user: User) -> str:
        if user.role == "admin":
            return "admin"
        if user.id == "local-user":
            return "guest"
        return "free"

    def limits_for_user(self, user: User) -> PlanLimit:
        return self.limit_for_plan(self.plan_for_user(user))

    def limit_for_plan(self, plan: str) -> PlanLimit:
        stored = self.repository.get_limit_for_plan(plan)
        if stored:
            return PlanLimit(
                plan=stored.plan,
                max_file_size_mb=stored.max_file_size_mb,
                max_batch_files=stored.max_batch_files,
                daily_uploads=stored.daily_uploads,
                daily_conversions=stored.daily_conversions,
                daily_ocr_pages=stored.daily_ocr_pages,
                retention_hours=stored.retention_hours,
                default_dpi=self.settings.converter_default_dpi,
            )
        return self._default_limit(plan)

    def limits_payload(self) -> Dict[str, Dict]:
        return {
            plan: asdict(self.limit_for_plan(plan))
            for plan in ("guest", "free", "admin")
        }

    def list_limits(self) -> list[Dict]:
        stored = {limit.plan: limit for limit in self.repository.list_limits()}
        payload = []
        for plan in ("guest", "free", "admin"):
            limit = stored.get(plan)
            if limit:
                payload.append(
                    {
                        "plan": limit.plan,
                        "max_file_size_mb": limit.max_file_size_mb,
                        "max_batch_files": limit.max_batch_files,
                        "daily_uploads": limit.daily_uploads,
                        "daily_conversions": limit.daily_conversions,
                        "daily_ocr_pages": limit.daily_ocr_pages,
                        "retention_hours": limit.retention_hours,
                    }
                )
            else:
                data = asdict(self._default_limit(plan))
                data.pop("default_dpi", None)
                payload.append(data)
        return payload

    def upsert_limit(self, plan: str, payload: Dict) -> Dict:
        now = datetime.now(timezone.utc)
        current = self.repository.get_limit_for_plan(plan)
        default = self._default_limit(plan)
        fields = {
            "max_file_size_mb": int(payload.get("max_file_size_mb", getattr(current, "max_file_size_mb", default.max_file_size_mb))),
            "max_batch_files": int(payload.get("max_batch_files", getattr(current, "max_batch_files", default.max_batch_files))),
            "daily_uploads": int(payload.get("daily_uploads", getattr(current, "daily_uploads", default.daily_uploads))),
            "daily_conversions": int(payload.get("daily_conversions", getattr(current, "daily_conversions", default.daily_conversions))),
            "daily_ocr_pages": int(payload.get("daily_ocr_pages", getattr(current, "daily_ocr_pages", default.daily_ocr_pages))),
            "retention_hours": int(payload.get("retention_hours", getattr(current, "retention_hours", default.retention_hours))),
        }
        if min(fields.values()) <= 0:
            raise AppError("INVALID_LIMITS", "Plan limits must be positive numbers.", "validation_error", 400)

        if current:
            for key, value in fields.items():
                setattr(current, key, value)
            current.updated_at = now
            saved = self.repository.upsert_limit(current)
        else:
            saved = self.repository.upsert_limit(
                SubscriptionLimit(
                    id=str(uuid4()),
                    plan=plan,
                    created_at=now,
                    updated_at=now,
                    **fields,
                )
            )
        return {
            "plan": saved.plan,
            "max_file_size_mb": saved.max_file_size_mb,
            "max_batch_files": saved.max_batch_files,
            "daily_uploads": saved.daily_uploads,
            "daily_conversions": saved.daily_conversions,
            "daily_ocr_pages": saved.daily_ocr_pages,
            "retention_hours": saved.retention_hours,
        }

    def enforce_upload(self, user: User, file_count: int, size_bytes: int) -> PlanLimit:
        limits = self.limits_for_user(user)
        if file_count > limits.max_batch_files:
            raise FileValidationError("BATCH_LIMIT_EXCEEDED", "This batch has too many files for your current plan.")
        if size_bytes > limits.max_file_size_bytes:
            raise FileValidationError("FILE_TOO_LARGE", "This file is larger than your current plan allows.")
        self._enforce_daily(user, "converter_upload", file_count, limits.daily_uploads, "UPLOAD_LIMIT_EXCEEDED")
        return limits

    def enforce_conversion(self, user: User, job_count: int) -> PlanLimit:
        limits = self.limits_for_user(user)
        if job_count > limits.max_batch_files:
            raise FileValidationError("BATCH_LIMIT_EXCEEDED", "This batch has too many files for your current plan.")
        self._enforce_daily(user, "converter_conversion", job_count, limits.daily_conversions, "CONVERSION_LIMIT_EXCEEDED")
        return limits

    def enforce_ocr_pages(self, user: User, page_count: int) -> PlanLimit:
        limits = self.limits_for_user(user)
        self._enforce_daily(user, "converter_ocr_page", page_count, limits.daily_ocr_pages, "OCR_LIMIT_EXCEEDED")
        return limits

    def record_usage(self, user: User, action: str, quantity: int = 1, metadata: Dict | None = None) -> None:
        self.repository.add_usage(
            UsageRecord(
                id=str(uuid4()),
                user_id=user.id,
                plan=self.plan_for_user(user),
                action=action,
                quantity=max(int(quantity), 1),
                metadata_json=metadata or {},
                created_at=datetime.now(timezone.utc),
            )
        )

    def _enforce_daily(self, user: User, action: str, quantity: int, limit: int, code: str) -> None:
        if user.role == "admin":
            return
        used = self.repository.usage_count_since(user.id, action, self._start_of_day())
        if used + quantity > limit:
            raise AppError(code, "This action exceeds your current plan's daily converter limit.", "permission_error", 429)

    def _default_limit(self, plan: str) -> PlanLimit:
        if plan == "guest":
            return PlanLimit(
                plan="guest",
                max_file_size_mb=self.settings.max_file_size_mb,
                max_batch_files=self.settings.converter_max_batch_files,
                daily_uploads=self.settings.converter_guest_daily_uploads,
                daily_conversions=self.settings.converter_guest_daily_conversions,
                daily_ocr_pages=self.settings.converter_guest_daily_ocr_pages,
                retention_hours=self.settings.auto_delete_hours,
                default_dpi=self.settings.converter_default_dpi,
            )
        if plan == "admin":
            multiplier = 100
            return PlanLimit(
                plan="admin",
                max_file_size_mb=self.settings.max_file_size_mb * 4,
                max_batch_files=self.settings.converter_max_batch_files * 10,
                daily_uploads=self.settings.converter_daily_uploads * multiplier,
                daily_conversions=self.settings.converter_daily_conversions * multiplier,
                daily_ocr_pages=self.settings.converter_daily_ocr_pages * multiplier,
                retention_hours=max(self.settings.auto_delete_hours, 168),
                default_dpi=self.settings.converter_default_dpi,
            )
        return PlanLimit(
            plan="free",
            max_file_size_mb=self.settings.max_file_size_mb,
            max_batch_files=self.settings.converter_max_batch_files,
            daily_uploads=self.settings.converter_daily_uploads,
            daily_conversions=self.settings.converter_daily_conversions,
            daily_ocr_pages=self.settings.converter_daily_ocr_pages,
            retention_hours=self.settings.auto_delete_hours,
            default_dpi=self.settings.converter_default_dpi,
        )

    @staticmethod
    def _start_of_day() -> datetime:
        now = datetime.now(timezone.utc)
        return datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
