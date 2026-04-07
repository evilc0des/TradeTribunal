"""Tests for Binance adapter: signature, URL routing, protocol compliance, dry-run."""
from __future__ import annotations

import pytest

from connectors.binance import (
    BinanceExecutionAdapter,
    BinanceMarketDataAdapter,
    SPOT_BASE_URL,
    SPOT_TESTNET_URL,
    FUTURES_BASE_URL,
    FUTURES_TESTNET_URL,
    _get_base_url,
    _get_symbol,
    _sign_params,
)
from connectors.exchange import ExecutionAdapter, MarketDataAdapter
from schemas.enums import Direction, ExecutionStatus
from schemas.trade import TradeIntent


# ── Helpers / Signature ────────────────────────────────────────────────


class TestSignature:
    def test_sign_params_deterministic(self):
        params = {"symbol": "BTCUSDT", "side": "BUY", "timestamp": 1700000000000}
        secret = "my_secret_key"
        sig1 = _sign_params(params, secret)
        sig2 = _sign_params(params, secret)
        assert sig1 == sig2
        assert len(sig1) == 64  # SHA-256 hex digest

    def test_sign_params_changes_with_secret(self):
        params = {"symbol": "BTCUSDT", "timestamp": 1700000000000}
        sig_a = _sign_params(params, "secret_a")
        sig_b = _sign_params(params, "secret_b")
        assert sig_a != sig_b

    def test_sign_params_changes_with_data(self):
        secret = "shared_secret"
        sig_a = _sign_params({"timestamp": 1}, secret)
        sig_b = _sign_params({"timestamp": 2}, secret)
        assert sig_a != sig_b


# ── URL Routing ────────────────────────────────────────────────────────


class TestURLRouting:
    def test_spot_live(self):
        assert _get_base_url("spot", paper=False) == SPOT_BASE_URL

    def test_spot_paper(self):
        assert _get_base_url("spot", paper=True) == SPOT_TESTNET_URL

    def test_futures_live(self):
        assert _get_base_url("futures", paper=False) == FUTURES_BASE_URL

    def test_futures_paper(self):
        assert _get_base_url("futures", paper=True) == FUTURES_TESTNET_URL


# ── Symbol Formatting ─────────────────────────────────────────────────


class TestSymbolFormatting:
    def test_btc_usdt(self):
        assert _get_symbol("BTC", "USDT") == "BTCUSDT"

    def test_eth_usdt(self):
        assert _get_symbol("ETH", "USDT") == "ETHUSDT"

    def test_case_insensitive(self):
        assert _get_symbol("btc", "usdt") == "BTCUSDT"

    def test_inr_quote(self):
        assert _get_symbol("BTC", "INR") == "BTCINR"


# ── Protocol Compliance ───────────────────────────────────────────────


class TestProtocolCompliance:
    def test_market_data_adapter_is_protocol(self):
        adapter = BinanceMarketDataAdapter(dry_run=True)
        assert isinstance(adapter, MarketDataAdapter)

    def test_execution_adapter_is_protocol(self):
        adapter = BinanceExecutionAdapter(dry_run=True)
        assert isinstance(adapter, ExecutionAdapter)


# ── Dry-Run Mode (delegates to Mock) ─────────────────────────────────


class TestDryRunMarketData:
    @pytest.fixture
    def adapter(self):
        return BinanceMarketDataAdapter(dry_run=True)

    async def test_get_ticker_dry_run(self, adapter):
        ticker = await adapter.get_ticker("BTC")
        assert ticker.asset == "BTC"
        assert ticker.last > 0
        assert ticker.bid < ticker.ask

    async def test_get_ohlc_dry_run(self, adapter):
        candles = await adapter.get_ohlc("BTC", interval=60, count=10)
        assert len(candles) == 10
        for c in candles:
            assert c.high >= c.low

    async def test_get_account_balance_dry_run(self, adapter):
        balance = await adapter.get_account_balance()
        assert "USDT" in balance or "USD" in balance
        assert "BTC" in balance


class TestDryRunExecution:
    @pytest.fixture
    def adapter(self):
        return BinanceExecutionAdapter(dry_run=True)

    @pytest.fixture
    def sample_intent(self):
        return TradeIntent(
            id="test-binance-1",
            tribunal_id="tribunal-1",
            asset="BTC",
            direction=Direction.LONG,
            entry_price=67000.0,
            stop_price=65000.0,
            size=0.001,
        )

    async def test_execute_dry_run(self, adapter, sample_intent):
        receipt = await adapter.execute(sample_intent)
        assert receipt.trade_intent_id == "test-binance-1"
        assert receipt.status == ExecutionStatus.FILLED
        assert receipt.fill_size == 0.001
        assert receipt.fees > 0

    async def test_cancel_dry_run(self, adapter):
        result = await adapter.cancel_order("FAKE-ORDER")
        assert result is True

    async def test_get_order_status_dry_run(self, adapter):
        status = await adapter.get_order_status("FAKE-ORDER")
        assert status.order_id == "FAKE-ORDER"
        assert status.status == "closed"

    async def test_get_open_positions_dry_run(self, adapter):
        positions = await adapter.get_open_positions("BTC")
        assert positions == []


# ── Constructor Modes ─────────────────────────────────────────────────


class TestConstructorModes:
    def test_spot_paper_urls(self):
        md = BinanceMarketDataAdapter(trading_mode="spot", paper=True)
        ex = BinanceExecutionAdapter(trading_mode="spot", paper=True)
        assert md._base_url == SPOT_TESTNET_URL
        assert ex._base_url == SPOT_TESTNET_URL

    def test_futures_live_urls(self):
        md = BinanceMarketDataAdapter(trading_mode="futures", paper=False)
        ex = BinanceExecutionAdapter(trading_mode="futures", paper=False)
        assert md._base_url == FUTURES_BASE_URL
        assert ex._base_url == FUTURES_BASE_URL
