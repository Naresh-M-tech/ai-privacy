"""PrivacyScope AI analysis engine.

Provides structured, evidence-grounded privacy policy analysis using:
- Deterministic NLP sentence classification & taxonomy extraction
- TF-IDF semantic retrieval & extractive summarization (scikit-learn)
- Policy diff / change detection (difflib)
- Optional OpenAI-compatible LLM enhancement when LLM_API_KEY is configured

Every finding explicitly separates evidence_type:
  verified | disclosed | inferred | unknown
"""

import difflib
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import settings

# Personal data category taxonomy with weighted regex patterns
DATA_CATEGORY_PATTERNS: Dict[str, Tuple[bool, List[str]]] = {
    "location": (True, [r"\bprecise location\b", r"\bgps\b", r"\bgeolocation\b", r"\blocation data\b", r"\bcoordinates\b", r"\bcell tower\b", r"\bwi-fi positioning\b"]),
    "contacts": (True, [r"\bcontacts?\b", r"\baddress book\b", r"\bphonebook\b", r"\bcontact list\b"]),
    "health": (True, [r"\bhealth data\b", r"\bmedical\b", r"\bfitness\b", r"\bbiometric\b", r"\bheart rate\b", r"\bworkout\b", r"\bclinical\b"]),
    "biometric": (True, [r"\bbiometrics?\b", r"\bfingerprint\b", r"\bface id\b", r"\bfacial recognition\b", r"\bvoiceprint\b"]),
    "financial": (True, [r"\bpayment\b", r"\bcredit card\b", r"\bbank account\b", r"\bfinancial\b", r"\bbilling\b", r"\btransaction\b"]),
    "identifiers": (True, [r"\badvertising id\b", r"\bdevice id\b", r"\bimei\b", r"\bandroid id\b", r"\bip address\b", r"\bunique identifier\b", r"\bmac address\b"]),
    "account_info": (False, [r"\bemail address\b", r"\bphone number\b", r"\busername\b", r"\bfull name\b", r"\bdate of birth\b", r"\bpassword\b"]),
    "communications": (True, [r"\bmessages?\b", r"\bsms\b", r"\bcall log\b", r"\bemails?\b", r"\bchat history\b", r"\bprivate messages\b"]),
    "media": (True, [r"\bphotos?\b", r"\bvideos?\b", r"\bcamera\b", r"\bmicrophone\b", r"\baudio recordings?\b", r"\bgallery\b"]),
    "browsing_usage": (False, [r"\bbrowsing history\b", r"\bsearch history\b", r"\busage data\b", r"\bapp activity\b", r"\btelemetry\b", r"\binteraction\b", r"\banalytics\b"]),
    "diagnostics": (False, [r"\bcrash logs?\b", r"\bdiagnostics?\b", r"\bperformance data\b", r"\berror reports?\b"]),
    "user_content": (False, [r"\buser[- ]generated content\b", r"\bprompts?\b", r"\binputs?\b", r"\bdocuments?\b", r"\buploaded files?\b"]),
}

STATEMENT_RULES: Dict[str, List[str]] = {
    "collection": [r"\bwe collect\b", r"\bmay collect\b", r"\binformation we gather\b", r"\bpersonal data collected\b", r"\bautomatically collect\b", r"\breceive information\b"],
    "sharing": [r"\bwe share\b", r"\bshare your\b", r"\bdisclose\b", r"\bthird[- ]part(y|ies)\b", r"\badvertising partners?\b", r"\bsell your\b", r"\bservice providers?\b", r"\baffiliates?\b"],
    "retention": [r"\bretain\b", r"\bretention\b", r"\bkeep your\b", r"\bstored for\b", r"\bas long as necessary\b", r"\bperiod of time\b"],
    "deletion": [r"\bdelete your\b", r"\bdeletion\b", r"\berasure\b", r"\bright to be forgotten\b", r"\brequest removal\b", r"\bopt[- ]out\b", r"\bclose your account\b"],
    "ai_training": [r"\btrain(ing)? (our |the )?(ai|ml|machine learning|models?|algorithms?)\b", r"\bimprove (our )?(ai|models?|machine learning)\b", r"\bgenerative ai\b", r"\blarge language model\b", r"\bautomated decision\b", r"\bartificial intelligence\b"],
    "third_party_processor": [r"\bgoogle analytics\b", r"\bfirebase\b", r"\bmeta pixel\b", r"\bfacebook sdk\b", r"\bappsflyer\b", r"\badjust\b", r"\bcrashlytics\b", r"\baws\b", r"\bstripe\b", r"\bcloudflare\b", r"\bmixpanel\b", r"\bamplitude\b", r"\badmob\b", r"\bunity ads\b"],
}

