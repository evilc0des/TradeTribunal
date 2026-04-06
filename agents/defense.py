from __future__ import annotations

from typing import Any

from agents.base import AgentOutput
from logging_config import get_logger
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.tribunal import DefenseCase, DefenseObjection, ProsecutorCase

log = get_logger("defense_agent")

WEAK_CONFIDENCE_THRESHOLD = 0.5
HIGH_NEWS_RISK_THRESHOLD = 0.6


class DefenseAgentOutput(AgentOutput):
    agent_name: str = "DefenseAgent"
    case: DefenseCase


class DefenseAgent:
    name: str = "DefenseAgent"

    async def run(self, context: dict[str, Any]) -> DefenseAgentOutput:
        dossier: ResearchDossier = context["dossier"]
        technical: TechnicalConfirmation = context["technical"]
        prosecutor_case: ProsecutorCase = context["prosecutor_case"]

        objections: list[DefenseObjection] = []
        counterarguments: list[str] = []

        # Check event blackout
        if dossier.blackout_active:
            objections.append(DefenseObjection(
                category="event_risk",
                description=f"Macro blackout active: {dossier.blackout_reason}",
                severity="hard",
            ))
            counterarguments.append("Cannot trade during macro event blackout window")

        # Check news risk
        if dossier.news_risk_score >= HIGH_NEWS_RISK_THRESHOLD:
            objections.append(DefenseObjection(
                category="event_risk",
                description=f"News risk score is {dossier.news_risk_score:.0%} — elevated event risk",
                severity="hard" if dossier.news_risk_score >= 0.8 else "soft",
            ))
            counterarguments.append("News risk is elevated — adverse event could invalidate thesis")

        # Check stale data
        if dossier.stale_data:
            objections.append(DefenseObjection(
                category="data_quality",
                description=f"Stale data in: {', '.join(dossier.stale_fields)}",
                severity="soft",
            ))
            counterarguments.append("Some data inputs are stale — thesis reliability reduced")

        # Check weak thesis
        if prosecutor_case.confidence < WEAK_CONFIDENCE_THRESHOLD:
            objections.append(DefenseObjection(
                category="weak_thesis",
                description=f"Prosecutor confidence only {prosecutor_case.confidence:.0%}",
                severity="soft",
            ))
            counterarguments.append("Thesis confidence is below acceptable threshold")

        # Check technical disagreement
        if not technical.confirms_thesis:
            objections.append(DefenseObjection(
                category="timing",
                description="Technical analysis does not confirm the thesis",
                severity="soft",
            ))
            counterarguments.append("No technical confirmation — timing risk is high")

        has_hard = any(o.severity == "hard" for o in objections)

        if has_hard:
            recommendation = "reject"
        elif len(objections) >= 3:
            recommendation = "delay"
        elif len(objections) >= 1:
            recommendation = "proceed"
        else:
            recommendation = "proceed"

        summary = f"{len(objections)} objection(s) raised, {sum(1 for o in objections if o.severity == 'hard')} hard."

        log.info(
            "defense_case_built",
            objections=len(objections),
            hard_objections=has_hard,
            recommendation=recommendation,
        )

        case = DefenseCase(
            counterarguments=counterarguments,
            objections=objections,
            recommendation=recommendation,
            has_hard_objections=has_hard,
            summary=summary,
        )

        return DefenseAgentOutput(case=case)
