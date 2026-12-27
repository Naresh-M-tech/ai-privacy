"""API router — aggregates all versioned route modules."""

from fastapi import APIRouter

api_router = APIRouter()

# Imported lazily to avoid circular imports; register each module below.
# from app.api.endpoints import auth, devices, scans, apps, permissions
# from app.api.endpoints import intelligence, ai, risk, monitoring, reports

# Placeholder routers are wired in as endpoints are implemented.