from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    CORS_ORIGINS: List[str] = [
        "http://localhost:3001",
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000"
    ]

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5433/data_insights"

    # LLM
    GEMINI_API_KEY: str = ""
    LLM_MODEL: str = "gemini-3.5-flash-lite"

    # Storage
    STORAGE_DATASET_DIR: str = "storage/datasets"
    MAX_UPLOAD_SIZE_MB: int = 100

    @property
    def dataset_storage_path(self) -> Path:
        base = Path(__file__).resolve().parent.parent
        p = base / self.STORAGE_DATASET_DIR
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
