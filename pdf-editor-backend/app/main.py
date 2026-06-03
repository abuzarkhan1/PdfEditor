from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    admin_converter_routes,
    auth_routes,
    converter_routes,
    document_routes,
    editor_routes,
    export_routes,
    health_routes,
    job_routes,
    maintenance_routes,
    ocr_routes,
    page_routes,
)
from app.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.db.session import init_db


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    init_db()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_per_minute)

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.http_status,
            content={"code": exc.code, "message": exc.message, "category": exc.category},
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception):
        return JSONResponse(
            status_code=500,
            content={
                "code": "INTERNAL_ERROR",
                "message": "Something went wrong while processing this PDF.",
                "category": "storage_error",
            },
        )

    app.include_router(health_routes.router, prefix=settings.api_prefix)
    app.include_router(auth_routes.router, prefix=settings.api_prefix)
    app.include_router(document_routes.router, prefix=settings.api_prefix)
    app.include_router(page_routes.router, prefix=settings.api_prefix)
    app.include_router(editor_routes.router, prefix=settings.api_prefix)
    app.include_router(export_routes.router, prefix=settings.api_prefix)
    app.include_router(job_routes.router, prefix=settings.api_prefix)
    app.include_router(maintenance_routes.router, prefix=settings.api_prefix)
    app.include_router(ocr_routes.router, prefix=settings.api_prefix)
    app.include_router(converter_routes.router, prefix=settings.api_prefix)
    app.include_router(admin_converter_routes.router, prefix=settings.api_prefix)
    return app


app = create_app()
