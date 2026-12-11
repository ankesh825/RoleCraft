"""FastAPI application entrypoint, security middleware, and static SPA hosting."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.core.config import ROOT_DIR, Settings, get_settings
from backend.core.security import SlidingWindowRateLimiter
from backend.db.database import Database
from backend.deps import AppState
from backend.routers import (
    applications,
    auth,
    builder,
    career,
    cover_letters,
    interview,
    jd,
    portfolio,
    profile_review,
    resumes,
    studio,
)
from backend.services.ai_service import AIService


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = custom_settings or get_settings()
    db = Database(settings.database_path)
    ai_service = AIService(settings)
    rate_limiter = SlidingWindowRateLimiter()

    app = FastAPI(
        title=settings.app_name,
        version="2.0.0",
        description="AI Resume Analyzer & Career Intelligence Platform",
    )
    app.state.container = AppState(
        settings=settings,
        db=db,
        ai_service=ai_service,
        rate_limiter=rate_limiter,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(Exception)
    async def safe_unhandled_exception(request: Request, exc: Exception):
        # Never expose internal stack traces or filesystem paths to API consumers.
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected server error occurred. Please try again."},
        )

    @app.get("/api/health")
    def health_check():
        return {
            "status": "ok",
            "version": "2.0.0",
            "ai_provider": ai_service.provider_status(),
        }

    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(jd.router)
    app.include_router(studio.router)
    app.include_router(builder.router)
    app.include_router(career.router)
    app.include_router(interview.router)
    app.include_router(cover_letters.router)
    app.include_router(applications.router)
    app.include_router(profile_review.router)
    app.include_router(portfolio.router)

    frontend_dir = ROOT_DIR / "frontend"
    if frontend_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(frontend_dir)), name="assets")

        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(str(frontend_dir / "index.html"))

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    cfg = get_settings()
    uvicorn.run("backend.main:app", host=cfg.app_host, port=cfg.app_port, reload=False)
