"""FastAPI application for Simran AI."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.api.routes.chat import router as chat_router
from app.api.routes.health import router as health_router
from app.api.routes.settings import router as settings_router
from app.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.db.init_db import init_db
from app.db.session import create_db_engine, create_session_factory
from app.services.ai_service import AIServiceError

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings: Settings = app.state.settings
    configure_logging(settings=settings)
    engine = create_db_engine(settings)
    init_db(engine)
    app.state.engine = engine
    app.state.session_factory = create_session_factory(engine)
    logger.info("Simran API started (env=%s)", settings.app_env)
    try:
        yield
    finally:
        engine.dispose()
        logger.info("Simran API stopped")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title="Simran AI API",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = settings

    allowed_origins = [
        "http://127.0.0.1",
        "http://localhost",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
        f"http://{settings.api_host}:{settings.api_port}",
    ]
    # Deduplicate while preserving order.
    seen: set[str] = set()
    origins: list[str] = []
    for origin in allowed_origins:
        if origin not in seen:
            origins.append(origin)
            seen.add(origin)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(AIServiceError)
    async def ai_service_error_handler(_request: Request, exc: AIServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_code": exc.error_code},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Invalid request.",
                "error_code": "validation_error",
                "errors": jsonable_encoder(exc.errors()),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled API error")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error.", "error_code": "internal_error"},
        )

    app.include_router(health_router)
    app.include_router(chat_router, prefix="/api/v1")
    app.include_router(settings_router, prefix="/api/v1")

    return app


app = create_app()


def run() -> None:
    """Run the API server (development convenience)."""
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=False,
    )


if __name__ == "__main__":
    run()
