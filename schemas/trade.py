from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import Direction, ExecutionStatus


class TradeIntent(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    tribunal_id: str = Field(description="ID of the tribunal transcript that approved this")
    asset: str = "BTC"
    direction: Direction
    entry_price: float
    stop_price: float
    take_profit: float | None = None
    size: float = Field(ge=0.0, description="Position size in asset units")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Signing fields (populated after signing)
    intent_hash: str = ""
    signature: str = ""
    signer_address: str = ""


class ExecutionReceipt(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    trade_intent_id: str
    order_id: str = ""
    fill_price: float
    fill_size: float
    status: ExecutionStatus
    fees: float = 0.0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_response: dict = Field(default_factory=dict)
