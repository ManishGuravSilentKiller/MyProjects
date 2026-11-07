import os
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # General Application Settings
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
        "postgresql+asyncpg://ai_assitant:pass123@localhost:5432/ai_assistant_meta"
    )

    # MongoDB Document Database Settings
    MONGO_URL: str = os.getenv(
        "MONGO_URL",
        "mongodb://ai_assitant:pass123@localhost:27017/ai_assistant_docs?authSource=admin"
    )
    MONGO_DB: str = os.getenv("MONGO_DB", "ai_assistant_docs")

    # Qdrant Vector Database Settings
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_API_KEY: str | None = os.getenv("QDRANT_API_KEY", None)

    # Universal LLM & LangChain Deep Agent Settings
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "google_genai")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-3.1-flash-lite")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY", None)
    ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY", None)
    LITELLM_API_BASE: str | None = os.getenv("LITELLM_API_BASE", None)

    # Semantic Memory & Vector Settings
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")
    VECTOR_MEMORY_COLLECTION: str = os.getenv("VECTOR_MEMORY_COLLECTION", "user_memories")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
