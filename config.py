from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o"
    mock_llm: bool = True

    # API keys
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # Kraken (P1)
    kraken_api_key: str = ""
    kraken_api_secret: str = ""

    # Exchange mode: "mock", "paper", "live"
    exchange_mode: str = "mock"

    # Database
    database_url: str = "sqlite+aiosqlite:///./trade_tribunal.db"

    # Chain
    chain_id: int = 1

    # Wallet
    wallet_private_key: str = ""

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
