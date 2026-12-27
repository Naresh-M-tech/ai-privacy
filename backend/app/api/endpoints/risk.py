"""Risk assessment endpoints (note: /history declared before /{app_id})."""

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models.app import App
from app.models.others import RiskAssessment
from app.models.permission import Permission
from app.models.policy import PolicyStatement, PrivacyPolicy
from app.risk_engine.engine import calculate_risk_assessment
from app.schemas import RiskAssess, RiskOut

router = APIRouter(tags=["risk"])


@router.post("/assess", response_model=RiskOut)
def assess_risk(payload: RiskAssess, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(payload.app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    app = db.query(App).filter(App.id == uid).first()
    if not app:
        raise HTTPException(status_code=404, detail="App not found")

    perms = [
        {"permission_name": p.permission_name, "is_granted": p.is_granted}
        for p in db.query(Permission).filter(Permission.app_id == uid).all()
    ]
    latest_policy = (
        db.query(PrivacyPolicy)
        .filter(PrivacyPolicy.app_id == uid, PrivacyPolicy.crawl_status == "completed")
        .order_by(PrivacyPolicy.fetched_at.desc())
        .first()
    )
    has_ret = False
    has_del = False
    if latest_policy:
        stmts = db.query(PolicyStatement).filter(PolicyStatement.policy_id == latest_policy.id).all()
        has_ret = any(s.statement_type == "retention" for s in stmts)
        has_del = any(s.statement_type == "deletion" for s in stmts)

    result = calculate_risk_assessment(
        permissions=perms,
        trackers=app.trackers_detected or [],
        data_collected=app.data_collected or [],
        data_shared=app.data_shared or [],
        has_policy=bool(latest_policy or app.privacy_policy_url),
        has_retention_statement=has_ret,
        has_deletion_statement=has_del,
        ai_training_disclosed=app.ai_training_disclosed,
    )
    assessment = RiskAssessment(
        app_id=app.id,
        score=result["score"],
        category=result["category"],
        evidence_coverage=result["evidence_coverage"],
        confidence_level=result["confidence_level"],
        finding_breakdown=result["finding_breakdown"],
        explanation=result["explanation"],
    )
    app.risk_score = result["score"]
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return assessment


@router.get("/history", response_model=List[RiskOut])
def risk_history(
    app_id: Optional[str] = Query(None),
    limit: int = Query(25, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(RiskAssessment)
    if app_id:
        try:
            uid = uuid.UUID(str(app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        query = query.filter(RiskAssessment.app_id == uid)
    return query.order_by(RiskAssessment.created_at.desc()).limit(limit).all()


@router.get("/{app_id}", response_model=RiskOut)
def get_risk(app_id: str, db: Session = Depends(get_db)):
    try:
        uid = uuid.UUID(str(app_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid app_id format")
    assessment = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.app_id == uid)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )
    if not assessment:
        raise HTTPException(status_code=404, detail="No risk assessment found")
    return assessment
