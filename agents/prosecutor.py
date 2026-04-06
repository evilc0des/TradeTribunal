from __future__ import annotations

from typing import Any

from agents.base import AgentOutput
from logging_config import get_logger
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.tribunal import ProsecutorCase

log = get_logger("prosecutor_agent")

CONFIDENCE_THRESHOLD = 0.5


class ProsecutorAgentOutput(AgentOutput):
    agent_name: str = "ProsecutorAgent"
    case: ProsecutorCase


class ProsecutorAgent:
    name: str = "ProsecutorAgent"

    async def run(self, context: dict[str, Any]) -> ProsecutorAgentOutput:
        dossier: ResearchDossier = context["dossier"]
        technical: TechnicalConfirmation = context["technical"]

        log.info(
            "prosecutor_building_case",
            direction=dossier.direction,
            confidence=dossier.confidence,
            confirms=technical.confirms_thesis,
        )

        evidence = []
        if dossier.confidence >= CONFIDENCE_THRESHOLD:
            evidence.append(f"Research confidence: {dossier.confidence:.0%}")
        if technical.confirms_thesis:
            evidence.append(f"Technical confirms: {technical.trigger_signal}")
        if dossier.fed_stance in ("dovish", "hawkish"):
            evidence.append(f"Fed stance is {dossier.fed_stance}")
        if dossier.open_interest_context:
            evidence.append(f"OI context: {dossier.open_interest_context}")
        if dossier.seasonality_bias != "neutral":
            evidence.append(f"Seasonality: {dossier.seasonality_bias}")

        # Confidence is boosted if technical confirms, dampened if not
        adjusted_confidence = dossier.confidence
        if technical.confirms_thesis:
            adjusted_confidence = min(1.0, adjusted_confidence + 0.1)
        else:
            adjusted_confidence = max(0.0, adjusted_confidence - 0.15)

        case = ProsecutorCase(
            thesis=dossier.directional_thesis,
            direction=dossier.direction,
            catalyst=dossier.macro_events[0].description if dossier.macro_events else "No specific catalyst",
            invalidation=f"Price breaks {technical.invalidation_price}" if technical.invalidation_price else "No clear invalidation level",
            confidence=adjusted_confidence,
            supporting_evidence=evidence,
        )

        return ProsecutorAgentOutput(case=case)
