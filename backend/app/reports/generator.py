"""Structured privacy report generator (JSON + Markdown export)."""

from datetime import datetime, timezone
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.app import App
from app.models.device import DeviceScan
from app.models.others import Finding, RiskAssessment
from app.models.permission import Permission
from app.models.policy import PrivacyPolicy


def build_app_report_content(db: Session, app: App) -> Dict[str, Any]:
    permissions = db.query(Permission).filter(Permission.app_id == app.id).all()
    latest_risk = (
        db.query(RiskAssessment)
        .filter(RiskAssessment.app_id == app.id)
        .order_by(RiskAssessment.created_at.desc())
        .first()
    )
    findings = (
        db.query(Finding)
        .filter(Finding.app_id == app.id)
        .order_by(Finding.processing_timestamp.desc())
        .limit(30)
        .all()
    )
    latest_policy = (
        db.query(PrivacyPolicy)
        .filter(PrivacyPolicy.app_id == app.id, PrivacyPolicy.crawl_status == "completed")
        .order_by(PrivacyPolicy.fetched_at.desc())
        .first()
    )

    sensitive_perms = [p for p in permissions if p.is_sensitive]
    recommendations: List[str] = []
    if any(p.is_granted for p in sensitive_perms if "BACKGROUND_LOCATION" in p.permission_name):
        recommendations.append("Change background location permission to 'While using the app' if not essential.")
    if any(p.is_granted for p in sensitive_perms if "RECORD_AUDIO" in p.permission_name or "CAMERA" in p.permission_name):
        recommendations.append("Review camera and microphone usage indicators and revoke unused grants.")
    if app.trackers_detected:
        recommendations.append("Consider limiting ad-tracking identifiers or using an app alternative with fewer trackers.")
    if app.ai_training_disclosed:
        recommendations.append("Review the app's AI training opt-out controls in its privacy settings.")
    if not latest_policy:
        recommendations.append("No analyzed privacy policy on record — verify the developer's official policy before trusting sensitive data.")
    if not recommendations:
        recommendations.append("Maintain periodic permission reviews and keep the application updated.")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "app": {
            "id": str(app.id),
            "package_name": app.package_name,
            "app_name": app.app_name,
            "developer": app.developer,
            "category": app.category,
            "version_name": app.version_name,
            "privacy_policy_url": app.privacy_policy_url,
            "ai_training_disclosed": app.ai_training_disclosed,
        },
        "risk_assessment": {
            "score": latest_risk.score if latest_risk else (app.risk_score or 0.0),
            "category": latest_risk.category if latest_risk else "unknown",
            "evidence_coverage": latest_risk.evidence_coverage if latest_risk else 0.0,
            "confidence_level": latest_risk.confidence_level if latest_risk else 0.0,
            "breakdown": latest_risk.finding_breakdown if latest_risk else {},
            "explanation": latest_risk.explanation if latest_risk else "No risk assessment recorded yet.",
        },
        "permissions_summary": {
            "total": len(permissions),
            "sensitive": len(sensitive_perms),
            "granted_sensitive": [p.permission_name for p in sensitive_perms if p.is_granted],
            "requested_sensitive": [p.permission_name for p in sensitive_perms],
        },
        "data_practices": {
            "data_collected": app.data_collected or [],
            "data_shared": app.data_shared or [],
            "trackers_detected": app.trackers_detected or [],
        },
        "policy": {
            "source_url": latest_policy.source_url if latest_policy else app.privacy_policy_url,
            "version": latest_policy.version if latest_policy else None,
            "fetched_at": latest_policy.fetched_at.isoformat() if latest_policy else None,
        },
        "findings": [
            {
                "category": f.category,
                "evidence_type": f.evidence_type,
                "explanation": f.explanation,
                "evidence_text": f.evidence_text,
                "source_reference": f.source_reference,
                "confidence": f.confidence,
                "model_method": f.model_method,
            }
            for f in findings
        ],
        "recommendations": recommendations,
        "limitations": [
            "Requested or granted permissions indicate capability, not proven data collection.",
            "Missing policy disclosures reduce evidence coverage and are not treated as malicious intent.",
            "Encrypted HTTPS payloads are never inspected or decrypted.",
        ],
    }


def build_scan_report_content(scan: DeviceScan) -> Dict[str, Any]:
    score = float(scan.risk_score or 0.0)
    category = "critical" if score >= 75 else "high" if score >= 50 else "medium" if score >= 25 else "low"
    metadata = scan.scan_metadata or {}
    return {
        "scan_id": str(scan.id),
        "risk_score": score,
        "risk_category": category,
        "apps_found": scan.apps_found,
        "sensitive_permissions": scan.sensitive_permissions,
        "findings": metadata.get("findings", []),
        "recommendations": metadata.get("recommendations", [
            "Review apps with granted background location, SMS, call log, or microphone permissions.",
            "Inspect apps with multiple embedded analytics or advertising SDKs.",
            "Permissions indicate capability rather than proven data collection.",
        ]),
        "generated_at": datetime.now(timezone.utc),
    }


def render_markdown_report(title: str, content: Dict[str, Any]) -> str:
    app_info = content.get("app", {})
    risk = content.get("risk_assessment", {})
    lines = [
        f"# {title}",
        "",
        f"Generated: {content.get('generated_at', '')}",
        "",
        "## Executive Summary",
        f"- **App:** {app_info.get('app_name', 'N/A')} (`{app_info.get('package_name', 'N/A')}`)",
        f"- **Developer:** {app_info.get('developer', 'Unknown')}",
        f"- **Risk Score:** {risk.get('score', 0)}/100 ({risk.get('category', 'unknown')})",
        f"- **Evidence Coverage:** {int((risk.get('evidence_coverage') or 0) * 100)}%",
        "",
        "## Explanation",
        risk.get("explanation", "N/A"),
        "",
        "## Recommendations",
    ]
    for rec in content.get("recommendations", []):
        lines.append(f"- {rec}")
    lines.append("")
    lines.append("## Limitations")
    for lim in content.get("limitations", []):
        lines.append(f"- {lim}")
    return "\n".join(lines)
