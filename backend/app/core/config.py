from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Environment-based application settings."""

    app_name: str = "HireFlow AI"
    frontend_url: str = "http://localhost:5173"
    database_url: str | None = None
    backend_host: str = "127.0.0.1"
    backend_port: int = 8765
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.5-flash"
    jwt_secret_key: str = "hireflow-ai-local-development-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
