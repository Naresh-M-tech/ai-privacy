# PrivacyScope AI — API Reference

Interactive OpenAPI docs are served at `/docs` and `/api/v1/openapi.json` when the backend is running.

## Health
- `GET /health`
- `GET /health/ready` (verifies database connectivity)
- `GET /health/live`

## Auth
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me` (Bearer JWT required)

## Devices (User-isolated)
- `POST /api/v1/devices/register`
- `GET /api/v1/devices`
- `DELETE /api/v1/devices/{device_id}`

## Scans (User-isolated)
- `POST /api/v1/scans` (accepts discovered Android apps & permissions)
- `GET /api/v1/scans`
- `GET /api/v1/scans/{scan_id}`
- `GET /api/v1/scans/{scan_id}/report`

## Applications
- `GET /api/v1/apps`
- `POST /api/v1/apps` (auth required)
- `GET /api/v1/apps/search?q=...`
- `GET /api/v1/apps/{app_id}`
- `GET /api/v1/apps/{app_id}/details`

## Permissions
- `GET /api/v1/permissions/apps/{app_id}`
- `POST /api/v1/permissions/analyze`

## Intelligence
- `GET /api/v1/intelligence/apps`
- `GET /api/v1/intelligence/apps/{app_id}`
- `POST /api/v1/intelligence/analyze` (auth required)
- `GET /api/v1/intelligence/findings`
- `GET /api/v1/intelligence/trackers`
- `GET /api/v1/intelligence/policies`

## AI Engine
- `POST /api/v1/ai/policy-analysis`
- `POST /api/v1/ai/data-category-extraction`
- `POST /api/v1/ai/privacy-summary`
- `POST /api/v1/ai/question` (evidence-grounded RAG Q&A)
- `POST /api/v1/ai/compare-apps`

## Risk Engine
- `POST /api/v1/risk/assess`
- `GET /api/v1/risk/history`
- `GET /api/v1/risk/{app_id}`

## Monitoring (User-isolated)
- `POST /api/v1/monitoring/sessions`
- `POST /api/v1/monitoring/sessions/stop`
- `GET /api/v1/monitoring/sessions`
- `POST /api/v1/monitoring/events`
- `GET /api/v1/monitoring/events`

## Reports (User-isolated)
- `POST /api/v1/reports/generate`
- `GET /api/v1/reports`
- `GET /api/v1/reports/{report_id}`
- `GET /api/v1/reports/{report_id}/export/markdown`
