# PrivacyScope AI

AI-Powered Mobile Application Privacy Intelligence, Data Collection Analysis, and Behavioral Monitoring Platform.

## Verified Build & Test Status

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Backend starts successfully | Verified | Uvicorn served `/health/ready` → `200 {"status":"ready","database":"connected"}` |
| Database connectivity & schema | Verified | SQLAlchemy dialect-agnostic GUID/JSON types; SQLite local DB seeded; Postgres/Supabase ready |
| Backend unit & integration tests | Verified | `pytest`: **6 passed** (auth, scan ingestion, AI, RAG Q&A, risk, comparison, reports, monitoring, cross-user isolation) |
| Backend lint | Verified | `ruff check app tests`: **All checks passed** |
| Live API pipeline script | Verified | `scripts/verify_pipeline.py`: Health, Login, `/me`, Apps, Search, Trackers (19), AI analysis all `200` |
| Web dashboard typecheck & build | Verified | `tsc --noEmit` passed; `vite build` succeeded |
| Web dashboard tests | Verified | `vitest`: **2 passed** |
| Android unit tests | Verified | `testDebugUnitTest`: **4 passed** (`PrivacyRiskEngineTest`) |
| Android Debug APK | Verified | `android-app/app/build/outputs/apk/debug/app-debug.apk` generated via Gradle 8.13 + AGP 8.13.1 |
| Emulator / physical device install | Not verified | No device/emulator attached during this session |
| Cloud deployment (Render / Supabase / Vercel) | Config ready | `render.yaml`, `vercel.json`, Alembic migrations, and `.github/workflows/ci.yml` included; requires your cloud credentials |
| Signed release APK | Pending credentials | Supply a private keystore; never commit signing secrets |

## Repository Structure

```
PrivacyScopeAI/
  android-app/          # Native Kotlin + Jetpack Compose app (17 screens, VPNService, SQLite, OkHttp)
  backend/              # FastAPI + SQLAlchemy + Alembic + AI/NLP + Risk Engine + Research Pipeline + Reports
  web-dashboard/        # React + TypeScript + Vite + Tailwind dark cybersecurity dashboard (14 pages)
  research-data/        # Reference tracker/SDK signatures
  scripts/              # Live end-to-end API verification script
  docs/                 # Architecture, API, deployment, APK install, testing, security limitations
  .github/workflows/    # GitHub Actions CI pipeline
  docker-compose.yml    # Local Postgres + Redis + Backend + Web stack
  render.yaml           # Render backend deployment blueprint
```

## Quick Start

### Backend (FastAPI)
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.database.seed
.\.venv\Scripts\uvicorn.exe app.main:app --reload
```
API docs: http://localhost:8000/docs  
Seeded demo login (development only): `demo@privacyscope.ai` / `PrivacyDemo123!`

### Web Dashboard (React + Vite)
```powershell
cd web-dashboard
npm install
npm run dev
```
Dashboard: http://localhost:5173

### Android APK Installation
```bash
adb install -r android-app/app/build/outputs/apk/debug/app-debug.apk
adb shell am start -n com.privacyscope.android/.MainActivity
```

## Key Security Principles
- Permissions indicate technical capability — they do NOT prove data collection.
- Missing policy disclosures reduce `evidence_coverage` instead of assuming malice.
- `PrivacyVpnService` inspects IP header metadata only; encrypted HTTPS payloads are never inspected.
- Unknown network app attribution is explicitly labeled `unknown`.
- No external LLM API key is required (`LLM_PROVIDER=none` uses TF-IDF extractive NLP + structured taxonomy). Set `LLM_PROVIDER=openai` and `LLM_API_KEY` to enable LLM summarization.

See `docs/` for detailed documentation.
