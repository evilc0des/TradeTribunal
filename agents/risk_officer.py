from __future__ import annotations

from typing import Any

from agents.base import AgentOutput
from logging_config import get_logger
from schemas.enums import TreasuryTier
from schemas.tribunal import ProsecutorCase, RiskAssessment
from schemas.treasury import TreasuryTierSnapshot

log = get_logger("risk_officer_agent")

# Mock BTC price for position sizing in mock mode
MOCK_BTC_PRICE = 67000.0


class RiskOfficerOutput(AgentOutput):
    agent_name: str = "RiskOfficerAgent"
    assessment: RiskAssessment


class RiskOfficerAgent:
    name: str = "RiskOfficerAgent"

    async def run(self, context: dict[str, Any]) -> RiskOfficerOutput:
        prosecutor_case: ProsecutorCase = context["prosecutor_case"]
        treasury: TreasuryTierSnapshot = context["treasury_snapshot"]
        daily_loss_used: float = context.get("daily_loss_used", 0.0)

        vetoes: list[str] = []

        # Tier 0 cannot trade
        if treasury.current_tier == TreasuryTier.TIER_0:
            vetoes.append("Treasury tier 0 — observe only, no trading allowed")

        # Position sizing based on treasury tier
        position_size = treasury.max_position_size

        # Stop price from prosecutor invalidation
        stop_price = float(prosecutor_case.invalidation.split()[-1]) if prosecutor_case.invalidation.replace(".", "").replace(" ", "").replace("Price breaks", "").strip().replace(".", "").isdigit() else 0.0
        # Simpler: use context if available
        stop_price = context.get("stop_price", 0.0)

        # Calculate max loss
        if stop_price > 0 and position_size > 0:
            entry_price = context.get("entry_price", MOCK_BTC_PRICE)
            price_diff = abs(entry_price - stop_price)
            max_loss = price_diff * position_size
        else:
            max_loss = treasury.per_trade_max_loss

        # Check per-trade max loss
        if max_loss > treasury.per_trade_max_loss and treasury.per_trade_max_loss > 0:
            vetoes.append(
                f"Max loss ${max_loss:.2f} exceeds per-trade limit ${treasury.per_trade_max_loss:.2f}"
            )

        # Check daily loss cap
        remaining_daily = treasury.daily_loss_cap - daily_loss_used
        if max_loss > remaining_daily and treasury.daily_loss_cap > 0:
            vetoes.append(
                f"Max loss ${max_loss:.2f} would breach daily cap "
                f"(${daily_loss_used:.2f} used of ${treasury.daily_loss_cap:.2f})"
            )

        tier_compliance = len(vetoes) == 0
        daily_risk_ok = remaining_daily >= max_loss if treasury.daily_loss_cap > 0 else True

        log.info(
            "risk_assessment",
            position_size=position_size,
            max_loss=max_loss,
            tier_compliance=tier_compliance,
            vetoes=len(vetoes),
        )

        assessment = RiskAssessment(
            position_size=position_size,
            stop_price=stop_price,
            max_loss=max_loss,
            tier_compliance=tier_compliance,
            daily_risk_ok=daily_risk_ok,
            vetoes=vetoes,
        )

        return RiskOfficerOutput(assessment=assessment)
