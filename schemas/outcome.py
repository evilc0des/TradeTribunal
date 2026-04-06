from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import ExitReason


class OutcomeRecord(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    trade_intent_id: str
    execution_receipt_id: str = ""
    asset: str = "BTC"
    entry_price: float
    exit_price: float | None = None
    pnl: float = 0.0
    pnl_pct: float = 0.0
    duration_seconds: int = 0
    exit_reason: ExitReason | None = None
    is_open: bool = True
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    notes: str = ""
