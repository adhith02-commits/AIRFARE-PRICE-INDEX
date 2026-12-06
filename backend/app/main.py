from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import admin, auth, public
from app.core.config import get_settings
from app.core.rate_limit import RateLimitMiddleware
from app.database.session import Base, SessionLocal, engine
from app.services.seed import seed_initial_database
from app.tasks.scheduler import start_scheduler, stop_scheduler

settings = get_settings()
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure schema exists and idempotently seed reference + demonstration data
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_database(db)
    finally:
        db.close()
    start_scheduler()
    try:
        yield
    finally:
        stop_scheduler()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "APIx — India's Real-Time Airfare Price Index Platform (SIH26056 by Binary Beasts). "
            "Experimental high-frequency aviation price intelligence supporting MoSPI CPI research."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(GZipMiddleware, minimum_size=1024)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.rate_limit_per_minute)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(public.router, prefix=settings.api_v1_prefix)
    app.include_router(auth.router, prefix=settings.api_v1_prefix)
    app.include_router(admin.router, prefix=settings.api_v1_prefix)

    assets_dir = FRONTEND_DIST / "assets"
    index_file = FRONTEND_DIST / "index.html"

    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

    if index_file.is_file():

        @app.get("/", include_in_schema=False)
        def serve_spa_root():
            return FileResponse(str(index_file))

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa_fallback(full_path: str):
            if full_path.startswith("api/") or full_path in {"docs", "redoc", "openapi.json"}:
                raise HTTPException(status_code=404, detail="Endpoint not found")
            candidate = FRONTEND_DIST / full_path
            if candidate.is_file():
                return FileResponse(str(candidate))
            return FileResponse(str(index_file))

    else:

        @app.get("/")
        def root():
            return {
                "name": settings.app_name,
                "tagline": "What Indian Travellers Actually Pay.",
                "version": settings.app_version,
                "docs": "/docs",
                "api_v1": settings.api_v1_prefix,
            }

    return app


app = create_app()
