# PrivacyScope AI

AI-Powered Mobile Application Privacy Intelligence, Data Collection Analysis, and Behavioral Monitoring Platform.

**Repository:** https://github.com/Naresh-M-tech/ai-privacy

## Verified Build, Test & Integration Status

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Backend starts successfully | Verified | Uvicorn served `/health/ready` → `200 {"status":"ready","database":"connected"}` |
| Supabase PostgreSQL 17.12 | Verified | All 22 tables + `alembic_version` migrated with RLS enabled, 43 indexes, and seeded via Session Pooler |
| Google Gemini LLM integration | Verified | Live `gemini-3.5-flash-lite` summarization & RAG Q&A verified (auto-fallback to TF-IDF NLP if unset/unavailable) |
| Backend unit & integration tests | Verified | `pytest`: **6 passed** (auth, scan ingestion, AI, RAG Q&A, risk, comparison, reports, monitoring, cross-user isolation) |
| Backend lint | Verified | `ruff check app tests`: **All checks passed** |
| Live API pipeline script | Verified | `scripts/verify_pipeline.py` vs live FastAPI + Supabase: Health, Login, `/me`, Apps, Search, Trackers (19), AI all `200` |
| Web dashboard typecheck & build | Verified | `tsc --noEmit` passed; `vite build` succeeded |
| Web dashboard tests | Verified | `vitest`: **2 passed** |
| Android unit tests | Verified | `testDebugUnitTest`: **4 passed** (`PrivacyRiskEngineTest`) |
| Android Debug APK | Verified | Built locally (`app-debug.apk`, 17.8 MB) AND uploaded by GitHub Actions CI |
| GitHub Actions CI | Verified | All 3 jobs passing on `main` (Backend, Web Dashboard, Android APK) |
| Render / Vercel live hosting | Ready to deploy | Use `render.yaml` (backend) and `web-dashboard/vercel.json` (frontend) |
| Emulator / physical device install | Not verified | No device/emulator attached during this session |
| Signed release APK | Pending credentials | Supply a private keystore; never commit signing secrets |

## Repository Structure

```
PrivacyScopeAI/
  android-app/          # Native Kotlin + Jetpack Compose app (17 screens, VPNService, SQLite, OkHttp)
  backend/              # FastAPI + SQLAlchemy + Alembic + AI/NLP (Gemini + TF-IDF) + Risk Engine + Reports
  web-dashboard/        # React + TypeScript + Vite + Tailwind dark cybersecurity dashboard (14 pages)
  research-data/        # Reference tracker/SDK signatures
  scripts/              # Live end-to-end API verification script
  docs/                 # Architecture, API, deployment, APK install, testing, security limitations
  .github/workflows/    # GitHub Actions CI pipeline
  docker-compose.yml    # Local Postgres + Redis + Backend + Web stack
  render.yaml           # Render backend deployment blueprint
```

## Deploy to Render (Backend)

1. Go to Render → **New** → **Blueprint** (or **Web Service**) → connect `Naresh-M-tech/ai-privacy`.
2. Render automatically reads `render.yaml` (`rootDir: backend`, `PYTHON_VERSION: 3.12.10`, `healthCheckPath: /health/ready`).
3. Supply these secret environment variables in Render (never commit them):
   - `DATABASE_URL`: Supabase Session Pooler URI (`postgresql+psycopg2://postgres.<ref>:<PASSWORD>@aws-0-eu-west-1.pooler.supabase.com:5432/postgres?sslmode=require`)
   - `BACKEND_CORS_ORIGINS`: JSON array or comma-separated list including your Vercel URL, e.g. `https://your-app.vercel.app,http://localhost:5173`
   - `LLM_API_KEY`: Your Google AI Studio (Gemini) API key (`LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-3.5-flash-lite`)
4. Once live, verify `https://<your-render-service>.onrender.com/health/ready` returns `{"status":"ready","database":"connected"}`.

## Deploy to Vercel (Web Dashboard)

1. Go to Vercel → **Add New Project** → import `Naresh-M-tech/ai-privacy`.
2. Set **Root Directory** to `web-dashboard`.
3. Add environment variable:
   - `VITE_API_BASE_URL`: `https://<your-render-service>.onrender.com` (no trailing slash)
4. Deploy — `web-dashboard/vercel.json` handles SPA routing automatically.
5. Add your final Vercel domain to `BACKEND_CORS_ORIGINS` on Render and redeploy Render if needed.

## Local Development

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
- Never commit `.env`, database passwords, LLM API keys, or Android signing keystores.

See `docs/` for detailed documentation.
