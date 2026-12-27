"""AI privacy analysis endpoints backed by NLP/TF-IDF + optional LLM engine."""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.engine import (
    analyze_policy_text,
    answer_privacy_question,
    extract_data_categories,
    summarize_text_extractive,
)
from app.database.session import get_db
from app.models.app import App
from app.models.others import AIAnalysis
from app.models.policy import PrivacyPolicy
from app.research.pipeline import fetch_policy_document, run_policy_research_for_app
from app.schemas import (
    AppCompareRequest,
    DataCategoryExtraction,
    PolicyAnalysisRequest,
    PrivacyQuestionRequest,
    PrivacySummaryRequest,
)

router = APIRouter(tags=["ai"])


@router.post("/policy-analysis")
def policy_analysis(payload: PolicyAnalysisRequest, db: Session = Depends(get_db)):
    if not payload.policy_text and not payload.policy_url:
        raise HTTPException(status_code=400, detail="Provide either policy_text or policy_url")

    app_obj = None
    if payload.app_id:
        try:
            uid = uuid.UUID(str(payload.app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        app_obj = db.query(App).filter(App.id == uid).first()
        if not app_obj:
            raise HTTPException(status_code=404, detail="App not found")

    if app_obj:
        research = run_policy_research_for_app(
            db=db,
            app=app_obj,
            policy_url=payload.policy_url,
            raw_text_override=payload.policy_text,
        )
        if research["status"] == "failed":
            raise HTTPException(status_code=502, detail=f"Failed to fetch policy: {research.get('error')}")
        result = research["analysis"]
    else:
        text = payload.policy_text
        ref = payload.policy_url or "inline_text"
        if not text and payload.policy_url:
            try:
                fetched = fetch_policy_document(payload.policy_url)
                text = fetched["normalized_text"]
                ref = fetched["url"]
            except Exception as exc:
                raise HTTPException(status_code=502, detail=f"Failed to fetch policy URL: {exc}")
        result = analyze_policy_text(text or "", source_reference=ref)

    db.add(AIAnalysis(
        app_id=app_obj.id if app_obj else None,
        analysis_type="policy_analysis",
        result=result,
        model_used=result.get("method"),
        confidence=0.82 if result.get("findings") else 0.4,
    ))
    db.commit()
    return result


@router.post("/data-category-extraction")
def data_category_extraction(payload: DataCategoryExtraction):
    return extract_data_categories(payload.policy_text, source_reference=payload.source_reference)


@router.post("/privacy-summary")
def privacy_summary(payload: PrivacySummaryRequest):
    if not payload.policy_text and not payload.policy_url:
        raise HTTPException(status_code=400, detail="Provide either policy_text or policy_url")
    text = payload.policy_text
    ref = payload.policy_url or "inline_text"
    if not text and payload.policy_url:
        try:
            fetched = fetch_policy_document(payload.policy_url)
            text = fetched["normalized_text"]
            ref = fetched["url"]
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Failed to fetch policy URL: {exc}")
    summary = summarize_text_extractive(text or "", max_sentences=4)
    return {
        "policy_url": ref,
        "summary": summary,
        "method": "tfidf-extractive-v1",
    }


@router.post("/question")
def ask_privacy_question(payload: PrivacyQuestionRequest, db: Session = Depends(get_db)):
    text = payload.policy_text or ""
    ref = "inline_text"
    if not text and payload.app_id:
        try:
            uid = uuid.UUID(str(payload.app_id))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid app_id format")
        policy = (
            db.query(PrivacyPolicy)
            .filter(PrivacyPolicy.app_id == uid, PrivacyPolicy.crawl_status == "completed")
            .order_by(PrivacyPolicy.fetched_at.desc())
            .first()
        )
        if not policy or not policy.normalized_text:
            raise HTTPException(status_code=404, detail="No analyzed policy found for this app")
        text = policy.normalized_text
        ref = policy.source_url
    if not text:
        raise HTTPException(status_code=400, detail="Provide policy_text or an app_id with an analyzed policy")
    return answer_privacy_question(text, payload.question, source_reference=ref)


@router.post("/compare-apps")
def compare_apps(payload: AppCompareRequest, db: Session = Depends(get_db)):
    uuids = []
    for raw_id in payload.app_ids:
        try:
            uuids.append(uuid.UUID(str(raw_id)))
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid app_id: {raw_id}")

    apps = db.query(App).filter(App.id.in_(uuids)).all()
    if len(apps) < 2:
        raise HTTPException(status_code=404, detail="At least two valid apps are required for comparison")

    items = []
    for a in apps:
        items.append({
            "id": str(a.id),
            "package_name": a.package_name,
            "app_name": a.app_name,
            "developer": a.developer,
            "category": a.category,
            "risk_score": a.risk_score or 0.0,
            "data_collected": a.data_collected or [],
            "data_shared": a.data_shared or [],
            "trackers_detected": a.trackers_detected or [],
            "ai_training_disclosed": a.ai_training_disclosed,
            "has_policy_url": bool(a.privacy_policy_url),
        })

    items.sort(key=lambda x: x["risk_score"])
    lowest = items[0]
    highest = items[-1]

    all_categories = sorted(set(c for i in items for c in i["data_collected"]))
    shared_categories = sorted(set(c for c in all_categories if all(c in i["data_collected"] for i in items)))

    return {
        "apps": items,
        "summary": (
            f"Lowest observed exposure: {lowest['app_name']} ({lowest['risk_score']}/100). "
            f"Highest observed exposure: {highest['app_name']} ({highest['risk_score']}/100)."
        ),
        "common_data_collected": shared_categories,
        "all_data_collected": all_categories,
        "ai_training_apps": [i["app_name"] for i in items if i["ai_training_disclosed"]],
        "note": "Scores reflect available evidence and disclosures; missing data does not imply malice.",
    }
