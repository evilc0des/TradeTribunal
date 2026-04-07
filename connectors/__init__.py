from __future__ import annotations

from config import get_settings
from connectors.exchange import ExecutionAdapter, MarketDataAdapter
from execution.mock_executor import MockExecutionAdapter, MockMarketDataAdapter
from logging_config import get_logger

log = get_logger("connectors")


def _resolve_api_key() -> str:
    """Resolve API key from generic or legacy provider-specific fields."""
    settings = get_settings()
    return settings.exchange_api_key or settings.kraken_api_key


def create_market_data_adapter() -> MarketDataAdapter:
    settings = get_settings()
    mode = settings.exchange_mode
    provider = settings.exchange_provider

    if mode == "mock":
        log.info("adapter_created", type="market_data", mode="mock")
        return MockMarketDataAdapter()

    if mode in ("paper", "live"):
        dry_run = not _resolve_api_key()
        if dry_run:
            log.warning("exchange_no_api_key", provider=provider, fallback="dry_run mode")

        if provider == "binance":
            from connectors.binance import BinanceMarketDataAdapter

            adapter = BinanceMarketDataAdapter(
                dry_run=dry_run,
                trading_mode=settings.binance_trading_mode,
                paper=(mode == "paper"),
            )
        elif provider == "kraken":
            from connectors.kraken import KrakenMarketDataAdapter

            adapter = KrakenMarketDataAdapter(dry_run=dry_run)
        else:
            raise ValueError(f"Unknown exchange_provider: {provider}")

        log.info("adapter_created", type="market_data", provider=provider, mode=mode, dry_run=dry_run)
        return adapter

    raise ValueError(f"Unknown exchange_mode: {mode}")


def create_execution_adapter() -> ExecutionAdapter:
    settings = get_settings()
    mode = settings.exchange_mode
    provider = settings.exchange_provider

    if mode == "mock":
        log.info("adapter_created", type="execution", mode="mock")
        return MockExecutionAdapter()

    if mode in ("paper", "live"):
        dry_run = not _resolve_api_key()
        if dry_run:
            log.warning("exchange_no_api_key", provider=provider, fallback="dry_run mode")

        if provider == "binance":
            from connectors.binance import BinanceExecutionAdapter

            adapter = BinanceExecutionAdapter(
                dry_run=dry_run,
                paper=(mode == "paper"),
                trading_mode=settings.binance_trading_mode,
            )
        elif provider == "kraken":
            from connectors.kraken import KrakenExecutionAdapter

            adapter = KrakenExecutionAdapter(dry_run=dry_run, paper=(mode == "paper"))
        else:
            raise ValueError(f"Unknown exchange_provider: {provider}")

        log.info("adapter_created", type="execution", provider=provider, mode=mode, dry_run=dry_run)
        return adapter

    raise ValueError(f"Unknown exchange_mode: {mode}")


def create_adapters() -> tuple[MarketDataAdapter, ExecutionAdapter]:
    return create_market_data_adapter(), create_execution_adapter()
