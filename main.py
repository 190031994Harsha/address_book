"""
main.py — application entry point.

This file wires everything together: logging, database setup,
API routes, and the static UI. Keep it thin — actual logic lives
in the app/ package.
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1 import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.session import Base, engine

# Set up logging first so we capture everything from startup onward.
configure_logging()
logger = logging.getLogger(__name__)

UI_DIR = Path(__file__).parent / "ui"


def create_app() -> FastAPI:
    logger.info("Starting %s (env=%s)", settings.APP_TITLE, settings.APP_ENV)

    # Create database tables if they don't exist yet.
    # A real production app would use Alembic migrations instead.
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ready")

    app = FastAPI(
        title=settings.APP_TITLE,
        description=settings.APP_DESCRIPTION,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Register all /api/v1/... routes
    app.include_router(api_router)

    # Serve the UI at /ui (static HTML + JS, no framework needed)
    if UI_DIR.exists():
        app.mount("/ui", StaticFiles(directory=str(UI_DIR), html=True), name="ui")

    @app.get("/", include_in_schema=False)
    def root():
        """Redirect root to the UI."""
        return FileResponse(str(UI_DIR / "index.html"))

    @app.get("/health", tags=["Health"], summary="Health check")
    def health_check() -> JSONResponse:
        return JSONResponse({"status": "ok", "version": settings.APP_VERSION})

    logger.info("Application ready — http://localhost:8000")
    return app


app = create_app()
