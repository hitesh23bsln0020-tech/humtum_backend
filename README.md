# Python Backend (FastAPI)

This backend now provides the core endpoints used by the React Native app.
It is the only active backend for this project.

## Laravel-like layout in Python

The project now follows a structure similar to Laravel concepts:

- `app/routes/api.py` -> route registration (like `routes/api.php`)
- `app/http/controllers/` -> request handlers (like `app/Http/Controllers`)
- `app/services/` -> business logic service layer
- `app/models/` -> ORM models
- `app/schemas/` -> request and response DTOs

## Quick start

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy environment file:

```bash
copy .env.example .env
```

4. Run server from `python-backend`:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

- `GET /health`

## API endpoints

Base prefix is controlled by `API_V1_PREFIX` (default: `/api`).

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/verify-otp`
- `GET /api/profiles`

## Admin panel

SQLAdmin is enabled for user/profile management.

- URL: `http://127.0.0.1:8000/admin`
- Username: from `ADMIN_USERNAME` in `.env`
- Password: from `ADMIN_PASSWORD` in `.env`

## Notes

- OTP is hardcoded to `123456` for development in `app/services/auth_service.py`.
- Database defaults to SQLite file `matrimonial.db` for zero-setup local use.
- Tables are auto-created on app startup.

## Use MySQL (XAMPP)

1. Start Apache and MySQL in XAMPP.
2. Create database in phpMyAdmin, for example: `matrimonial`.
3. Set `DATABASE_URL` in `.env`:

```env
DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3306/matrimonial
```

If your MySQL has password, use:

```env
DATABASE_URL=mysql+pymysql://root:your_password@127.0.0.1:3306/matrimonial
```

4. Restart backend server.

## Staging and migrations

Use migration-first flow for staging/production.

1. Create staging env from template:

```bash
copy .env.staging.example .env
```

2. Update .env values for MySQL, Redis, SECRET_KEY, and ADMIN_PASSWORD.

3. Run migration guardrail checks:

```bash
python scripts/check_migration_guardrail.py
```

4. Create migration when schema changes:

```bash
python -m alembic revision --autogenerate -m "describe_change"
```

5. Apply latest migration:

```bash
python -m alembic upgrade head
```

6. Validate revision status:

```bash
python -m alembic current
python -m alembic history
```

## Unlock idempotency

To avoid duplicate coin deductions on retries, send this header when calling unlock API:

- `X-Idempotency-Key: <unique-key-per-request>`

Endpoint:

- `POST /api/profiles/{profile_id}/unlock`

If the same key is retried for the same requester and target profile, the server returns the stored response instead of charging coins again.

## Unlock expiry worker (Celery-ready)

Unlock records are treated as valid for `PROFILE_UNLOCK_VALID_HOURS`.

Worker task:

- `app.workers.unlock_expiry_worker.expire_profile_unlocks_task`

Manual run (for verification):

```bash
python scripts/run_unlock_expiry_job.py
```

Celery run example:

```bash
celery -A app.workers.celery_app:celery_app worker -l info
```
