"""Global App Intelligence and tracker exploration endpoints."""

import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.app import App
from app.models.others import Finding, RiskAssessment
from app.models.permission import Permission
from app.models.policy import PrivacyPolicy
from app.models.tracker import Tracker
from app.models.user import User
from app.research.pipeline import run_policy_research_for_app
from app.risk_engine.engine import calculate_risk_assessment
from app.schemas import IntelligenceAnalyzeRequest

router = APIRouter(tags=["intelligence"])


@router.get("/apps")
def intelligence_apps(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    apps = db.query(App).order_by(App.created_at.desc()).offset(skip).limit(min(limit, 200)).all()
    return [
        {
            "id": str(a.id),
            "package_name": a.package_name,
            "app_name": a.app_name,
            "developer": a.developer,
            "category": a.category,
            "version_name": a.version_name,
            "is_installed": a.is_installed,
            "privacy_policy_url": a.privacy_policy_url,
            "data_collected": a.data_collected or [],
            "data_shared": a.data_shared or [],
            "trackers_detected": a.trackers_detected or [],
            "ai_training_disclosed": a.ai_training_disclosed,
            "risk_score": a.risk_score,
        }
        for a in apps
    ]


@router.get("/apps/{app_id}")
def intelligence_app(app_id: str, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    a = db.query(App).filter(App.id == uid).first()
    if not a:
        raise HTTPException(status_code=404, detail="App not found")
    policies = db.query(PrivacyPolicy).filter(PrivacyPolicy.app_id == uid).order_by(PrivacyPolicy.fetched_at.desc()).all()
    return {
        "id": str(a.id),
        "package_name": a.package_name,
        "app_name": a.app_name,
        "developer": a.developer,
        "category": a.category,
        "version_name": a.version_name,
        "privacy_policy_url": a.privacy_policy_url,
        "data_collected": a.data_collected or [],
        "data_shared": a.data_shared or [],
        "trackers_detected": a.trackers_detected or [],
        "ai_training_disclosed": a.ai_training_disclosed,
        "risk_score": a.risk_score,
        "policies": [
            {
                "id": str(p.id),
                "source_url": p.source_url,
                "version": p.version,
                "crawl_status": p.crawl_status,
                "is_ai_processing_disclosed": p.is_ai_processing_disclosed,
                "fetched_at": p.fetched_at.isoformat(),
                "error_message": p.error_message,
            }
            for p in policies
        ],
    }


@router.post("/analyze")
def analyze_app(
    payload: IntelligenceAnalyzeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        uid = uuid.UUID(str(payload.app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    app = db.query(App).filter(App.id == uid).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")

    research_result = run_policy_research_for_app(
        db=db,
        app=app,
        policy_url=payload.policy_url,
        raw_text_override=payload.policy_text,
    )
    perms = [
        {"permission_name": p.permission_name, "is_granted": p.is_granted}
        for p in db.query(Permission).filter(Permission.app_id == app.id).all()
    ]
    stmt_counts = research_result.get("analysis", {}).get("statement_counts", {})
    risk = calculate_risk_assessment(
        permissions=perms,
        trackers=app.trackers_detected or [],
        data_collected=app.data_collected or [],
        data_shared=app.data_shared or [],
        has_policy=research_result.get("status") == "completed",
        has_retention_statement=stmt_counts.get("retention", 0) > 0,
        has_deletion_statement=stmt_counts.get("deletion", 0) > 0,
        ai_training_disclosed=app.ai_training_disclosed,
    )
    app.risk_score = risk["score"]
    db.add(RiskAssessment(
        app_id=app.id,
        score=risk["score"],
        category=risk["category"],
        evidence_coverage=risk["evidence_coverage"],
        confidence_level=risk["confidence_level"],
        finding_breakdown=risk["finding_breakdown"],
        explanation=risk["explanation"],
    ))
    db.commit()
    return {
        "app_id": str(app.id),
        "package_name": app.package_name,
        "research": research_result,
        "risk_assessment": risk,
        "data_collected": app.data_collected or [],
        "data_shared": app.data_shared or [],
        "trackers_detected": app.trackers_detected or [],
        "ai_training_disclosed": app.ai_training_disclosed,
    }


@router.get("/findings")
def list_findings(
    app_id: Optional[str] = None,
    evidence_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = db.query(Finding)
    if app_id:
        try:
            uid = uuid.UUID(str(app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        query = query.filter(Finding.app_id == uid)
    if evidence_type:
        query = query.filter(Finding.evidence_type == evidence_type)
    findings = query.order_by(Finding.processing_timestamp.desc()).offset(skip).limit(min(limit, 200)).all()
    return [
        {
            "id": str(f.id),
            "app_id": str(f.app_id) if f.app_id else None,
            "category": f.category,
            "explanation": f.explanation,
            "evidence_text": f.evidence_text,
            "source_reference": f.source_reference,
            "confidence": f.confidence,
            "evidence_type": f.evidence_type,
            "model_method": f.model_method,
            "processing_timestamp": f.processing_timestamp.isoformat(),
        }
        for f in findings
    ]


@router.get("/trackers")
def list_trackers(db: Session = Depends(get_db)):
    trackers = db.query(Tracker).order_by(Tracker.name.asc()).all()
    apps = db.query(App).all()
    usage_counts = {}
    for a in apps:
        for t in (a.trackers_detected or []):
            usage_counts[t] = usage_counts.get(t, 0) + 1
    return [
        {
            "id": str(t.id),
            "name": t.name,
            "domain": t.domain,
            "company": t.company,
            "category": t.category,
            "description": t.description,
            "apps_count": usage_counts.get(t.name, 0),
        }
        for t in trackers
    ]


@router.get("/policies")
def list_policies(app_id: Optional[str] = None, skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    query = db.query(PrivacyPolicy)
    if app_id:
        try:
            uid = uuid.UUID(str(app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        query = query.filter(PrivacyPolicy.app_id == uid)
    policies = query.order_by(PrivacyPolicy.fetched_at.desc()).offset(skip).limit(min(limit, 100)).all()
    return [
        {
            "id": str(p.id),
            "app_id": str(p.app_id),
            "source_url": p.source_url,
            "version": p.version,
            "crawl_status": p.crawl_status,
            "is_ai_processing_disclosed": p.is_ai_processing_disclosed,
            "fetched_at": p.fetched_at.isoformat(),
            "error_message": p.error_message,
            "excerpt": (p.normalized_text or "")[:300],
        }
        for p in policies
    ]
