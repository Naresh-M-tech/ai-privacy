"""FastAPI application entry point with versioned routers, logging, and error handling."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.endpoints import (
    ai,
    apps,
    auth,
    devices,
    health as health_ep,
    intelligence,
    monitoring,
    permissions,
    reports,
    risk,
    scans,
)
from app.core.config import settings
from app.core.logging import configure_logging
from app.database.base import Base
from app.database.session import SessionLocal, engine

configure_logging()
logger = logging.getLogger("privacyscope")


@asynccontextmanager
async def lifespan(app: FastAPI):
    import app.models  # noqa: F401
    if "sqlite" in settings.DATABASE_URL:
        Base.metadata.create_all(bind=engine)
    logger.info("%s starting up (env=%s)", settings.APP_NAME, settings.APP_ENV)
    yield
    logger.info("%s shutting down", settings.APP_NAME)


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Powered Mobile Application Privacy Intelligence, Data Collection Analysis, and Behavioral Monitoring Platform",
    version="1.0.0",
    debug=settings.APP_DEBUG,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


# Mount all versioned routers under /api/v1
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(devices.router, prefix=f"{settings.API_V1_STR}/devices", tags=["devices"])
app.include_router(scans.router, prefix=f"{settings.API_V1_STR}/scans", tags=["scans"])
app.include_router(apps.router, prefix=f"{settings.API_V1_STR}/apps", tags=["apps"])
app.include_router(permissions.router, prefix=f"{settings.API_V1_STR}/permissions", tags=["permissions"])
app.include_router(intelligence.router, prefix=f"{settings.API_V1_STR}/intelligence", tags=["intelligence"])
app.include_router(ai.router, prefix=f"{settings.API_V1_STR}/ai", tags=["ai"])
app.include_router(risk.router, prefix=f"{settings.API_V1_STR}/risk", tags=["risk"])
app.include_router(monitoring.router, prefix=f"{settings.API_V1_STR}/monitoring", tags=["monitoring"])
app.include_router(reports.router, prefix=f"{settings.API_V1_STR}/reports", tags=["reports"])
app.include_router(health_ep.router, prefix=f"{settings.API_V1_STR}/health", tags=["health"])


@app.get("/health")
def health_root():
    return {"status": "ok", "service": settings.APP_NAME, "version": "1.0.0"}


@app.get("/health/ready")
def ready_root():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "not_ready", "detail": str(exc)})
    finally:
        db.close()


@app.get("/health/live")
def live_root():
    return {"status": "live"}
