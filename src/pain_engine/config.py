from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PAIN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Pain Mining Engine"
    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/pain_engine"
    )
    llm_provider: str = "mock"
    llm_model: str = "gpt-4.1-mini"
    llm_api_key: str | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    scheduler_enabled: bool = False
    daily_cron: str = "0 2 * * *"
    reddit_user_agent: str = "pain-mining-engine/0.1"
    reddit_subreddits: list[str] = Field(
        default_factory=lambda: ["smallbusiness", "entrepreneur", "freelance"]
    )
    reddit_limit: int = 50
    min_validity_score: float = 0.55
    min_software_suitability_score: float = 0.50
    min_cluster_support: int = 2
    cluster_similarity_threshold: float = 0.88


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

