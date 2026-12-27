"""Health check endpoints verifying database connectivity."""

from fastapi import APIRouter, Depends, Response
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db

router = APIRouter(tags=["health"])


@router.get("")
def health():
    return {"status": "ok", "service": settings.APP_NAME, "env": settings.APP_ENV}


@router.get("/ready")
def ready(response: Response, db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as exc:
        response.status_code = 503
        return {"status": "not_ready", "database": "error", "detail": str(exc)}


@router.get("/live")
def live():
    return {"status": "live"}
