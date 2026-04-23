from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # LLM
    openai_api_key: str = "sk-placeholder"
    openai_base_url: str = "https://openrouter.ai/api/v1"
    openai_model: str = "openai/gpt-4o-mini"

    # OpenRouter-specific headers (optional but recommended by OpenRouter docs)
    openrouter_referer: str = "http://localhost:3000"
    openrouter_title: str = "Financial Asset QA System"

    # Embedding (local sentence-transformers model name)
    embedding_model: str = "all-MiniLM-L6-v2"

    # App
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
