"""Application endpoints (note: /search must be declared before /{app_id})."""

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.app import App
from app.models.others import Finding, RiskAssessment
from app.models.permission import Permission
from app.models.policy import PrivacyPolicy
from app.models.user import User
from app.schemas import AppCreate, AppOut

router = APIRouter(tags=["apps"])


@router.get("", response_model=List[AppOut])
def list_apps(
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    installed_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(App)
    if category:
        query = query.filter(App.category.ilike(f"%{category}%"))
    if installed_only:
        query = query.filter(App.is_installed == True)  # noqa: E712
    return query.order_by(App.created_at.desc()).offset(skip).limit(min(limit, 200)).all()


@router.post("", response_model=AppOut, status_code=status.HTTP_201_CREATED)
def create_app(
    payload: AppCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(App).filter(App.package_name == payload.package_name).first()
    if existing:
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        return existing
    app = App(**payload.model_dump())
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@router.get("/search", response_model=List[AppOut])
def search_apps(
    q: str = Query(..., min_length=1),
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db),
):
    pattern = f"%{q}%"
    return (
        db.query(App)
        .filter(
            or_(
                App.app_name.ilike(pattern),
                App.package_name.ilike(pattern),
                App.developer.ilike(pattern),
                App.category.ilike(pattern),
            )
        )
        .limit(limit)
        .all()
    )


@router.get("/{app_id}", response_model=AppOut)
def get_app(app_id: str, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    app = db.query(App).filter(App.id == uid).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    return app


@router.get("/{app_id}/details")
def get_app_details(app_id: str, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    app = db.query(App).filter(App.id == uid).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")
    perms = db.query(Permission).filter(Permission.app_id == uid).all()
    findings = db.query(Finding).filter(Finding.app_id == uid).order_by(Finding.processing_timestamp.desc()).limit(30).all()
    policies = db.query(PrivacyPolicy).filter(PrivacyPolicy.app_id == uid).order_by(PrivacyPolicy.fetched_at.desc()).limit(5).all()
    risk_history = db.query(RiskAssessment).filter(RiskAssessment.app_id == uid).order_by(RiskAssessment.created_at.desc()).limit(10).all()
    return {
        "app": AppOut.model_validate(app).model_dump(),
        "permissions": [
            {
                "id": str(p.id),
                "permission_name": p.permission_name,
                "permission_group": p.permission_group,
                "is_sensitive": p.is_sensitive,
                "is_granted": p.is_granted,
                "is_runtime": p.is_runtime,
                "description": p.description,
            }
            for p in perms
        ],
        "findings": [
            {
                "id": str(f.id),
                "category": f.category,
                "evidence_type": f.evidence_type,
                "explanation": f.explanation,
                "evidence_text": f.evidence_text,
                "source_reference": f.source_reference,
                "confidence": f.confidence,
                "model_method": f.model_method,
                "processing_timestamp": f.processing_timestamp.isoformat(),
            }
            for f in findings
        ],
        "policies": [
            {
                "id": str(pol.id),
                "source_url": pol.source_url,
                "version": pol.version,
                "crawl_status": pol.crawl_status,
                "is_ai_processing_disclosed": pol.is_ai_processing_disclosed,
                "fetched_at": pol.fetched_at.isoformat(),
            }
            for pol in policies
        ],
        "risk_history": [
            {
                "id": str(r.id),
                "score": r.score,
                "category": r.category,
                "evidence_coverage": r.evidence_coverage,
                "confidence_level": r.confidence_level,
                "finding_breakdown": r.finding_breakdown,
                "explanation": r.explanation,
                "created_at": r.created_at.isoformat(),
            }
            for r in risk_history
        ],
    }
