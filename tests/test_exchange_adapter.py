"""Tests for exchange adapter protocols and mock implementations."""
from __future__ import annotations

import pytest

from execution.mock_executor import MockExecutionAdapter, MockMarketDataAdapter
from schemas.enums import Direction, ExecutionStatus
from schemas.trade import TradeIntent


class TestMockMarketDataAdapter:
    @pytest.fixture
    def adapter(self):
        return MockMarketDataAdapter(default_price=67000.0)

    async def test_get_ticker(self, adapter):
        ticker = await adapter.get_ticker("BTC")
        assert ticker.asset == "BTC"
        assert ticker.last == 67000.0
        assert ticker.bid < ticker.ask
        assert ticker.mid == pytest.approx(67000.0, abs=10.0)

    async def test_get_ohlc(self, adapter):
        candles = await adapter.get_ohlc("BTC", interval=60, count=10)
        assert len(candles) == 10
        for c in candles:
            assert c.high >= c.low
            assert c.volume > 0

    async def test_get_account_balance(self, adapter):
        balance = await adapter.get_account_balance()
        assert "USD" in balance
        assert "BTC" in balance
        assert balance["USD"] == 100_000.0


class TestMockExecutionAdapter:
    @pytest.fixture
    def adapter(self):
        return MockExecutionAdapter()

    @pytest.fixture
    def sample_intent(self):
        return TradeIntent(
            id="test-intent-1",
            tribunal_id="tribunal-1",
            asset="BTC",
            direction=Direction.LONG,
            entry_price=67000.0,
            stop_price=65000.0,
            size=0.001,
        )

    async def test_execute(self, adapter, sample_intent):
        receipt = await adapter.execute(sample_intent)
        assert receipt.trade_intent_id == "test-intent-1"
        assert receipt.status == ExecutionStatus.FILLED
        assert receipt.fill_size == 0.001
        assert receipt.fees > 0
        # Slippage within reasonable bounds (±15 bps)
        assert abs(receipt.fill_price - 67000.0) < 67000.0 * 0.002

    async def test_cancel_order(self, adapter, sample_intent):
        receipt = await adapter.execute(sample_intent)
        # Already filled, but cancel should still work on the record
        result = await adapter.cancel_order(receipt.order_id)
        assert result is True

    async def test_cancel_nonexistent(self, adapter):
        result = await adapter.cancel_order("DOES-NOT-EXIST")
        assert result is False

    async def test_get_order_status(self, adapter, sample_intent):
        receipt = await adapter.execute(sample_intent)
        status = await adapter.get_order_status(receipt.order_id)
        assert status.order_id == receipt.order_id
        assert status.status == "closed"

    async def test_get_open_positions(self, adapter, sample_intent):
        receipt = await adapter.execute(sample_intent)
        positions = await adapter.get_open_positions("BTC")
        assert len(positions) == 1
        assert positions[0].direction == Direction.LONG
        assert positions[0].size == 0.001
