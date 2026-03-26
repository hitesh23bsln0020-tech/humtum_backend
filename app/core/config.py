from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "Matrimonial API"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    API_V1_PREFIX: str = "/api"

    SECRET_KEY: str = "change-me-please"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    DATABASE_URL: str = "sqlite:///./matrimonial.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/0"
    PROFILE_UNLOCK_VALID_HOURS: int = 72
    CORS_ORIGINS: list[str] = ["*"]

    def validate_runtime(self) -> None:
        env = (self.APP_ENV or "development").lower().strip()
        if env not in {"development", "staging", "production"}:
            raise ValueError("APP_ENV must be one of: development, staging, production")

        if not self.API_V1_PREFIX.startswith("/"):
            raise ValueError("API_V1_PREFIX must start with '/'")

        if not self.DATABASE_URL:
            raise ValueError("DATABASE_URL is required")

        if not self.REDIS_URL:
            raise ValueError("REDIS_URL is required")

        if self.PROFILE_UNLOCK_VALID_HOURS <= 0:
            raise ValueError("PROFILE_UNLOCK_VALID_HOURS must be greater than 0")

        if env in {"staging", "production"}:
            if self.SECRET_KEY in {"", "change-me-please"} or len(self.SECRET_KEY) < 24:
                raise ValueError("SECRET_KEY must be set to a strong value in staging/production")

            if self.ADMIN_PASSWORD in {"", "admin123"}:
                raise ValueError("ADMIN_PASSWORD must be changed in staging/production")

            if self.DATABASE_URL.startswith("sqlite"):
                raise ValueError("SQLite is not allowed in staging/production; use MySQL or PostgreSQL")

            if self.CORS_ORIGINS == ["*"]:
                raise ValueError("CORS_ORIGINS cannot be wildcard in staging/production")


settings = Settings()
