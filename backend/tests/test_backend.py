"""Comprehensive unit & integration test suite for PrivacyScope AI backend."""

import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure isolated test DB before importing app
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name}"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-for-pytest-only"
os.environ["APP_ENV"] = "test"

from app.database.base import Base  # noqa: E402
from app.database.session import get_db  # noqa: E402
import app.models  # noqa: F401, E402
from app.main import app  # noqa: E402
from app.ai.engine import (  # noqa: E402
    analyze_policy_text,
    answer_privacy_question,
    detect_policy_changes,
    extract_data_categories,
)
from app.risk_engine.engine import calculate_risk_assessment, classify_permission  # noqa: E402
from app.research.pipeline import match_tracker_domain  # noqa: E402

engine = create_engine(
    os.environ["DATABASE_URL"],
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    try:
        os.unlink(_tmp.name)
    except OSError:
        pass


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _register_and_headers(client: TestClient, email: str, password: str = "StrongPass123!"):
    resp = client.post("/api/v1/auth/register", json={"email": email, "password": password, "full_name": "Tester"})
    if resp.status_code == 400:
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code in (200, 201), resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data


def test_health_endpoints(client: TestClient):
    assert client.get("/health").status_code == 200
    assert client.get("/health/live").status_code == 200
    r = client.get("/health/ready")
    assert r.status_code == 200
    assert r.json()["database"] == "connected"
    assert client.get("/api/v1/health").status_code == 200


def test_auth_lifecycle(client: TestClient):
    # Unauthenticated /me fails
    assert client.get("/api/v1/auth/me").status_code == 401

    headers, tokens = _register_and_headers(client, "alice@example.com")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    refreshed = client.post("/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()


def test_full_android_scan_to_report_pipeline(client: TestClient):
    headers, _ = _register_and_headers(client, "scanner@example.com")

    # 1. Register device
    dev = client.post(
        "/api/v1/devices/register",
        headers=headers,
        json={
            "device_id": "test-android-001",
            "device_name": "Test Phone",
            "os_version": "Android 15",
            "sdk_version": 35,
            "manufacturer": "Google",
            "model": "Pixel",
        },
    )
    assert dev.status_code == 200, dev.text

    # 2. Submit scan with discovered apps & permissions
    scan = client.post(
        "/api/v1/scans",
        headers=headers,
        json={
            "device_id": "test-android-001",
            "scan_type": "full",
            "apps": [
                {
                    "package_name": "com.test.alpha",
                    "app_name": "Alpha App",
                    "developer": "Alpha Inc",
                    "category": "Social",
                    "version_name": "1.0.0",
                    "permissions": [
                        {"permission_name": "android.permission.ACCESS_FINE_LOCATION", "is_granted": True},
                        {"permission_name": "android.permission.CAMERA", "is_granted": True},
                        {"permission_name": "android.permission.INTERNET", "is_granted": True},
                    ],
                },
                {
                    "package_name": "com.test.beta",
                    "app_name": "Beta Notes",
                    "developer": "Beta Org",
                    "category": "Productivity",
                    "version_name": "2.1.0",
                    "permissions": [],
                },
            ],
        },
    )
    assert scan.status_code == 200, scan.text
    scan_data = scan.json()
    assert scan_data["apps_found"] == 2
    assert scan_data["sensitive_permissions"] == 2

    # 3. Search apps (verifies /search is NOT shadowed by /{app_id})
    search_resp = client.get("/api/v1/apps/search", params={"q": "Alpha"})
    assert search_resp.status_code == 200
    assert any(a["package_name"] == "com.test.alpha" for a in search_resp.json())
    alpha_id = [a["id"] for a in search_resp.json() if a["package_name"] == "com.test.alpha"][0]

    beta_resp = client.get("/api/v1/apps/search", params={"q": "Beta"})
    beta_id = beta_resp.json()[0]["id"]

    # 4. Run AI policy analysis & persist findings for Alpha
    ai_resp = client.post(
        "/api/v1/ai/policy-analysis",
        json={
            "app_id": alpha_id,
            "policy_text": (
                "We collect your precise location, email address, and contacts. "
                "We share data with third-party advertising partners via Google Analytics. "
                "We may use uploaded content to train our AI models. "
                "You may request deletion of your account at any time."
            ),
        },
    )
    assert ai_resp.status_code == 200, ai_resp.text
    ai_data = ai_resp.json()
    assert "location" in ai_data["data_categories"]
    assert ai_data["ai_training"]["disclosed"] is True
    assert len(ai_data["findings"]) > 0

    # 5. Ask RAG privacy question
    qa = client.post(
        "/api/v1/ai/question",
        json={"app_id": alpha_id, "question": "Do you train AI models with my data?"},
    )
    assert qa.status_code == 200
    assert qa.json()["evidence_type"] == "disclosed"
    assert len(qa.json()["citations"]) >= 1

    # 6. Risk assessment & history ordering (verifies /history is NOT shadowed)
    risk = client.post("/api/v1/risk/assess", json={"app_id": alpha_id})
    assert risk.status_code == 200
    assert risk.json()["score"] > 0

    hist = client.get("/api/v1/risk/history", params={"app_id": alpha_id})
    assert hist.status_code == 200
    assert len(hist.json()) >= 1

    # 7. Compare apps
    comp = client.post("/api/v1/ai/compare-apps", json={"app_ids": [alpha_id, beta_id]})
    assert comp.status_code == 200
    assert len(comp.json()["apps"]) == 2

    # 8. Generate report & export Markdown
    rep = client.post("/api/v1/reports/generate", headers=headers, json={"app_id": alpha_id})
    assert rep.status_code == 200
    rep_id = rep.json()["id"]
    md = client.get(f"/api/v1/reports/{rep_id}/export/markdown", headers=headers)
    assert md.status_code == 200
    assert "Alpha App" in md.text

    # 9. Cross-user isolation on device deletion
    other_headers, _ = _register_and_headers(client, "bob@example.com")
    assert client.delete("/api/v1/devices/test-android-001", headers=other_headers).status_code == 404


def test_monitoring_sessions_and_tracker_matching(client: TestClient):
    headers, _ = _register_and_headers(client, "monitor@example.com")
    client.post("/api/v1/devices/register", headers=headers, json={"device_id": "mon-dev-1"})

    s = client.post("/api/v1/monitoring/sessions", headers=headers, json={"device_id": "mon-dev-1"})
    assert s.status_code == 200
    sid = s.json()["session_id"]

    ev = client.post(
        "/api/v1/monitoring/events",
        headers=headers,
        json={"session_id": sid, "domain": "app-measurement.com", "bytes_sent": 512, "bytes_received": 2048},
    )
    assert ev.status_code == 200
    assert ev.json()["is_tracker"] is True
    assert ev.json()["app_attribution"] == "unknown"

    stop = client.post("/api/v1/monitoring/sessions/stop", headers=headers, json={"session_id": sid})
    assert stop.status_code == 200
    assert stop.json()["is_active"] is False


def test_permission_analyze_endpoint(client: TestClient):
    r = client.post(
        "/api/v1/permissions/analyze",
        json={
            "package_name": "com.unknown.app",
            "permissions": ["android.permission.ACCESS_BACKGROUND_LOCATION", "android.permission.INTERNET"],
            "granted_permissions": ["android.permission.ACCESS_BACKGROUND_LOCATION"],
        },
    )
    assert r.status_code == 200
    assert r.json()["sensitive_permissions"] == 1
    assert "not proven" in r.json()["note"].lower()


def test_unit_ai_and_risk_engine_rules():
    cats = extract_data_categories("We collect biometric fingerprints, GPS location, and credit card payments.")
    assert "biometric" in cats["categories"]
    assert "location" in cats["categories"]
    assert "financial" in cats["categories"]

    diff = detect_policy_changes("We do not sell data.", "We share data with ad partners.")
    assert diff["changed"] is True

    perm = classify_permission("android.permission.ACCESS_BACKGROUND_LOCATION")
    assert perm["is_sensitive"] is True
    assert perm["is_background_capable"] is True

    # Missing policy must NOT produce high/critical malicious score
    empty_risk = calculate_risk_assessment()
    assert empty_risk["score"] < 25
    assert empty_risk["category"] == "low"
    assert empty_risk["evidence_coverage"] == 0.0

    assert match_tracker_domain("connect.facebook.net")["company"] == "Meta"
    assert match_tracker_domain("example.internal") is None

    ai = analyze_policy_text("We do not use your messages to train our AI models.")
    assert ai["ai_training"]["status"] == "training_restricted"

    qa_empty = answer_privacy_question("Short unrelated text about colors.", "Do you collect GPS?")
    assert qa_empty["evidence_type"] == "unknown"
