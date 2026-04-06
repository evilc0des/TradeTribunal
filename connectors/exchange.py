from __future__ import annotations

from typing import Protocol, runtime_checkable

from schemas.enums import ExecutionStatus
from schemas.market import Candle, OrderStatus, Position, TickerData
from schemas.trade import ExecutionReceipt, TradeIntent


@runtime_checkable
class MarketDataAdapter(Protocol):
    """Protocol for fetching market data from an exchange."""

    async def get_ticker(self, asset: str = "BTC") -> TickerData: ...

    async def get_ohlc(
        self, asset: str = "BTC", interval: int = 60, count: int = 100
    ) -> list[Candle]: ...

    async def get_account_balance(self) -> dict[str, float]: ...


@runtime_checkable
class ExecutionAdapter(Protocol):
    """Protocol for executing trades on an exchange."""

    async def execute(self, intent: TradeIntent) -> ExecutionReceipt: ...

    async def cancel_order(self, order_id: str) -> bool: ...

    async def get_order_status(self, order_id: str) -> OrderStatus: ...

    async def get_open_positions(self, asset: str = "BTC") -> list[Position]: ...