THIRD_PARTY_PROCESSORS = [
    "Google Analytics", "Firebase", "Meta", "Facebook", "AppsFlyer", "Adjust",
    "Crashlytics", "Mixpanel", "Amplitude", "Branch", "AdMob", "Unity Ads",
    "IronSource", "AppLovin", "Stripe", "Cloudflare", "Amazon Web Services",
    "Microsoft Azure", "OpenAI", "Anthropic", "Sentry", "OneSignal", "Braze",
]


def split_sentences(text: str) -> List[str]:
    cleaned = re.sub(r"\s+", " ", (text or "").strip())
    if not cleaned:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\n+", cleaned)
    return [p.strip() for p in parts if len(p.strip()) >= 15]


def extract_data_categories(text: str, source_reference: Optional[str] = None) -> Dict[str, Any]:
    sentences = split_sentences(text)
    found: Dict[str, Dict[str, Any]] = {}
    now = datetime.now(timezone.utc).isoformat()

    for sentence in sentences:
        low = sentence.lower()
        for category, (is_sensitive, patterns) in DATA_CATEGORY_PATTERNS.items():
            matched = [p for p in patterns if re.search(p, low)]
            if matched:
                entry = found.setdefault(category, {
                    "category": category,
                    "is_sensitive": is_sensitive,
                    "evidence_type": "disclosed",
                    "confidence": 0.0,
                    "evidence_snippets": [],
                    "source_reference": source_reference or "inline_text",
                    "processing_timestamp": now,
                    "model_method": "nlp-taxonomy-regex-v1",
                })
                if len(entry["evidence_snippets"]) < 3 and sentence not in entry["evidence_snippets"]:
                    entry["evidence_snippets"].append(sentence[:320])
                entry["confidence"] = round(min(0.95, 0.55 + 0.12 * len(entry["evidence_snippets"]) + 0.08 * len(matched)), 2)

    categories = sorted(found.keys())
    sensitive_categories = [c for c in categories if found[c]["is_sensitive"]]
    return {
        "categories": categories,
        "sensitive_categories": sensitive_categories,
        "details": list(found.values()),
        "method": "nlp-taxonomy-regex-v1",
        "processed_at": now,
    }


def extract_policy_statements(text: str, source_reference: Optional[str] = None) -> List[Dict[str, Any]]:
    sentences = split_sentences(text)
    statements: List[Dict[str, Any]] = []
    now = datetime.now(timezone.utc).isoformat()
    seen = set()

    for idx, sentence in enumerate(sentences):
        low = sentence.lower()
        for stmt_type, patterns in STATEMENT_RULES.items():
            hits = [p for p in patterns if re.search(p, low)]
            if hits:
                key = (stmt_type, sentence[:80].lower())
                if key in seen:
                    continue
                seen.add(key)
                confidence = round(min(0.95, 0.58 + 0.12 * len(hits)), 2)
                # Detect negation on AI training clauses
                category = stmt_type
                if stmt_type == "ai_training" and re.search(r"\b(do not|don't|never|will not|won't|opt[- ]out of)\b", low):
                    category = "ai_training_restricted"
                statements.append({
                    "statement_type": stmt_type,
                    "category": category,
                    "statement_text": sentence[:500],
                    "explanation": f"Detected {stmt_type.replace('_', ' ')} disclosure statement.",
                    "evidence_text": sentence[:500],
                    "source_reference": f"{source_reference or 'policy'}#sentence-{idx + 1}",
                    "confidence": confidence,
                    "evidence_type": "disclosed",
                    "processing_timestamp": now,
                    "model_method": "nlp-statement-classifier-v1",
                })
    return statements


def identify_third_party_processors(text: str) -> List[str]:
    low = (text or "").lower()
    return [proc for proc in THIRD_PARTY_PROCESSORS if proc.lower() in low]


