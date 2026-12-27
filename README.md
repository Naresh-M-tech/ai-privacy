# PrivacyScope AI

**AI-Powered Mobile Application Privacy Intelligence, Data Collection Analysis, and Behavioral Monitoring Platform**

PrivacyScope AI combines an **on-device Android privacy scanner** with a **global app intelligence platform**, powered by FastAPI, Supabase PostgreSQL, Google Gemini LLM (with automatic TF-IDF NLP fallback), and a React cybersecurity dashboard.

---

## Live Deployments

- **Web Dashboard (Vercel):** https://ai-privacy-woad.vercel.app/
- **Backend API (Render):** https://ai-privacy-j7ln.onrender.com
- **Interactive API Docs (Swagger):** https://ai-privacy-j7ln.onrender.com/docs
- **Health Check:** https://ai-privacy-j7ln.onrender.com/health/ready
- **Database:** Supabase PostgreSQL 17 (with Row-Level Security enabled)

---

## Overview

PrivacyScope AI investigates mobile application privacy through two complementary systems:

### System A — Android Device Privacy Scanner
Native Kotlin & Jetpack Compose application (`com.privacyscope.android`) featuring 17 screens:
- Visible installed application discovery within Android package visibility restrictions
- App metadata, version tracking, and requested vs. granted permission inspection
- Sensitive permission categorization & background access capability assessment
- User-authorized `UsageStatsManager` activity timeline (graceful handling when denied)
- Consent-based Android `VpnService` local metadata monitor (IP headers only — **never** decrypts HTTPS payloads; unknown app attribution is labeled `unknown`)
- Local SQLite scan history & transparent preliminary exposure scoring
- Optional backend synchronization over HTTPS with JWT authentication

### System B — Global App Intelligence Platform
Cloud-backed investigation engine independent of device installation:
- Search applications by name, package ID, developer, or category
- Automated privacy policy fetching (`httpx` + `BeautifulSoup` + `tenacity` retries + SHA-256 content hashing & diff detection)
- Structured personal data category & third-party processor extraction
- AI model training disclosure detection (`training_disclosed`, `training_restricted`, `mixed_disclosure`, `unknown`)
- Known SDK & tracker domain signature catalog (analytics, advertising, attribution, crash reporting)
- Evidence-grounded RAG Q&A powered by **Google Gemini (`gemini-3.5-flash-lite`)** with automatic TF-IDF extractive fallback
- Side-by-side application privacy comparison
- Structured JSON & downloadable Markdown privacy reports

---

## Architecture

```
Android App (Kotlin · Jetpack Compose · SQLite · VPNService · OkHttp)
                                │
                                │  HTTPS REST + JWT (user consent)
                                ▼
FastAPI Backend (/api/v1/*)  [Render Docker]
  ├── Auth & Ownership Isolation (bcrypt + JWT)
  ├── Device & Scan Ingestion Service
  ├── Global App Research Pipeline (httpx · BeautifulSoup · SHA-256 Diff)
  ├── AI Privacy Engine (Gemini 3.5 Flash Lite + TF-IDF Taxonomy & RAG)
  ├── Transparent Risk Engine (Verified · Disclosed · Inferred · Unknown)
  ├── Monitoring Metadata Service (Tracker Signature Matching)
  └── Report Generator (JSON & Markdown Export)
                                │
                                ▼
Supabase PostgreSQL 17 (22 Normalized Tables · RLS Enabled · 43 Indexes)
                                ▲
                                │
React + TypeScript + Vite + Tailwind Cybersecurity Dashboard  [Vercel]
```

### Evidence Model
Every finding explicitly separates evidence provenance:
- **`verified`** — directly observed via Android system APIs
- **`disclosed`** — extracted from the developer's official privacy policy text
- **`inferred`** — derived from observed metadata (e.g., known tracker domain matches)
- **`unknown`** — missing evidence; lowers `evidence_coverage` instead of assuming malicious intent

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Android App** | Kotlin, Jetpack Compose, Material 3, Navigation Compose, Coroutines, OkHttp, SQLite, WorkManager, `PackageManager`, `AppOpsManager`, `UsageStatsManager`, `VpnService` |
| **Backend API** | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, `psycopg2`, `bcrypt`, `python-jose` (JWT), `httpx`, `BeautifulSoup4`, `tenacity` |
| **AI / NLP** | Google Gemini API (`gemini-3.5-flash-lite`), optional OpenAI integration, `scikit-learn` TF-IDF extractive summarization & semantic RAG retrieval |
| **Database** | Supabase PostgreSQL 17 (with dialect-agnostic SQLite fallback for local development & unit tests) |
| **Web Dashboard** | React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, Recharts, Lucide Icons |
| **DevOps & CI/CD** | Docker, Docker Compose, GitHub Actions (`ruff`, `pytest`, `tsc`, `vite build`, `vitest`, Gradle APK build), Render, Vercel |

---

## Repository Structure

