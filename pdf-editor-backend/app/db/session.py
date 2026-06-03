from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.db.base import Base

_engine: Engine | None = None
_engine_url: str | None = None
_session_local: sessionmaker | None = None


def get_engine() -> Engine:
    global _engine, _engine_url, _session_local
    settings = get_settings()
    if _engine is not None and _engine_url == settings.database_url:
        return _engine

    connect_args = {}
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        settings.storage_dir.mkdir(parents=True, exist_ok=True)

    _engine = create_engine(settings.database_url, connect_args=connect_args, pool_pre_ping=True)
    _engine_url = settings.database_url
    _session_local = sessionmaker(autocommit=False, autoflush=False, bind=_engine)
    return _engine


def get_session_local() -> sessionmaker:
    get_engine()
    assert _session_local is not None
    return _session_local


def init_db() -> None:
    from app.models.audit_log import AuditLog  # noqa: F401
    from app.models.converter import (  # noqa: F401
        ConvertedFile,
        ConversionBatch,
        ConversionJob,
        ConversionPreview,
        ConverterUpload,
        FileDeletionLog,
        SubscriptionLimit,
        UsageRecord,
    )
    from app.models.document import Document  # noqa: F401
    from app.models.edit_operation import EditOperation  # noqa: F401
    from app.models.export_job import ExportJob  # noqa: F401
    from app.models.font import Font  # noqa: F401
    from app.models.page import Page  # noqa: F401
    from app.models.processing_job import ProcessingJob  # noqa: F401
    from app.models.user import User  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()
