# Migration-First Policy

This project follows migration-first database management.

## Rules

- Never change production/staging schema by implicit startup table creation.
- Use Alembic migration files for schema changes.
- Do not drop profile fields in active release cycles.
- Prefer additive changes: add -> backfill -> switch reads/writes -> deprecate later.

## Environment behavior

- development:
  - Base.metadata.create_all is allowed for local convenience.
- staging/production:
  - Base.metadata.create_all must not execute.
  - Schema must be managed by Alembic.

## Commands

From python-backend:

1. Create migration
- python -m alembic revision --autogenerate -m "describe_change"

2. Apply migration
- python -m alembic upgrade head

3. Inspect history
- python -m alembic history

4. Check current revision
- python -m alembic current

## Guardrail check

Run before merge:
- python scripts/check_migration_guardrail.py

This fails when risky schema-management patterns are detected in non-dev paths.
