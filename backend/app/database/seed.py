"""Seed development/demo research database using real AI & Risk Engine pipelines.

All seeded entries are clearly marked as development research data.
"""

from datetime import datetime, timezone

from app.core.security import get_password_hash
from app.database.base import Base
from app.database.session import SessionLocal, engine
import app.models  # noqa: F401
from app.models.app import App
from app.models.device import Device, DeviceScan
from app.models.others import BehaviorSession, NetworkEvent, RiskAssessment, ScanHistory
from app.models.permission import Permission
from app.models.policy import DataCategory
from app.models.tracker import SDKCatalog, Tracker
from app.models.user import User
from app.research.pipeline import KNOWN_TRACKER_DOMAINS, run_policy_research_for_app
from app.risk_engine.engine import calculate_risk_assessment, classify_permission

SAMPLE_APPS = [
    {
        "package_name": "com.example.socialconnect",
        "app_name": "SocialConnect (Demo)",
        "developer": "SocialConnect Labs",
        "category": "Social",
        "version_name": "4.12.1",
        "version_code": 41210,
        "privacy_policy_url": "https://example.org/socialconnect/privacy",
        "trackers_detected": ["Google Analytics", "Meta Pixel", "AppsFlyer"],
        "permissions": [
            ("android.permission.ACCESS_FINE_LOCATION", True),
            ("android.permission.ACCESS_BACKGROUND_LOCATION", True),
            ("android.permission.CAMERA", True),
            ("android.permission.READ_CONTACTS", True),
            ("android.permission.RECORD_AUDIO", False),
            ("com.google.android.gms.permission.AD_ID", True),
        ],
        "policy_text": (
            "We collect your email address, phone number, precise location, contacts, photos, and advertising ID. "
            "We automatically collect usage data, device ID, IP address, and crash logs through Google Analytics, "
            "Meta Pixel, and AppsFlyer. We share your personal information with third-party advertising partners "
            "and affiliates to personalize ads. We may use user-generated content and interaction telemetry to train "
            "our AI and machine learning recommendation models. We retain your data as long as necessary to provide services. "
            "You may request deletion of your account data via privacy settings."
        ),
    },
    {
        "package_name": "com.example.aichatstudio",
        "app_name": "Nova AI Assistant (Demo)",
        "developer": "Nova Intelligence Inc.",
        "category": "AI & Productivity",
        "version_name": "2.8.0",
        "version_code": 2800,
        "privacy_policy_url": "https://example.org/nova-ai/privacy",
        "trackers_detected": ["Firebase Analytics", "Sentry"],
        "permissions": [
            ("android.permission.RECORD_AUDIO", True),
            ("android.permission.READ_MEDIA_IMAGES", True),
            ("android.permission.INTERNET", True),
        ],
        "policy_text": (
            "We collect account info including email address, prompts, uploaded files, audio recordings when you use voice mode, "
            "and diagnostics via Sentry and Firebase. Prompts and user-generated content may be used to train our generative AI "
            "and large language models unless you opt out in settings. We do not sell your personal information. "
            "Conversation history is retained for 90 days unless you delete your account."
        ),
    },
    {
        "package_name": "com.example.privatenotes",
        "app_name": "VaultNotes Offline (Demo)",
        "developer": "OpenPrivacy Collective",
        "category": "Productivity",
        "version_name": "1.9.4",
        "version_code": 1904,
        "privacy_policy_url": "https://example.org/vaultnotes/privacy",
        "trackers_detected": [],
        "permissions": [
            ("android.permission.USE_BIOMETRIC", True),
        ],
        "policy_text": (
            "VaultNotes stores notes locally on your device. We do not collect contacts, location data, advertising ID, "
            "or browsing history. We do not share your data with third-party advertisers. "
            "We do not use your notes to train AI or machine learning models. You may delete all data at any time by "
            "clearing app storage or deleting your local vault."
        ),
    },
    {
        "package_name": "com.example.fitpulse",
        "app_name": "FitPulse Tracker (Demo)",
        "developer": "FitPulse Health",
        "category": "Health & Fitness",
        "version_name": "5.3.2",
        "version_code": 5320,
        "privacy_policy_url": "https://example.org/fitpulse/privacy",
        "trackers_detected": ["Google Analytics", "Amplitude", "OneSignal"],
        "permissions": [
            ("android.permission.BODY_SENSORS", True),
            ("android.permission.ACTIVITY_RECOGNITION", True),
            ("android.permission.ACCESS_FINE_LOCATION", True),
            ("android.permission.BLUETOOTH_CONNECT", True),
        ],
        "policy_text": (
            "We collect health data, heart rate, workout history, GPS location data during runs, and email address. "
            "We use Amplitude, Google Analytics, and OneSignal for telemetry and push notifications. "
            "We disclose aggregated data to service providers and partners. You can delete your health profile in account settings."
        ),
    },
]

DATA_CATEGORIES = [
    ("location", "Precise or approximate geographic location", True),
    ("contacts", "User address book and contact relationships", True),
    ("health", "Health, fitness, and medical information", True),
    ("biometric", "Fingerprint, face geometry, or voiceprint", True),
    ("financial", "Payment, billing, or banking information", True),
    ("identifiers", "Device ID, Advertising ID, IP address, IMEI", True),
    ("account_info", "Email, phone number, username, name", False),
    ("communications", "SMS, emails, call logs, chat messages", True),
    ("media", "Photos, videos, camera, and audio", True),
    ("browsing_usage", "App activity, telemetry, and browsing history", False),
    ("diagnostics", "Crash logs and performance metrics", False),
    ("user_content", "Prompts, notes, uploaded files", False),
]


