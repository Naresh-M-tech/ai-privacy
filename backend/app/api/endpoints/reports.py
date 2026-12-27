"""Report generation and export endpoints."""

import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.app import App
from app.models.device import DeviceScan
from app.models.others import Report
from app.models.user import User
from app.reports.generator import (
    build_app_report_content,
    build_scan_report_content,
    render_markdown_report,
)
from app.schemas import ReportGenerate

router = APIRouter(tags=["reports"])


@router.post("/generate")
def generate_report(
    payload: ReportGenerate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    app_uuid = None
    scan_uuid = None
    content = {}
    default_title = f"{payload.report_type.title()} Privacy Report"

    if payload.app_id:
        try:
            app_uuid = uuid.UUID(str(payload.app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        app = db.query(App).filter(App.id == app_uuid).first()
        if not app:
            raise HTTPException(status_code=404, detail="App not found")
        content = build_app_report_content(db, app)
        default_title = f"Privacy Report: {app.app_name or app.package_name}"
    elif payload.scan_id:
        try:
            scan_uuid = uuid.UUID(str(payload.scan_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid scan_id format")
        scan = db.query(DeviceScan).filter(
            DeviceScan.id == scan_uuid,
            DeviceScan.user_id == current_user.id,
        ).first()
        if not scan:
            raise HTTPException(status_code=404, detail="Scan not found")
        raw = build_scan_report_content(scan)
        raw["generated_at"] = raw["generated_at"].isoformat()
        content = raw
        default_title = f"Device Scan Report ({scan.scan_type})"
    else:
        total_apps = db.query(App).count()
        high_risk = db.query(App).filter(App.risk_score >= 50).count()
        content = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "summary": f"Portfolio report across {total_apps} tracked applications ({high_risk} high/critical exposure).",
            "total_apps": total_apps,
            "high_risk_apps": high_risk,
            "recommendations": [
                "Prioritize reviewing apps with risk scores above 50.",
                "Audit privacy policies for AI training disclosures and deletion rights.",
            ],
            "limitations": [
                "Missing evidence reduces confidence and is not treated as malicious behavior.",
            ],
        }
        default_title = "PrivacyScope AI Portfolio Summary"

    report = Report(
        user_id=current_user.id,
        app_id=app_uuid,
        scan_id=scan_uuid,
        title=payload.title or default_title,
        report_type=payload.report_type,
        content=content,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "id": str(report.id),
        "report_id": str(report.id),
        "title": report.title,
        "report_type": report.report_type,
        "status": "generated",
        "generated_at": report.generated_at.isoformat(),
        "content": report.content,
    }


@router.get("")
def list_reports(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reports = (
        db.query(Report)
        .filter(Report.user_id == current_user.id)
        .order_by(Report.generated_at.desc())
        .offset(skip)
        .limit(min(limit, 100))
        .all()
    )
    return [
        {
            "id": str(r.id),
            "app_id": str(r.app_id) if r.app_id else None,
            "scan_id": str(r.scan_id) if r.scan_id else None,
            "title": r.title,
            "report_type": r.report_type,
            "content": r.content,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in reports
    ]


@router.get("/{report_id}")
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        uid = uuid.UUID(str(report_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report_id format")
    r = db.query(Report).filter(
        Report.id == uid,
        Report.user_id == current_user.id,
    ).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    return {
        "id": str(r.id),
        "app_id": str(r.app_id) if r.app_id else None,
        "scan_id": str(r.scan_id) if r.scan_id else None,
        "title": r.title,
        "report_type": r.report_type,
        "content": r.content,
        "generated_at": r.generated_at.isoformat(),
    }


@router.get("/{report_id}/export/markdown", response_class=PlainTextResponse)
def export_report_markdown(
    report_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        uid = uuid.UUID(str(report_id))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid report_id format")
    r = db.query(Report).filter(
        Report.id == uid,
        Report.user_id == current_user.id,
    ).first()
    if not r:
        raise HTTPException(status_code=404, detail="Report not found")
    return render_markdown_report(r.title, r.content)