def detect_ai_training_disclosure(text: str) -> Dict[str, Any]:
    stmts = [s for s in extract_policy_statements(text) if s["statement_type"] == "ai_training"]
    if not stmts:
        return {
            "disclosed": False,
            "status": "unknown",
            "explanation": "No explicit AI model training or machine-learning disclosure found in the analyzed text.",
            "evidence": [],
        }
    restricted = [s for s in stmts if s["category"] == "ai_training_restricted"]
    permissive = [s for s in stmts if s["category"] == "ai_training"]
    if permissive and not restricted:
        status = "training_disclosed"
        disclosed = True
        explanation = "Policy includes language indicating user data or content may be used to train or improve AI/ML models."
    elif restricted and not permissive:
        status = "training_restricted"
        disclosed = False
        explanation = "Policy explicitly states data is not used to train AI/ML models or provides an opt-out."
    else:
        status = "mixed_disclosure"
        disclosed = True
        explanation = "Policy contains both AI training disclosures and opt-out/restriction statements. Review carefully."
    return {
        "disclosed": disclosed,
        "status": status,
        "explanation": explanation,
        "evidence": [s["evidence_text"] for s in stmts[:4]],
    }


def summarize_text_extractive(text: str, max_sentences: int = 4) -> str:
    sentences = split_sentences(text)
    if not sentences:
        return "No readable privacy policy text was available to summarize."
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=500)
        matrix = vectorizer.fit_transform(sentences)
        scores = matrix.sum(axis=1).A1
        # Boost privacy-relevant sentences slightly
        keywords = ("collect", "share", "retain", "delete", "third", "location", "train", "ai", "sell", "advertis")
        boosted = [
            float(scores[i]) * (1.25 if any(k in sentences[i].lower() for k in keywords) else 1.0)
            for i in range(len(sentences))
        ]
        top_idx = sorted(sorted(range(len(sentences)), key=lambda i: boosted[i], reverse=True)[:max_sentences])
        return " ".join(sentences[i] for i in top_idx)
    except Exception:
        return " ".join(sentences[:max_sentences])


def semantic_search_policy(text: str, question: str, top_k: int = 3) -> List[Dict[str, Any]]:
    sentences = split_sentences(text)
    if not sentences or not question.strip():
        return []
    try:
        vectorizer = TfidfVectorizer(stop_words="english")
        corpus = sentences + [question]
        tfidf = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(tfidf[-1], tfidf[:-1]).flatten()
        ranked = sims.argsort()[::-1][:top_k]
        results = []
        for idx in ranked:
            score = float(sims[idx])
            if score <= 0.01:
                continue
            results.append({
                "sentence": sentences[idx][:400],
                "score": round(score, 3),
                "sentence_index": int(idx) + 1,
            })
        return results
    except Exception:
        return []


def detect_policy_changes(old_text: str, new_text: str) -> Dict[str, Any]:
    old_sents = split_sentences(old_text)
    new_sents = split_sentences(new_text)
    diff = list(difflib.unified_diff(old_sents, new_sents, lineterm="", n=1))
    added = [line[1:].strip() for line in diff if line.startswith("+") and not line.startswith("+++")]
    removed = [line[1:].strip() for line in diff if line.startswith("-") and not line.startswith("---")]
    return {
        "changed": bool(added or removed),
        "added_count": len(added),
        "removed_count": len(removed),
        "added_samples": added[:10],
        "removed_samples": removed[:10],
    }


def _call_gemini(prompt: str, max_tokens: int = 350) -> Optional[str]:
    if not settings.LLM_API_KEY:
        return None
    model = settings.LLM_MODEL or "gemini-3.5-flash-lite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens},
    }
    try:
        import httpx

        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, params={"key": settings.LLM_API_KEY}, json=payload)
            if resp.status_code != 200:
                return None
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            text_out = "".join(p.get("text", "") for p in parts).strip()
            return text_out or None
    except Exception:
        return None


def _try_llm_summary(text: str) -> Optional[str]:
    provider = settings.LLM_PROVIDER.lower()
    if not settings.LLM_API_KEY or provider not in ("openai", "gemini"):
        return None
    prompt = (
        "Summarize this mobile app privacy policy concisely in 4 bullet points covering: "
        "1) data collection, 2) third-party sharing, 3) retention & deletion, and 4) AI model training. "
        "Only state facts explicitly written in the text; do not speculate.\n\n"
        f"Policy text:\n{text[:12000]}"
    )
    if provider == "gemini":
        return _call_gemini(prompt, max_tokens=350)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.LLM_API_KEY)
        resp = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": "Only state what is explicitly written in the privacy policy."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=300,
        )
        return resp.choices[0].message.content
    except Exception:
        return None


