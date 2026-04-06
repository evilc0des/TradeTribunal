from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import IncidentSeverity, IncidentType, TreasuryTier


TIER_CONFIGS: dict[TreasuryTier, dict] = {
    TreasuryTier.TIER_0: {
        "max_position_size": 0.0,
        "daily_loss_cap": 0.0,
        "per_trade_max_loss": 0.0,
        "description": "Observe only — no trading allowed",
    },
    TreasuryTier.TIER_1: {
        "max_position_size": 0.001,
        "daily_loss_cap": 50.0,
        "per_trade_max_loss": 25.0,
        "description": "Tiny size — first paper trades",
    },
    TreasuryTier.TIER_2: {
        "max_position_size": 0.005,
        "daily_loss_cap": 150.0,
        "per_trade_max_loss": 75.0,
        "description": "Small size — validated behavior",
    },
    TreasuryTier.TIER_3: {
        "max_position_size": 0.01,
        "daily_loss_cap": 300.0,
        "per_trade_max_loss": 150.0,
        "description": "Moderate size — strong consistency",
    },
}


class TreasuryTierSnapshot(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    current_tier: TreasuryTier = TreasuryTier.TIER_0
    max_position_size: float = 0.0
    daily_loss_cap: float = 0.0
    per_trade_max_loss: float = 0.0
    promotion_progress: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Progress toward next tier promotion"
    )
    demotion_risk: float = Field(
        default=0.0, ge=0.0, le=1.0, description="Risk of being demoted"
    )
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_tier(cls, tier: TreasuryTier, **kwargs) -> TreasuryTierSnapshot:
        config = TIER_CONFIGS[tier]
        return cls(
            current_tier=tier,
            max_position_size=config["max_position_size"],
            daily_loss_cap=config["daily_loss_cap"],
            per_trade_max_loss=config["per_trade_max_loss"],
            **kwargs,
        )


class IncidentRecord(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    incident_type: IncidentType
    severity: IncidentSeverity
    description: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    penalty_applied: float = 0.0
    resolved: bool = False
