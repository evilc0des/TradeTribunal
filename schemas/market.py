from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import Direction


class TickerData(BaseModel):
    asset: str = "BTC"
    bid: float
    ask: float
    last: float
    volume_24h: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def mid(self) -> float:
        return round((self.bid + self.ask) / 2, 2)


class Candle(BaseModel):
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0


class OrderStatus(BaseModel):
    order_id: str
    status: str  # "open", "closed", "canceled", "expired"
    filled_size: float = 0.0
    remaining_size: float = 0.0
    average_price: float = 0.0
    fees: float = 0.0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Position(BaseModel):
    asset: str = "BTC"
    direction: Direction
    size: float
    entry_price: float
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    liquidation_price: float | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
