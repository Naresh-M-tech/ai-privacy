"""Transparent, configurable, evidence-based Privacy Risk Engine.

Principles:
- Missing information is NOT treated as malicious behavior (lowers evidence_coverage).
- Permission presence alone does NOT prove data collection.
- Separates evidence types: verified, disclosed, inferred, unknown.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class RiskWeights:
    sensitive_permissions_max: float = 25.0
    trackers_max: float = 22.0
    disclosed_sharing_max: float = 18.0
    ai_training_max: float = 12.0
    network_behavior_max: float = 13.0
    policy_transparency_penalty_max: float = 10.0


SENSITIVE_PERMISSION_GROUPS: Dict[str, tuple[str, float]] = {
    "android.permission.ACCESS_FINE_LOCATION": ("location", 4.5),
    "android.permission.ACCESS_COARSE_LOCATION": ("location", 2.5),
    "android.permission.ACCESS_BACKGROUND_LOCATION": ("location_background", 6.0),
    "android.permission.CAMERA": ("camera", 3.5),
    "android.permission.RECORD_AUDIO": ("microphone", 4.5),
    "android.permission.READ_CONTACTS": ("contacts", 4.0),
    "android.permission.WRITE_CONTACTS": ("contacts", 4.0),
    "android.permission.READ_CALL_LOG": ("call_log", 5.5),
    "android.permission.READ_SMS": ("sms", 5.5),
    "android.permission.RECEIVE_SMS": ("sms", 5.0),
    "android.permission.READ_PHONE_STATE": ("phone_state", 3.0),
    "android.permission.READ_PHONE_NUMBERS": ("phone_state", 3.5),
    "android.permission.BODY_SENSORS": ("health", 4.0),
    "android.permission.ACTIVITY_RECOGNITION": ("activity", 2.5),
    "android.permission.READ_EXTERNAL_STORAGE": ("storage", 2.5),
    "android.permission.READ_MEDIA_IMAGES": ("media", 2.5),
    "android.permission.READ_MEDIA_VIDEO": ("media", 2.5),
    "android.permission.READ_MEDIA_AUDIO": ("media", 2.5),
    "android.permission.SYSTEM_ALERT_WINDOW": ("special_overlay", 5.0),
    "android.permission.PACKAGE_USAGE_STATS": ("special_usage", 4.5),
    "android.permission.BIND_ACCESSIBILITY_SERVICE": ("special_accessibility", 6.5),
    "android.permission.POST_NOTIFICATIONS": ("notifications", 1.0),
    "android.permission.BLUETOOTH_SCAN": ("bluetooth", 2.0),
    "android.permission.BLUETOOTH_CONNECT": ("bluetooth", 2.0),
    "android.permission.GET_ACCOUNTS": ("accounts", 3.0),
    "com.google.android.gms.permission.AD_ID": ("advertising_id", 2.5),
}


def classify_permission(permission_name: str) -> Dict[str, Any]:
    info = SENSITIVE_PERMISSION_GROUPS.get(permission_name)
    if info:
        group, weight = info
        return {
            "permission_name": permission_name,
            "permission_group": group,
            "is_sensitive": True,
            "exposure_weight": weight,
            "is_runtime": group not in ("special_overlay", "special_usage", "special_accessibility", "advertising_id"),
            "is_background_capable": group in ("location_background", "special_accessibility", "special_usage", "sms"),
            "note": "Requested/granted permission indicates capability, not proven collection.",
        }
    return {
        "permission_name": permission_name,
        "permission_group": "standard",
        "is_sensitive": False,
        "exposure_weight": 0.0,
        "is_runtime": False,
        "is_background_capable": False,
        "note": "Standard or non-categorized permission.",
    }


def score_to_category(score: float) -> str:
    if score >= 75:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 25:
        return "medium"
    return "low"


def calculate_risk_assessment(
    permissions: Optional[List[Dict[str, Any]]] = None,
    trackers: Optional[List[str]] = None,
    data_collected: Optional[List[str]] = None,
    data_shared: Optional[List[str]] = None,
    has_policy: bool = False,
    has_retention_statement: bool = False,
    has_deletion_statement: bool = False,
    ai_training_disclosed: bool = False,
    tracker_network_events: int = 0,
    total_network_events: int = 0,
    weights: Optional[RiskWeights] = None,
) -> Dict[str, Any]:
    """Compute a transparent, explainable privacy exposure score (0-100)."""
    w = weights or RiskWeights()
    permissions = permissions or []
    trackers = trackers or []
    data_collected = data_collected or []
    data_shared = data_shared or []

    evidence_signals = 0
    total_possible_signals = 5

    # 1. Permission exposure (capability, NOT proof of collection)
    perm_score = 0.0
    granted_sensitive = 0
    requested_sensitive = 0
    if permissions:
        evidence_signals += 1
        for p in permissions:
            name = p.get("permission_name", "")
            meta = classify_permission(name)
            if meta["is_sensitive"]:
                requested_sensitive += 1
                factor = 1.0 if p.get("is_granted", False) else 0.45
                if p.get("is_granted", False):
                    granted_sensitive += 1
                perm_score += meta["exposure_weight"] * factor
    perm_score = round(min(w.sensitive_permissions_max, perm_score), 2)

    # 2. Tracker / SDK evidence
    tracker_score = 0.0
    if trackers:
        evidence_signals += 1
        tracker_score = round(min(w.trackers_max, len(set(trackers)) * 5.5), 2)

    # 3. Disclosed data sharing & sensitive categories
    sharing_score = 0.0
    if data_collected or data_shared:
        evidence_signals += 1
        sharing_score += len(set(data_shared)) * 4.0
        sharing_score += len(set(data_collected)) * 1.2
        sharing_score = round(min(w.disclosed_sharing_max, sharing_score), 2)

    # 4. AI training disclosure
    ai_score = 0.0
    if has_policy:
        evidence_signals += 1
        if ai_training_disclosed:
            ai_score = w.ai_training_max

    # 5. Observed network tracker metadata
    net_score = 0.0
    if total_network_events > 0:
        evidence_signals += 1
        ratio = tracker_network_events / max(total_network_events, 1)
        net_score = round(min(w.network_behavior_max, tracker_network_events * 1.8 + ratio * 6.0), 2)

    # Transparency component (missing policy lowers coverage, modest uncertainty note)
    transparency_penalty = 0.0
    if not has_policy:
        transparency_penalty += 4.0  # limited transparency, NOT proof of malice
    else:
        if not has_retention_statement:
            transparency_penalty += 2.5
        if not has_deletion_statement:
            transparency_penalty += 3.5
    transparency_penalty = round(min(w.policy_transparency_penalty_max, transparency_penalty), 2)

    total_score = round(
        min(100.0, perm_score + tracker_score + sharing_score + ai_score + net_score + transparency_penalty),
        2,
    )
    category = score_to_category(total_score)
    evidence_coverage = round(evidence_signals / total_possible_signals, 2)
    confidence_level = round(min(0.95, 0.35 + evidence_coverage * 0.58), 2)

    explanations = [
        f"Permission exposure: {perm_score}/{w.sensitive_permissions_max} ({granted_sensitive} granted / {requested_sensitive} sensitive requested; permissions indicate capability, not proven collection).",
        f"Tracker/SDK evidence: {tracker_score}/{w.trackers_max} ({len(set(trackers))} identified trackers).",
        f"Disclosed sharing/collection: {sharing_score}/{w.disclosed_sharing_max} ({len(set(data_shared))} shared, {len(set(data_collected))} collected categories).",
        f"AI training disclosure: {ai_score}/{w.ai_training_max} ({'disclosed' if ai_training_disclosed else 'not disclosed / unknown'}).",
        f"Observed tracker network events: {net_score}/{w.network_behavior_max} ({tracker_network_events}/{total_network_events} tracker connections).",
        f"Policy transparency gap: {transparency_penalty}/{w.policy_transparency_penalty_max} (missing information reduces coverage; it is not treated as malicious intent).",
    ]

    return {
        "score": total_score,
        "category": category,
        "evidence_coverage": evidence_coverage,
        "confidence_level": confidence_level,
        "finding_breakdown": {
            "permissions": perm_score,
            "trackers": tracker_score,
            "sharing": sharing_score,
            "ai_training": ai_score,
            "network_behavior": net_score,
            "transparency_gap": transparency_penalty,
            "evidence_types": {
                "verified": 1 if permissions else 0,
                "disclosed": 1 if has_policy else 0,
                "inferred": 1 if tracker_network_events > 0 else 0,
                "unknown": total_possible_signals - evidence_signals,
            },
        },
        "explanation": " ".join(explanations),
    }
