from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import get_storage
from app.config import get_settings
from app.core.storage import LocalStorage
from app.db.session import get_db

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health():
    settings = get_settings()
    return {"status": "ok", "app": settings.app_name, "environment": settings.app_env}


@router.get("/db")
def health_db(db: Session = Depends(get_db)):
    db.execute(text("select 1"))
    return {"status": "ok", "mode": "sqlalchemy"}


@router.get("/redis")
def health_redis():
    return {"status": "ok", "mode": "inline-mvp"}


@router.get("/storage")
def health_storage(storage: LocalStorage = Depends(get_storage)):
    return storage.health()
