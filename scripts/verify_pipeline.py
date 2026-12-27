"""End-to-end live HTTP verification script against running FastAPI backend."""

import sys
import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=15, trust_env=False) as c:
        h = c.get("/health/ready")
        print("Health:", h.status_code, repr(h.text[:200]))
        assert h.status_code == 200

        login = c.post(
            "/api/v1/auth/login",
            json={"email": "demo@privacyscope.ai", "password": "PrivacyDemo123!"},
        )
        print("Login:", login.status_code)
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        me = c.get("/api/v1/auth/me", headers=headers)
        print("Me:", me.status_code, me.json()["email"])
        assert me.status_code == 200

        apps = c.get("/api/v1/apps")
        print("Apps count:", len(apps.json()))
        assert apps.status_code == 200 and len(apps.json()) >= 1

        search = c.get("/api/v1/apps/search", params={"q": "Nova"})
        print("Search 'Nova':", search.status_code, [a["app_name"] for a in search.json()])
        assert search.status_code == 200

        trackers = c.get("/api/v1/intelligence/trackers")
        print("Trackers count:", len(trackers.json()))
        assert trackers.status_code == 200

        ai = c.post(
            "/api/v1/ai/policy-analysis",
            json={"policy_text": "We collect GPS location and may train AI models on user prompts. Delete anytime."},
        )
        print("AI categories:", ai.json()["data_categories"], "AI training:", ai.json()["ai_training"]["status"])
        assert ai.status_code == 200

        print("ALL LIVE PIPELINE CHECKS PASSED!")


if __name__ == "__main__":
    main()
