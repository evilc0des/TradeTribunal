from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

from schemas.enums import AtrRegime, TrendDirection, Direction
from schemas.technical import TechnicalConfirmation

TECHNICAL_SCENARIOS: dict[str, TechnicalConfirmation] = {
    "bullish": TechnicalConfirmation(
        id="tech-bullish-001",
        trend_direction=TrendDirection.UP,
        atr_regime=AtrRegime.NORMAL,
        trigger_signal="4H bullish engulfing at support with rising volume",
        confirms_thesis=True,
        invalidation_price=62500.0,
        notes="Higher timeframe uptrend intact, pullback to support held",
    ),
    "bearish": TechnicalConfirmation(
        id="tech-bearish-001",
        trend_direction=TrendDirection.DOWN,
        atr_regime=AtrRegime.HIGH,
        trigger_signal="4H bearish break of structure below key support",
        confirms_thesis=True,
        invalidation_price=69500.0,
        notes="Lower highs and lower lows forming, breakdown confirmed",
    ),
    "blackout": TechnicalConfirmation(
        id="tech-blackout-001",
        trend_direction=TrendDirection.SIDEWAYS,
        atr_regime=AtrRegime.LOW,
        trigger_signal="No clear trigger — range-bound ahead of macro event",
        confirms_thesis=False,
        invalidation_price=0.0,
        notes="Market consolidating before event, no directional trigger",
    ),
    "conflicting": TechnicalConfirmation(
        id="tech-conflicting-001",
        trend_direction=TrendDirection.UP,
        atr_regime=AtrRegime.NORMAL,
        trigger_signal="Weak 1H bounce at minor support — trigger is marginal",
        confirms_thesis=False,
        invalidation_price=64000.0,
        notes="Trend is technically up but trigger quality is poor, not confirming",
    ),
}


from typing import Any
from agents.base import AgentOutput
from logging_config import get_logger

log = get_logger("technical_agent")


class TechnicalAgentOutput(AgentOutput):
    agent_name: str = "TechnicalSignalAgent"
    confirmation: TechnicalConfirmation


class TechnicalSignalAgent:
    name: str = "TechnicalSignalAgent"

    async def run(self, context: dict[str, Any]) -> TechnicalAgentOutput:
        scenario = context.get("scenario", "bullish")
        log.info("technical_mock", scenario=scenario)

        if scenario not in TECHNICAL_SCENARIOS:
            scenario = "bullish"

        confirmation = TECHNICAL_SCENARIOS[scenario].model_copy(deep=True)
        confirmation.id = f"tech-{scenario}-{uuid.uuid4().hex[:8]}"
        return TechnicalAgentOutput(confirmation=confirmation)