```text
PrivacyScopeAI/
├── android-app/          # Native Android app (Kotlin, Jetpack Compose, 17 screens, VPNService)
├── backend/              # FastAPI server, SQLAlchemy models, Alembic, AI/Risk/Research/Report engines
│   ├── app/
│   │   ├── ai/           # Gemini + TF-IDF policy analyzer, diffing, RAG Q&A
│   │   ├── api/          # Versioned REST endpoints (/api/v1/*)
│   │   ├── core/         # Settings, logging, bcrypt & JWT security
│   │   ├── database/     # Dialect-agnostic types, session, seed script
│   │   ├── models/       # 22 normalized SQLAlchemy ORM models
│   │   ├── reports/      # JSON & Markdown report builder
│   │   ├── research/     # Policy fetcher, normalizer & tracker matcher
│   │   └── risk_engine/  # Configurable evidence-based exposure scorer
│   ├── alembic/          # Database migration scripts
│   ├── tests/            # pytest unit & integration tests
│   └── Dockerfile        # Production container (dynamic $PORT)
├── web-dashboard/        # React + TypeScript + Vite cybersecurity dashboard (14 pages)
│   ├── src/              # Components, layouts, pages, API client, types
│   ├── tests/            # Vitest test suite
│   └── vercel.json       # SPA routing configuration
├── research-data/        # Reference tracker/SDK domain catalog
├── scripts/              # End-to-end live API verification script
├── docs/                 # Architecture, API, deployment, APK install, security & testing guides
├── .github/workflows/    # GitHub Actions CI pipeline
├── docker-compose.yml    # Local full-stack Docker environment
└── render.yaml           # Render deployment blueprint
```

---

## Local Development

### Prerequisites
- Python 3.12+
- Node.js 20+
- JDK 17–23 & Android SDK (for building the Android app)
- Optional: Docker & Docker Compose

### 1. Backend (FastAPI)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env
# Edit .env with DATABASE_URL (PostgreSQL/Supabase or sqlite:///./privacyscope.db)
# and optional LLM_PROVIDER=gemini + LLM_API_KEY
python -m app.database.seed
uvicorn app.main:app --reload
```
- API Docs: `http://localhost:8000/docs`
- Local development demo login: `demo@privacyscope.ai` / `PrivacyDemo123!`

### 2. Web Dashboard (React + Vite)
```bash
cd web-dashboard
npm install
npm run dev
```
- Dashboard: `http://localhost:5173` (automatically proxies `/api` and `/health` to `http://127.0.0.1:8000`)

### 3. Android Application
1. Open `android-app/` in Android Studio, or build from the command line:
   ```bash
   cd android-app
   gradle --no-daemon testDebugUnitTest assembleDebug
   ```
2. Install the generated debug APK (`android-app/app/build/outputs/apk/debug/app-debug.apk`):
   ```bash
   adb install -r android-app/app/build/outputs/apk/debug/app-debug.apk
   adb shell am start -n com.privacyscope.android/.MainActivity
   ```
3. In the app **Settings** screen, point the backend URL to `https://ai-privacy-j7ln.onrender.com` (or `http://10.0.2.2:8000` for a local emulator backend).

### 4. Docker Compose (Optional Local Stack)
```bash
docker compose up --build
```

---

## API Overview

Full interactive reference available at `/docs` and in [docs/api.md](docs/api.md).

| Domain | Key Endpoints |
|--------|---------------|
| **Health** | `GET /health`, `GET /health/ready`, `GET /health/live` |
| **Auth** | `POST /api/v1/auth/register`, `login`, `refresh`, `GET /api/v1/auth/me` |
| **Devices & Scans** | `POST /api/v1/devices/register`, `GET /api/v1/devices`, `POST /api/v1/scans`, `GET /api/v1/scans/{id}/report` |
| **Apps & Permissions** | `GET /api/v1/apps`, `GET /api/v1/apps/search`, `GET /api/v1/apps/{id}/details`, `POST /api/v1/permissions/analyze` |
| **Intelligence** | `GET /api/v1/intelligence/apps`, `POST /api/v1/intelligence/analyze`, `findings`, `trackers`, `policies` |
| **AI Analysis** | `POST /api/v1/ai/policy-analysis`, `data-category-extraction`, `privacy-summary`, `question`, `compare-apps` |
| **Risk Engine** | `POST /api/v1/risk/assess`, `GET /api/v1/risk/history`, `GET /api/v1/risk/{app_id}` |
| **Monitoring** | `POST /api/v1/monitoring/sessions`, `sessions/stop`, `events`, `GET /api/v1/monitoring/events` |
| **Reports** | `POST /api/v1/reports/generate`, `GET /api/v1/reports`, `GET /api/v1/reports/{id}/export/markdown` |

---

## Testing & Verification

```bash
# Backend
cd backend && ruff check app tests && pytest -v tests/

# Web Dashboard
cd web-dashboard && npx tsc --noEmit && npm run build && npm test

# Android
cd android-app && gradle --no-daemon testDebugUnitTest assembleDebug

# Live end-to-end API check
python scripts/verify_pipeline.py https://ai-privacy-j7ln.onrender.com
```

---

## Security & Ethical Principles

- **Permissions ≠ data collection:** Requested or granted permissions indicate technical capability, not proven data exfiltration.
- **No HTTPS payload inspection:** `PrivacyVpnService` inspects packet header metadata only; encrypted TLS traffic is never decrypted.
- **Missing disclosures ≠ malice:** Absence of an analyzed privacy policy reduces `evidence_coverage` rather than assuming malicious intent.
- **Honest attribution:** Unattributed network traffic is labeled `unknown`.
- **No secrets in source control:** `.env`, database credentials, LLM API keys, and Android signing keystores are strictly excluded via `.gitignore`.
- **No access-control bypasses:** Respects Android package visibility, standard APIs, and ethical policy fetching limits.

---

## Documentation

- [Architecture](docs/architecture.md)
- [API Reference](docs/api.md)
- [Deployment Guide (Supabase, Render, Vercel)](docs/deployment.md)
- [Android APK Installation Guide](docs/apk-installation.md)
- [Testing Guide](docs/testing.md)
- [Security Limitations](docs/security-limitations.md)
