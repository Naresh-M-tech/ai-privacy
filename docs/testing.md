# Testing Guide

## Backend (FastAPI + AI + Risk Engine)
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v tests/test_backend.py
.\.venv\Scripts\ruff.exe check app tests
```

## Web Dashboard (React + TypeScript + Vitest)
```powershell
cd web-dashboard
npx tsc --noEmit
npm run build
npm test
```

## Android App (Kotlin + Compose + JUnit)
```powershell
cd android-app
$env:JAVA_HOME = "C:\Program Files\Java\jdk-23"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
gradle --no-daemon testDebugUnitTest assembleDebug
```

## Live End-to-End API Verification
```powershell
# With FastAPI running on http://127.0.0.1:8000
backend\.venv\Scripts\python.exe scripts\verify_pipeline.py http://127.0.0.1:8000
```
