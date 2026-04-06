from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-pro"

    # Embeddings: "openai" or "gemini"
    embedding_provider: str = "openai"
    openai_api_key: str = ""
    gemini_embedding_model: str = "models/text-embedding-004"

    github_token: str = ""

    database_url: str = "postgresql+asyncpg://repolens:password@localhost:5432/repolens"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"

    minio_url: str = "http://localhost:9000"
    minio_access_key: str = "repolens"
    minio_secret_key: str = "password123"
    minio_bucket: str = "repolens-storage"

    secret_key: str = "change_me"
    encryption_key: str = "change_me_32_bytes_base64_encoded="

    log_level: str = "INFO"
    environment: str = "development"

    max_files_per_repo: int = 500
    max_repos_per_comparison: int = 10
    max_chunk_tokens: int = 200

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
