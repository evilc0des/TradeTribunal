from __future__ import annotations

from typing import Any

from agents.base import AgentOutput
from agents.research_scenarios import get_scenario
from logging_config import get_logger
from schemas.research import ResearchDossier

log = get_logger("research_agent")


class ResearchAgentOutput(AgentOutput):
    agent_name: str = "ResearchAgent"
    dossier: ResearchDossier


class ResearchAgent:
    name: str = "ResearchAgent"

    async def run(self, context: dict[str, Any]) -> ResearchAgentOutput:
        scenario = context.get("scenario")
        if scenario:
            log.info("research_mock", scenario=scenario)
            dossier = get_scenario(scenario)
            return ResearchAgentOutput(dossier=dossier)

        # Future: LLM-based research from live data
        # For now, default to bullish scenario
        log.info("research_default", note="No scenario specified, using bullish default")
        dossier = get_scenario("bullish")
        return ResearchAgentOutput(dossier=dossier)
