# Staging Setup Guide

This guide aligns with Sprint 1 foundation tasks and prepares the backend for staging.

## 1. Create environment file

From python-backend, copy the staging template:

- Windows PowerShell:
  - Copy-Item .env.staging.example .env

Update all placeholder values in .env before starting the server.

## 2. Required services

- MySQL 8+
- Redis 6+

## 3. Validate key environment values

- APP_ENV=staging
- APP_DEBUG=false
- SECRET_KEY is strong and at least 24 characters
- ADMIN_PASSWORD is not default
- DATABASE_URL points to MySQL (not SQLite)
- REDIS_URL points to running Redis
- CORS_ORIGINS contains explicit origins and not wildcard

## 4. Start backend

- uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

The app now validates runtime configuration on startup and fails fast if invalid.

## 5. Readiness checks

- Health endpoint: GET /health
- Readiness endpoint: GET /ready

Expected readiness response example:

{
  "status": "ok",
  "service": "Matrimonial API",
  "checks": {
    "database": "ok",
    "redis": "ok"
  }
}

If status is degraded, verify MySQL/Redis connectivity and credentials.
