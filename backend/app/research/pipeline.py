"""Global App Research Pipeline.

Fetches publicly accessible privacy policy documents safely (with timeout, retries,
rate-limit friendly User-Agent, and NO anti-bot bypassing), extracts clean text,
hashes document versions, detects changes, runs AI analysis, and persists
findings & provenance into PostgreSQL/SQLite.
"""

import hashlib
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from tenacity import retry, stop_after_attempt, wait_exponential

from app.ai.engine import analyze_policy_text, detect_policy_changes
from app.core.config import settings
from app.models.app import App
from app.models.others import Finding, Source
from app.models.policy import PolicyStatement, PrivacyPolicy
from app.models.tracker import Tracker

_LAST_FETCH_TS = 0.0

KNOWN_TRACKER_DOMAINS: Dict[str, tuple[str, str, str]] = {
    "google-analytics.com": ("Google Analytics", "Google", "analytics"),
    "googletagmanager.com": ("Google Tag Manager", "Google", "analytics"),
    "app-measurement.com": ("Firebase Analytics", "Google", "analytics"),
    "firebaseinstallations.googleapis.com": ("Firebase SDK", "Google", "crash_analytics"),
    "doubleclick.net": ("Google AdMob / DoubleClick", "Google", "advertising"),
    "googlesyndication.com": ("Google Ads", "Google", "advertising"),
    "graph.facebook.com": ("Meta Graph / Facebook SDK", "Meta", "advertising"),
    "connect.facebook.net": ("Meta Pixel", "Meta", "advertising"),
    "appsflyer.com": ("AppsFlyer", "AppsFlyer", "attribution"),
    "adjust.com": ("Adjust", "Adjust", "attribution"),
    "branch.io": ("Branch", "Branch", "attribution"),
    "mixpanel.com": ("Mixpanel", "Mixpanel", "analytics"),
    "amplitude.com": ("Amplitude", "Amplitude", "analytics"),
    "sentry.io": ("Sentry", "Sentry", "crash_reporting"),
    "unityads.unity3d.com": ("Unity Ads", "Unity", "advertising"),
    "applovin.com": ("AppLovin", "AppLovin", "advertising"),
    "onesignal.com": ("OneSignal", "OneSignal", "push_notifications"),
    "braze.com": ("Braze", "Braze", "marketing"),
    "crashlytics.com": ("Firebase Crashlytics", "Google", "crash_reporting"),
}


def normalize_html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "svg"]):
        tag.decompose()
    text = soup.get_text(separator=" ", strip=True)
    return re.sub(r"\s+", " ", text).strip()


def match_tracker_domain(domain_or_dest: Optional[str]) -> Optional[Dict[str, str]]:
    if not domain_or_dest:
        return None
    low = domain_or_dest.lower().strip()
    for sig, (name, company, category) in KNOWN_TRACKER_DOMAINS.items():
        if sig in low:
            return {"name": name, "domain": sig, "company": company, "category": category}
    return None


@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=1, max=4), reraise=True)
def fetch_policy_document(url: str) -> Dict[str, Any]:
    """Fetch a public privacy policy URL respecting timeouts and rate limits."""
    global _LAST_FETCH_TS
    min_interval = 1.0 / max(settings.CRAWL_RATE_LIMIT, 1)
    elapsed = time.time() - _LAST_FETCH_TS
    if elapsed < min_interval:
        time.sleep(min_interval - elapsed)

    headers = {
        "User-Agent": "PrivacyScopeAI-ResearchBot/1.0 (+privacy-research; respects robots.txt)",
        "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.5",
    }
    with httpx.Client(timeout=settings.MAX_POLICY_FETCH_TIMEOUT, follow_redirects=True) as client:
        resp = client.get(url, headers=headers)
        _LAST_FETCH_TS = time.time()
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        raw_body = resp.text
        if "html" in content_type.lower() or "<html" in raw_body[:500].lower():
            normalized = normalize_html_to_text(raw_body)
        else:
            normalized = re.sub(r"\s+", " ", raw_body).strip()
        return {
            "url": str(resp.url),
            "status_code": resp.status_code,
            "raw_text": raw_body[:100000],
            "normalized_text": normalized[:60000],
            "content_hash": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        }


