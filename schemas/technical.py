from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import AtrRegime, TrendDirection


class TechnicalConfirmation(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    asset: str = "BTC"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    trend_direction: TrendDirection = Field(description="Higher-timeframe trend direction")
    atr_regime: AtrRegime = Field(description="Volatility regime based on ATR")
    trigger_signal: str = Field(description="Description of the timing trigger")
    confirms_thesis: bool = Field(description="Whether technical picture confirms the research thesis")
    invalidation_price: float = Field(description="Price level that invalidates the setup")
    notes: str = ""
