"""Permission analysis endpoints."""

import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.app import App
from app.models.permission import Permission
from app.risk_engine.engine import classify_permission
from app.schemas import PermissionAnalyze, PermissionOut

router = APIRouter(tags=["permissions"])


@router.get("/apps/{app_id}", response_model=List[PermissionOut])
def app_permissions(app_id: str, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    app = db.query(App).filter(App.id == uid).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    return db.query(Permission).filter(Permission.app_id == uid).all()


@router.post("/analyze")
def analyze_permissions(payload: PermissionAnalyze, db: Session = Depends(get_db)):
    granted_set = set(payload.granted_permissions)
    classified = []
    sensitive = []
    background_capable = []
    for perm_name in payload.permissions:
        meta = classify_permission(perm_name)
        meta["is_granted"] = perm_name in granted_set
        classified.append(meta)
        if meta["is_sensitive"]:
            sensitive.append(meta)
        if meta["is_background_capable"]:
            background_capable.append(perm_name)

    app = db.query(App).filter(App.package_name == payload.package_name).first()
    return {
        "app_id": str(app.id) if app else None,
        "package_name": payload.package_name,
        "total_permissions": len(payload.permissions),
        "sensitive_permissions": len(sensitive),
        "granted_sensitive": [m["permission_name"] for m in sensitive if m["is_granted"]],
        "background_capable": background_capable,
        "details": classified,
        "note": "Permission presence indicates capability, not proven data collection.",
    }