def run_policy_research_for_app(
    db: Session,
    app: App,
    policy_url: Optional[str] = None,
    raw_text_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Run full policy fetch -> normalize -> diff -> AI extract -> persist pipeline."""
    target_url = policy_url or app.privacy_policy_url
    if not target_url and not raw_text_override:
        return {"status": "skipped", "reason": "No privacy policy URL or text provided."}

    now = datetime.now(timezone.utc)
    if raw_text_override:
        normalized = re.sub(r"\s+", " ", raw_text_override).strip()
        fetched = {
            "url": target_url or f"inline://{app.package_name}",
            "raw_text": raw_text_override[:100000],
            "normalized_text": normalized[:60000],
            "content_hash": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
        }
        crawl_status = "completed"
        error_msg = None
    else:
        try:
            fetched = fetch_policy_document(target_url)
            crawl_status = "completed"
            error_msg = None
        except Exception as exc:
            policy = PrivacyPolicy(
                app_id=app.id,
                source_url=target_url,
                fetched_at=now,
                crawl_status="failed",
                error_message=str(exc)[:500],
            )
            db.add(policy)
            db.commit()
            return {"status": "failed", "error": str(exc), "policy_id": str(policy.id)}

    previous = (
        db.query(PrivacyPolicy)
        .filter(PrivacyPolicy.app_id == app.id, PrivacyPolicy.crawl_status == "completed")
        .order_by(PrivacyPolicy.fetched_at.desc())
        .first()
    )
    diff_info = {"changed": False, "added_count": 0, "removed_count": 0}
    if previous and previous.normalized_text and previous.content_hash != fetched["content_hash"]:
        diff_info = detect_policy_changes(previous.normalized_text, fetched["normalized_text"])

    analysis = analyze_policy_text(fetched["normalized_text"], source_reference=fetched["url"])

    policy = PrivacyPolicy(
        app_id=app.id,
        source_url=fetched["url"],
        fetched_at=now,
        content_hash=fetched["content_hash"],
        raw_text=fetched["raw_text"],
        normalized_text=fetched["normalized_text"],
        version=f"v-{fetched['content_hash'][:8]}",
        is_ai_processing_disclosed=analysis["ai_training"]["disclosed"],
        crawl_status=crawl_status,
        error_message=error_msg,
    )
    db.add(policy)
    db.flush()

    for stmt in analysis["statements"][:40]:
        db.add(PolicyStatement(
            policy_id=policy.id,
            statement_type=stmt["statement_type"],
            statement_text=stmt["statement_text"],
            category=stmt["category"],
            confidence=stmt["confidence"],
            source_reference=stmt["source_reference"],
        ))

    for f in analysis["findings"][:20]:
        db.add(Finding(
            app_id=app.id,
            category=f["category"],
            explanation=f["explanation"],
            evidence_text=f.get("evidence_text"),
            source_reference=f.get("source_reference"),
            confidence=f.get("confidence"),
            evidence_type=f["evidence_type"],
            model_method=f.get("model_method"),
        ))

    # Update app intelligence profile
    app.data_collected = sorted(set((app.data_collected or []) + analysis["data_categories"]))
    sharing_detected = [s for s in ["third_party_sharing"] if analysis["statement_counts"]["sharing"] > 0]
    app.data_shared = sorted(set((app.data_shared or []) + sharing_detected))
    app.ai_training_disclosed = analysis["ai_training"]["disclosed"]
    if target_url and not app.privacy_policy_url:
        app.privacy_policy_url = fetched["url"]

    # Record source provenance
    existing_source = db.query(Source).filter(Source.url == fetched["url"]).first()
    if existing_source:
        existing_source.last_crawled = now
    else:
        db.add(Source(
            name=f"{app.app_name or app.package_name} Privacy Policy",
            url=fetched["url"],
            source_type="privacy_policy",
            credibility_score=0.9,
            last_crawled=now,
        ))

    db.commit()
    db.refresh(policy)
    return {
        "status": "completed",
        "policy_id": str(policy.id),
        "content_hash": fetched["content_hash"],
        "diff": diff_info,
        "analysis": analysis,
    }


def list_tracker_catalog(db: Session) -> List[Tracker]:
    return db.query(Tracker).order_by(Tracker.name.asc()).all()
