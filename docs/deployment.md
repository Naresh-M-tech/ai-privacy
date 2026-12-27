# Deployment Guide

## 1. Database (Supabase PostgreSQL)
1. Create a Supabase project and copy the Postgres connection string (`postgresql+psycopg2://...`).
2. Run migrations from `backend/`:
   ```bash
   DATABASE_URL="postgresql+psycopg2://..." alembic upgrade head
   ```

## 2. Backend (Render)
1. Connect repository to Render and use `render.yaml`.
2. Configure environment variables: `DATABASE_URL`, `JWT_SECRET_KEY`, `BACKEND_CORS_ORIGINS`, optional `LLM_PROVIDER=openai` & `LLM_API_KEY`.
3. Health check path is `/health/ready`.

## 3. Web Dashboard (Vercel)
1. Root directory: `web-dashboard`.
2. Set `VITE_API_BASE_URL` to your Render HTTPS URL.
3. `vercel.json` handles SPA client routing.

## 4. Android APK
1. Set `DEFAULT_API_URL` in `android-app/app/build.gradle.kts` (or configure dynamically in the app Settings screen).
2. Build signed release APK via Android Studio or Gradle with your private keystore (never commit keystores or passwords).
