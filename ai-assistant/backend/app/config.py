import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Assistant API"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    SECRET_KEY: str = "dev_secret_key_secure_and_very_long_1234567890_32bytes_min"

    # Default Admin Credentials
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "admin@example.com")
    ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin")


    # PostgreSQL Database URL
    POSTGRES_URL: str = os.getenv(
        "POSTGRES_URL",
        "postgresql+asyncpg://ai_user:ai_password_secure@localhost:5432/ai_assistant_meta"
    )

    # MongoDB Database URL
    MONGO_URL: str = os.getenv(
        "MONGO_URL",
        "mongodb://ai_mongo_user:ai_mongo_password_secure@localhost:27017/ai_assistant_docs?authSource=admin"
    )
    MONGO_DB: str = os.getenv("MONGO_DB", "ai_assistant_docs")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
