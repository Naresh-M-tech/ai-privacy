# PrivacyScope AI — Architecture

```
Android App (Kotlin / Compose / SQLite / VPNService)
        |  HTTPS REST + JWT (User Consent Required)
        v
FastAPI Backend (/api/v1/*)
  ├── Auth & Ownership Middleware (bcrypt + JWT)
  ├── Device & Scan Ingestion Service
  ├── Global App Research Pipeline (httpx + BS4 + SHA-256 diff)
  ├── AI Privacy Engine (TF-IDF + Taxonomy + Optional OpenAI LLM)
  ├── Transparent Risk Engine (Verified / Disclosed / Inferred / Unknown)
  ├── Monitoring Metadata Service (Tracker domain matching)
  └── Report Generator (JSON + Markdown export)
        |
        v
PostgreSQL (Supabase / Docker)  [SQLite fallback for local dev/tests]
        ^
        |
React + TypeScript + Vite + Tailwind Cybersecurity Dashboard
```

## Evidence Model

Every finding is tagged with one of four evidence types:
- **verified** — directly observed via Android PackageManager APIs or runtime checks.
- **disclosed** — extracted from the developer's official privacy policy text.
- **inferred** — derived from observed metadata such as known tracker domain connections.
- **unknown** — missing evidence; lowers coverage rather than inflating suspicion.
