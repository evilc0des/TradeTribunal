from __future__ import annotations

from typing import Any

from agents.base import AgentOutput
from logging_config import get_logger
from schemas.enums import Verdict
from schemas.tribunal import (
    DefenseCase,
    JudgeVerdict,
    ProsecutorCase,
    RiskAssessment,
    VetoResult,
)

log = get_logger("judge_agent")

APPROVE_CONFIDENCE_THRESHOLD = 0.55
DEFER_CONFIDENCE_THRESHOLD = 0.40


class JudgeAgentOutput(AgentOutput):
    agent_name: str = "JudgeAgent"
    verdict: JudgeVerdict


class JudgeAgent:
    name: str = "JudgeAgent"

    async def run(self, context: dict[str, Any]) -> JudgeAgentOutput:
        prosecutor_case: ProsecutorCase = context["prosecutor_case"]
        defense_case: DefenseCase = context["defense_case"]
        risk_assessment: RiskAssessment = context["risk_assessment"]
        veto_results: list[VetoResult] = context.get("veto_results", [])

        # Check if any hard vetoes were triggered
        hard_vetoes = [v for v in veto_results if not v.passed]
        if hard_vetoes:
            reasons = "; ".join(v.reason for v in hard_vetoes)
            verdict = JudgeVerdict(
                verdict=Verdict.REJECT,
                reasoning=f"Hard veto(s) triggered: {reasons}",
                confidence=1.0,
            )
            log.info("judge_verdict", verdict="reject", reason="hard_veto")
            return JudgeAgentOutput(verdict=verdict)

        # Check risk vetoes
        if risk_assessment.vetoes:
            reasons = "; ".join(risk_assessment.vetoes)
            verdict = JudgeVerdict(
                verdict=Verdict.REJECT,
                reasoning=f"Risk officer vetoed: {reasons}",
                confidence=0.95,
            )
            log.info("judge_verdict", verdict="reject", reason="risk_veto")
            return JudgeAgentOutput(verdict=verdict)

        # Check defense hard objections
        if defense_case.has_hard_objections:
            hard_objs = [o.description for o in defense_case.objections if o.severity == "hard"]
            verdict = JudgeVerdict(
                verdict=Verdict.REJECT,
                reasoning=f"Defense raised hard objections: {'; '.join(hard_objs)}",
                confidence=0.9,
            )
            log.info("judge_verdict", verdict="reject", reason="defense_hard_objection")
            return JudgeAgentOutput(verdict=verdict)

        # Evaluate prosecutor confidence
        conf = prosecutor_case.confidence

        if conf >= APPROVE_CONFIDENCE_THRESHOLD and risk_assessment.tier_compliance:
            # Approve with conditions
            conditions = []
            soft_objections = [o for o in defense_case.objections if o.severity == "soft"]
            if soft_objections:
                conditions.append(f"Monitor {len(soft_objections)} soft concern(s)")
            if risk_assessment.max_loss > 0:
                conditions.append(f"Max loss capped at ${risk_assessment.max_loss:.2f}")

            verdict = JudgeVerdict(
                verdict=Verdict.APPROVE,
                reasoning=(
                    f"Prosecutor presents {conf:.0%} confidence case. "
                    f"Defense raised {len(defense_case.objections)} objection(s), none hard. "
                    f"Risk assessment passes. Trade approved."
                ),
                required_conditions=conditions,
                confidence=conf,
            )
            log.info("judge_verdict", verdict="approve", confidence=conf)
            return JudgeAgentOutput(verdict=verdict)

        if conf >= DEFER_CONFIDENCE_THRESHOLD:
            verdict = JudgeVerdict(
                verdict=Verdict.DEFER,
                reasoning=(
                    f"Prosecutor confidence at {conf:.0%} is marginal. "
                    f"Defense has {len(defense_case.objections)} objection(s). "
                    f"Deferring until signals strengthen."
                ),
                confidence=conf,
            )
            log.info("judge_verdict", verdict="defer", confidence=conf)
            return JudgeAgentOutput(verdict=verdict)

        # Low confidence — reject
        verdict = JudgeVerdict(
            verdict=Verdict.REJECT,
            reasoning=f"Prosecutor confidence too low at {conf:.0%}. No trade.",
            confidence=conf,
        )
        log.info("judge_verdict", verdict="reject", reason="low_confidence")
        return JudgeAgentOutput(verdict=verdict)
