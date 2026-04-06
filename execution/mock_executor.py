from __future__ import annotations

import random
import uuid
from datetime import datetime, timezone

from logging_config import get_logger
from schemas.enums import Direction, ExecutionStatus
from schemas.market import Candle, OrderStatus, Position, TickerData
from schemas.trade import ExecutionReceipt, TradeIntent

log = get_logger("mock_executor")

# Simulated slippage range (basis points)
SLIPPAGE_BPS_RANGE = (-5, 15)
# Simulated fee rate
FEE_RATE = 0.001  # 0.1%
# Default mock BTC price
DEFAULT_MOCK_PRICE = 67000.0


class MockMarketDataAdapter:
    """Mock market data adapter returning configurable prices."""

    def __init__(self, default_price: float = DEFAULT_MOCK_PRICE) -> None:
        self.default_price = default_price
        self._balances: dict[str, float] = {"USD": 100_000.0, "BTC": 0.0}

    async def get_ticker(self, asset: str = "BTC") -> TickerData:
        spread = self.default_price * 0.0002  # 2 bps spread
        return TickerData(
            asset=asset,
            bid=round(self.default_price - spread / 2, 2),
            ask=round(self.default_price + spread / 2, 2),
            last=self.default_price,
            volume_24h=random.uniform(5000, 25000),
        )

    async def get_ohlc(
        self, asset: str = "BTC", interval: int = 60, count: int = 100
    ) -> list[Candle]:
        candles = []
        base = self.default_price
        now = datetime.now(timezone.utc)
        for i in range(count):
            noise = random.uniform(-0.02, 0.02)
            o = round(base * (1 + noise), 2)
            c = round(base * (1 + random.uniform(-0.02, 0.02)), 2)
            h = round(max(o, c) * (1 + random.uniform(0, 0.01)), 2)
            low = round(min(o, c) * (1 - random.uniform(0, 0.01)), 2)
            candles.append(
                Candle(
                    timestamp=datetime.fromtimestamp(
                        now.timestamp() - (count - i) * interval * 60, tz=timezone.utc
                    ),
                    open=o,
                    high=h,
                    low=low,
                    close=c,
                    volume=random.uniform(10, 500),
                )
            )
        return candles

    async def get_account_balance(self) -> dict[str, float]:
        return dict(self._balances)


class MockExecutionAdapter:
    """Mock execution adapter for testing without a real exchange."""

    def __init__(self) -> None:
        self._orders: dict[str, dict] = {}
        self._positions: list[Position] = []

    async def execute(self, intent: TradeIntent) -> ExecutionReceipt:
        # Simulate small slippage
        slippage_bps = random.randint(*SLIPPAGE_BPS_RANGE)
        slippage_factor = 1 + (slippage_bps / 10_000)
        fill_price = round(intent.entry_price * slippage_factor, 2)
        fill_size = intent.size
        fees = round(fill_price * fill_size * FEE_RATE, 4)

        order_id = f"MOCK-{uuid.uuid4().hex[:8].upper()}"

        receipt = ExecutionReceipt(
            id=f"exec-{uuid.uuid4().hex[:12]}",
            trade_intent_id=intent.id,
            order_id=order_id,
            fill_price=fill_price,
            fill_size=fill_size,
            status=ExecutionStatus.FILLED,
            fees=fees,
            raw_response={
                "mock": True,
                "slippage_bps": slippage_bps,
                "original_price": intent.entry_price,
            },
        )

        # Track order and position
        self._orders[order_id] = {
            "status": "closed",
            "fill_price": fill_price,
            "fill_size": fill_size,
            "fees": fees,
        }
        self._positions.append(
            Position(
                asset=intent.asset,
                direction=intent.direction,
                size=fill_size,
                entry_price=fill_price,
                current_price=fill_price,
            )
        )

        log.info(
            "mock_execution",
            intent_id=intent.id,
            direction=intent.direction,
            fill_price=fill_price,
            fill_size=fill_size,
            slippage_bps=slippage_bps,
            fees=fees,
        )

        return receipt

    async def cancel_order(self, order_id: str) -> bool:
        if order_id in self._orders:
            self._orders[order_id]["status"] = "canceled"
            log.info("mock_cancel", order_id=order_id)
            return True
        log.warning("mock_cancel_not_found", order_id=order_id)
        return False

    async def get_order_status(self, order_id: str) -> OrderStatus:
        order = self._orders.get(order_id)
        if order:
            return OrderStatus(
                order_id=order_id,
                status=order["status"],
                filled_size=order.get("fill_size", 0.0),
                remaining_size=0.0,
                average_price=order.get("fill_price", 0.0),
                fees=order.get("fees", 0.0),
            )
        return OrderStatus(order_id=order_id, status="unknown")

    async def get_open_positions(self, asset: str = "BTC") -> list[Position]:
        return [p for p in self._positions if p.asset == asset]
