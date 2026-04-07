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

    # Exchange
    exchange_provider: str = "binance"  # "binance", "kraken"
    exchange_mode: str = "mock"  # "mock", "paper", "live", "demo"
    exchange_api_key: str = ""
    exchange_api_secret: str = ""
    exchange_quote_currency: str = ""  # e.g. "USDT", "USD", "INR"; defaults per provider
    binance_trading_mode: str = "spot"  # "spot", "futures"

    # Legacy Kraken fields (fallback for exchange_api_key/secret)
    kraken_api_key: str = ""
    kraken_api_secret: str = ""

    # Database
    database_url: str = "sqlite+aiosqlite:///./trade_tribunal.db"

    # Scheduler
    scheduler_enabled: bool = False
    scheduler_interval_seconds: int = 300  # 5 minutes
    manual_mode: bool = True

    # Chain / Identity
    chain_id: int = 84532
    identity_mode: str = "local"  # "local" or "chain"
    base_sepolia_rpc_url: str = "https://sepolia.base.org"
    agent_registry_address: str = ""
    deployer_private_key: str = ""

    # Wallet
    wallet_private_key: str = ""

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