def _try_llm_rag_answer(question: str, context_snippets: List[str]) -> Optional[str]:
    provider = settings.LLM_PROVIDER.lower()
    if not settings.LLM_API_KEY or provider not in ("openai", "gemini"):
        return None
    context = "\n".join(f"- {s}" for s in context_snippets)
    prompt = (
        "Answer the privacy question strictly using ONLY the excerpt sentences below. "
        "If the excerpts do not answer the question, say 'Insufficient evidence in the provided policy text.'\n\n"
        f"Excerpts:\n{context}\n\nQuestion: {question}"
    )
    if provider == "gemini":
        return _call_gemini(prompt, max_tokens=200)
    try:
        from openai import OpenAI
        client = OpenAI(api_key=settings.LLM_API_KEY)
        resp = client.chat.completions.create(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": "Answer strictly from the provided policy excerpts."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
            max_tokens=200,
        )
        return resp.choices[0].message.content
    except Exception:
        return None


def analyze_policy_text(text: str, source_reference: Optional[str] = None) -> Dict[str, Any]:
    """Run complete structured privacy policy analysis pipeline on raw/normalized text."""
    now = datetime.now(timezone.utc).isoformat()
    llm_summary = _try_llm_summary(text)
    summary = llm_summary or summarize_text_extractive(text, max_sentences=4)
    method = f"llm-{settings.LLM_MODEL}+nlp-taxonomy-v1" if llm_summary else "tfidf-extractive+nlp-taxonomy-v1"

    cat_result = extract_data_categories(text, source_reference=source_reference)
    statements = extract_policy_statements(text, source_reference=source_reference)
    ai_disclosure = detect_ai_training_disclosure(text)
    processors = identify_third_party_processors(text)

    findings: List[Dict[str, Any]] = []
    for stmt in statements[:25]:
        findings.append({
            "category": stmt["statement_type"],
            "explanation": stmt["explanation"],
            "evidence_text": stmt["evidence_text"],
            "source_reference": stmt["source_reference"],
            "confidence": stmt["confidence"],
            "evidence_type": stmt["evidence_type"],
            "processing_timestamp": now,
            "model_method": stmt["model_method"],
        })

    if ai_disclosure["status"] == "unknown":
        findings.append({
            "category": "ai_training",
            "explanation": ai_disclosure["explanation"],
            "evidence_text": None,
            "source_reference": source_reference or "policy",
            "confidence": 0.4,
            "evidence_type": "unknown",
            "processing_timestamp": now,
            "model_method": "nlp-statement-classifier-v1",
        })

    counts = {
        "collection": sum(1 for s in statements if s["statement_type"] == "collection"),
        "sharing": sum(1 for s in statements if s["statement_type"] == "sharing"),
        "retention": sum(1 for s in statements if s["statement_type"] == "retention"),
        "deletion": sum(1 for s in statements if s["statement_type"] == "deletion"),
        "ai_training": sum(1 for s in statements if s["statement_type"] == "ai_training"),
    }

    return {
        "summary": summary,
        "data_categories": cat_result["categories"],
        "sensitive_categories": cat_result["sensitive_categories"],
        "category_details": cat_result["details"],
        "statements": statements,
        "statement_counts": counts,
        "third_party_processors": processors,
        "ai_training": ai_disclosure,
        "findings": findings,
        "source_reference": source_reference or "inline_text",
        "method": method,
        "processed_at": now,
    }


def answer_privacy_question(text: str, question: str, source_reference: Optional[str] = None) -> Dict[str, Any]:
    """Evidence-grounded RAG Q&A over a privacy policy document."""
    matches = semantic_search_policy(text, question, top_k=3)
    if not matches:
        return {
            "question": question,
            "answer": "Insufficient evidence in the provided policy text to answer this question.",
            "evidence_type": "unknown",
            "confidence": 0.0,
            "citations": [],
            "model_method": "tfidf-rag-v1",
        }
    llm_answer = _try_llm_rag_answer(question, [m["sentence"] for m in matches])
    answer = llm_answer or " ".join(m["sentence"] for m in matches[:2])
    method = f"llm-{settings.LLM_MODEL}+tfidf-rag-v1" if llm_answer else "tfidf-rag-v1"
    top_score = matches[0]["score"]
    return {
        "question": question,
        "answer": answer,
        "evidence_type": "disclosed",
        "confidence": round(min(0.95, max(0.35, top_score + 0.3)), 2),
        "citations": [
            {
                "text": m["sentence"],
                "similarity": m["score"],
                "source_reference": f"{source_reference or 'policy'}#sentence-{m['sentence_index']}",
            }
            for m in matches
        ],
        "model_method": method,
    }
