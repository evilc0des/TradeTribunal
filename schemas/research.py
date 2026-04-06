from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import Direction, RegimeLabel


class MacroEvent(BaseModel):
    name: str
    timestamp: datetime
    impact: str  # "high", "medium", "low"
    description: str = ""


class ResearchDossier(BaseModel):
    id: str = Field(default="", description="Unique identifier for this dossier")
    asset: str = "BTC"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Core research fields
    macro_events: list[MacroEvent] = Field(default_factory=list)
    news_risk_score: float = Field(ge=0.0, le=1.0, description="0=safe, 1=extreme risk")
    fed_stance: str = Field(default="neutral", description="dovish, neutral, hawkish")
    open_interest_context: str = Field(default="", description="Rising, declining, flat, etc.")
    seasonality_bias: str = Field(default="neutral", description="bullish, bearish, neutral")
    regime_label: RegimeLabel = RegimeLabel.NEUTRAL
    directional_thesis: str = Field(description="The core thesis for the trade direction")
    direction: Direction = Field(description="Proposed trade direction")
    confidence: float = Field(ge=0.0, le=1.0, description="0=no confidence, 1=max confidence")

    # Metadata
    data_sources: list[str] = Field(default_factory=list)
    blackout_active: bool = Field(default=False, description="Major event blackout active")
    blackout_reason: str = ""
    stale_data: bool = Field(default=False, description="Any data sources are stale")
    stale_fields: list[str] = Field(default_factory=list)
