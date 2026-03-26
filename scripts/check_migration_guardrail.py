from pathlib import Path
import re
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
MAIN_FILE = REPO_ROOT / "app" / "main.py"
ALEMBIC_INI = REPO_ROOT / "alembic.ini"
ALEMBIC_ENV = REPO_ROOT / "alembic" / "env.py"


def fail(message: str) -> None:
    print(f"[FAIL] {message}")
    sys.exit(1)


def ensure_files_exist() -> None:
    missing = [p for p in [MAIN_FILE, ALEMBIC_INI, ALEMBIC_ENV] if not p.exists()]
    if missing:
        fail(f"Missing required migration files: {', '.join(str(m) for m in missing)}")


def ensure_create_all_guarded() -> None:
    text = MAIN_FILE.read_text(encoding="utf-8")

    if "Base.metadata.create_all" not in text:
        fail("Expected Base.metadata.create_all usage in development bootstrap path")

    pattern = re.compile(
        r"if\s+settings\.APP_ENV\.lower\(\)\s*==\s*\"development\"\s*:\s*\n\s*Base\.metadata\.create_all",
        re.MULTILINE,
    )
    if not pattern.search(text):
        fail("Base.metadata.create_all must be guarded by APP_ENV == 'development'")


def ensure_alembic_uses_runtime_database_url() -> None:
    text = ALEMBIC_ENV.read_text(encoding="utf-8")
    if "config.set_main_option(\"sqlalchemy.url\", settings.DATABASE_URL)" not in text:
        fail("alembic/env.py must use settings.DATABASE_URL")


def main() -> None:
    ensure_files_exist()
    ensure_create_all_guarded()
    ensure_alembic_uses_runtime_database_url()
    print("[PASS] Migration guardrail checks passed")


if __name__ == "__main__":
    main()