def seed_database() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # 1. Seed default demo user
        demo_email = "demo@privacyscope.ai"
        user = db.query(User).filter(User.email == demo_email).first()
        if not user:
            user = User(
                email=demo_email,
                hashed_password=get_password_hash("PrivacyDemo123!"),
                full_name="Security Analyst (Demo)",
                is_active=True,
                is_superuser=False,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        # 2. Seed data categories
        for name, desc, sens in DATA_CATEGORIES:
            if not db.query(DataCategory).filter(DataCategory.name == name).first():
                db.add(DataCategory(name=name, description=desc, is_sensitive=sens))

        # 3. Seed trackers & SDK catalog
        for domain, (name, company, category) in KNOWN_TRACKER_DOMAINS.items():
            if not db.query(Tracker).filter(Tracker.name == name).first():
                db.add(Tracker(
                    name=name,
                    domain=domain,
                    company=company,
                    category=category,
                    description=f"Known {category} SDK operated by {company}.",
                ))
            if not db.query(SDKCatalog).filter(SDKCatalog.sdk_name == name).first():
                db.add(SDKCatalog(
                    sdk_name=name,
                    vendor=company,
                    purpose=category,
                    signature_patterns=[domain],
                ))
        db.commit()

        # 4. Seed demo apps with real policy research & risk assessment
        total_sens = 0
        app_scores = []
        for entry in SAMPLE_APPS:
            app = db.query(App).filter(App.package_name == entry["package_name"]).first()
            if app:
                app_scores.append(app.risk_score or 0.0)
                continue
            app = App(
                package_name=entry["package_name"],
                app_name=entry["app_name"],
                developer=entry["developer"],
                category=entry["category"],
                version_name=entry["version_name"],
                version_code=entry["version_code"],
                is_installed=True,
                privacy_policy_url=entry["privacy_policy_url"],
                trackers_detected=entry["trackers_detected"],
            )
            db.add(app)
            db.flush()

            perm_dicts = []
            for p_name, granted in entry["permissions"]:
                meta = classify_permission(p_name)
                if meta["is_sensitive"]:
                    total_sens += 1
                db.add(Permission(
                    app_id=app.id,
                    permission_name=p_name,
                    permission_group=meta["permission_group"],
                    is_sensitive=meta["is_sensitive"],
                    is_granted=granted,
                    is_runtime=meta["is_runtime"],
                    description=meta["note"],
                ))
                perm_dicts.append({"permission_name": p_name, "is_granted": granted})
            db.commit()

            res = run_policy_research_for_app(
                db=db,
                app=app,
                policy_url=entry["privacy_policy_url"],
                raw_text_override=entry["policy_text"],
            )
            counts = res.get("analysis", {}).get("statement_counts", {})
            risk = calculate_risk_assessment(
                permissions=perm_dicts,
                trackers=app.trackers_detected or [],
                data_collected=app.data_collected or [],
                data_shared=app.data_shared or [],
                has_policy=True,
                has_retention_statement=counts.get("retention", 0) > 0,
                has_deletion_statement=counts.get("deletion", 0) > 0,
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
            db.commit()

        # 5. Seed a demo device, scan, and network events
        device_id = "demo-pixel-8-pro"
        device = db.query(Device).filter(Device.device_id == device_id).first()
        if not device:
            device = Device(
                user_id=user.id,
                device_id=device_id,
                device_name="Pixel 8 Pro (Demo Dataset)",
                os_version="Android 15",
                sdk_version=35,
                manufacturer="Google",
                model="Pixel 8 Pro",
                last_seen_at=datetime.now(timezone.utc),
            )
            db.add(device)
            db.commit()
            db.refresh(device)

            avg_score = round(sum(app_scores) / max(len(app_scores), 1), 2)
            db.add(DeviceScan(
                user_id=user.id,
                device_id=device.id,
                scan_type="full",
                apps_found=len(SAMPLE_APPS),
                sensitive_permissions=total_sens,
                risk_score=avg_score,
                scan_metadata={"source": "seed_demo", "demo_data": True},
            ))
            db.add(ScanHistory(
                user_id=user.id,
                device_id=device.id,
                scan_type="full",
                apps_scanned=len(SAMPLE_APPS),
                findings_count=total_sens,
                risk_score=avg_score,
            ))

            session_id = "demo-vpn-session-001"
            db.add(BehaviorSession(
                user_id=user.id,
                device_id=device.id,
                session_id=session_id,
                duration_seconds=340,
                is_active=False,
                session_metadata={"demo_data": True, "https_inspection": False},
            ))
            for domain, dest, b_sent, b_recv, attrib, conf, is_trk in [
                ("app-measurement.com", "142.250.190.14:443", 4820, 12900, "com.example.socialconnect", 0.72, True),
                ("connect.facebook.net", "157.240.1.35:443", 3100, 9450, "com.example.socialconnect", 0.68, True),
                ("api.amplitude.com", "34.117.59.81:443", 2240, 5120, "com.example.fitpulse", 0.65, True),
                ("cdn.example.org", "104.21.44.12:443", 1024, 24000, "unknown", 0.0, False),
            ]:
                db.add(NetworkEvent(
                    user_id=user.id,
                    device_id=device.id,
                    session_id=session_id,
                    domain=domain,
                    destination=dest,
                    port=443,
                    protocol="TCP/TLS",
                    bytes_sent=b_sent,
                    bytes_received=b_recv,
                    app_attribution=attrib,
                    attribution_confidence=conf,
                    is_tracker=is_trk,
                    event_metadata={"demo_data": True},
                ))
            db.commit()

        print("Seed completed successfully! Demo login: demo@privacyscope.ai / PrivacyDemo123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
