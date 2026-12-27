"""Scanner endpoints supporting full Android device scan ingestion."""

import uuid
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.app import App
from app.models.device import Device, DeviceScan
from app.models.others import RiskAssessment, ScanHistory
from app.models.permission import Permission
from app.models.user import User
from app.reports.generator import build_scan_report_content
from app.risk_engine.engine import calculate_risk_assessment, classify_permission
from app.schemas import ScanCreate, ScanOut, ScanReportOut

router = APIRouter(tags=["scans"])


def _parse_uuid(value: str, label: str = "ID") -> uuid.UUID:
    try:
        return uuid.UUID(str(value))
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid {label} format")


@router.post("", response_model=ScanOut)
def create_scan(
    payload: ScanCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.query(Device).filter(
        Device.device_id == payload.device_id,
        Device.user_id == current_user.id,
    ).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found. Register the device first.")

    total_sensitive = 0
    app_scores: List[float] = []
    findings_summary = []

    if payload.apps:
        for app_payload in payload.apps:
            app = db.query(App).filter(App.package_name == app_payload.package_name).first()
            if not app:
                app = App(
                    package_name=app_payload.package_name,
                    app_name=app_payload.app_name or app_payload.package_name,
                    developer=app_payload.developer,
                    category=app_payload.category,
                    version_code=app_payload.version_code,
                    version_name=app_payload.version_name,
                    is_installed=True,
                )
                db.add(app)
                db.flush()
            else:
                app.is_installed = True
                if app_payload.version_name:
                    app.version_name = app_payload.version_name
                if app_payload.version_code is not None:
                    app.version_code = app_payload.version_code
                if app_payload.app_name:
                    app.app_name = app_payload.app_name

            # Refresh permissions for this app
            db.query(Permission).filter(Permission.app_id == app.id).delete()
            perm_dicts = []
            app_sensitive = 0
            for p in app_payload.permissions:
                meta = classify_permission(p.permission_name)
                is_sens = p.is_sensitive if p.is_sensitive is not None else meta["is_sensitive"]
                if is_sens:
                    app_sensitive += 1
                    total_sensitive += 1
                db.add(Permission(
                    app_id=app.id,
                    permission_name=p.permission_name,
                    permission_group=p.permission_group or meta["permission_group"],
                    is_sensitive=is_sens,
                    is_granted=p.is_granted,
                    is_runtime=meta["is_runtime"],
                    description=meta["note"],
                ))
                perm_dicts.append({"permission_name": p.permission_name, "is_granted": p.is_granted})

            risk = calculate_risk_assessment(
                permissions=perm_dicts,
                trackers=app.trackers_detected or [],
                data_collected=app.data_collected or [],
                data_shared=app.data_shared or [],
                has_policy=bool(app.privacy_policy_url),
                ai_training_disclosed=app.ai_training_disclosed,
            )
            app.risk_score = risk["score"]
            app_scores.append(risk["score"])
            db.add(RiskAssessment(
                app_id=app.id,
                score=risk["score"],
                category=risk["category"],
                evidence_coverage=risk["evidence_coverage"],
                confidence_level=risk["confidence_level"],
                finding_breakdown=risk["finding_breakdown"],
                explanation=risk["explanation"],
            ))
            if app_sensitive > 0:
                findings_summary.append({
                    "package_name": app.package_name,
                    "app_name": app.app_name,
                    "sensitive_permissions": app_sensitive,
                    "risk_score": risk["score"],
                    "evidence_type": "verified",
                    "note": "Permissions indicate capability, not proven collection.",
                })
        apps_found = len(payload.apps)
    else:
        apps_found = db.query(App).count()
        total_sensitive = db.query(Permission).filter(Permission.is_sensitive == True).count()  # noqa: E712
        scores = [a.risk_score for a in db.query(App).all() if a.risk_score is not None]
        app_scores = scores

    avg_risk = round(sum(app_scores) / len(app_scores), 2) if app_scores else 0.0
    device.last_seen_at = datetime.now(timezone.utc)

    metadata = dict(payload.metadata or {})
    metadata["source"] = metadata.get("source", "android_api")
    metadata["findings"] = findings_summary[:25]

    scan = DeviceScan(
        user_id=current_user.id,
        device_id=device.id,
        scan_type=payload.scan_type,
        apps_found=apps_found,
        sensitive_permissions=total_sensitive,
        risk_score=avg_risk,
        scan_metadata=metadata,
    )
    db.add(scan)
    db.add(ScanHistory(
        user_id=current_user.id,
        device_id=device.id,
        scan_type=payload.scan_type,
        apps_scanned=apps_found,
        findings_count=len(findings_summary),
        risk_score=avg_risk,
    ))
    db.commit()
    db.refresh(scan)
    return scan


@router.get("", response_model=List[ScanOut])
def list_scans(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(DeviceScan)
        .filter(DeviceScan.user_id == current_user.id)
        .order_by(DeviceScan.created_at.desc())
        .offset(skip)
        .limit(min(limit, 200))
        .all()
    )


@router.get("/{scan_id}", response_model=ScanOut)
def get_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uid = _parse_uuid(scan_id, "scan_id")
    scan = db.query(DeviceScan).filter(
        DeviceScan.id == uid,
        DeviceScan.user_id == current_user.id,
    ).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan


@router.get("/{scan_id}/report", response_model=ScanReportOut)
def get_scan_report(
    scan_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    uid = _parse_uuid(scan_id, "scan_id")
    scan = db.query(DeviceScan).filter(
        DeviceScan.id == uid,
        DeviceScan.user_id == current_user.id,
    ).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return ScanReportOut(**build_scan_report_content(scan))
