"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.client import close_http_client
from app.api.routes import router as api_router
from app.config import get_settings
from app.db.database import init_db
from app.utils.errors import AppError


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database schema on startup and clean up HTTP connections on shutdown."""
    init_db()
    try:
        yield
    finally:
        close_http_client()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )

    @app.get("/api/health", tags=["Health"])
    def healthcheck() -> dict:
        """Report service readiness and configuration status."""
        return {
            "status": "ok",
            "app": settings.app_name,
            "version": settings.app_version,
            "ai_configured": bool(settings.openrouter_api_key.strip()),
            "primary_model": settings.openrouter_primary_model,
            "fallback_model": settings.openrouter_fallback_model,
            "max_upload_mb": settings.effective_max_upload_mb,
            "database_backend": settings.database_backend,
        }

    app.include_router(api_router)
    return app


app = create_app()
