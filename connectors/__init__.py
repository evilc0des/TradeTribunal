from __future__ import annotations

from config import get_settings
from connectors.exchange import ExecutionAdapter, MarketDataAdapter
from execution.mock_executor import MockExecutionAdapter, MockMarketDataAdapter
from logging_config import get_logger

log = get_logger("connectors")


def create_market_data_adapter() -> MarketDataAdapter:
    settings = get_settings()
    mode = settings.exchange_mode

    if mode == "mock":
        log.info("adapter_created", type="market_data", mode="mock")
        return MockMarketDataAdapter()

    if mode in ("paper", "live"):
        from connectors.kraken import KrakenMarketDataAdapter

        dry_run = not settings.kraken_api_key
        if dry_run:
            log.warning("kraken_no_api_key", fallback="dry_run mode")
        adapter = KrakenMarketDataAdapter(dry_run=dry_run)
        log.info("adapter_created", type="market_data", mode=mode, dry_run=dry_run)
        return adapter

    raise ValueError(f"Unknown exchange_mode: {mode}")


def create_execution_adapter() -> ExecutionAdapter:
    settings = get_settings()
    mode = settings.exchange_mode

    if mode == "mock":
        log.info("adapter_created", type="execution", mode="mock")
        return MockExecutionAdapter()

    if mode in ("paper", "live"):
        from connectors.kraken import KrakenExecutionAdapter

        dry_run = not settings.kraken_api_key
        if dry_run:
            log.warning("kraken_no_api_key", fallback="dry_run mode")
        adapter = KrakenExecutionAdapter(dry_run=dry_run, paper=(mode == "paper"))
        log.info("adapter_created", type="execution", mode=mode, dry_run=dry_run)
        return adapter

    raise ValueError(f"Unknown exchange_mode: {mode}")


def create_adapters() -> tuple[MarketDataAdapter, ExecutionAdapter]:
    return create_market_data_adapter(), create_execution_adapter()
