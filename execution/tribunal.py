from __future__ import annotations

import uuid

from agents.defense import DefenseAgent
from agents.judge import JudgeAgent
from agents.prosecutor import ProsecutorAgent
from agents.risk_officer import RiskOfficerAgent
from execution.veto_rules import run_veto_checks
from logging_config import get_logger
from schemas.enums import Verdict
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.tribunal import TribunalTranscript
from schemas.treasury import TreasuryTierSnapshot

log = get_logger("tribunal_engine")


class TribunalEngine:
    def __init__(self) -> None:
        self.prosecutor = ProsecutorAgent()
        self.defense = DefenseAgent()
        self.risk_officer = RiskOfficerAgent()
        self.judge = JudgeAgent()

    async def run_tribunal(
        self,
        dossier: ResearchDossier,
        technical: TechnicalConfirmation,
        treasury_snapshot: TreasuryTierSnapshot,
        daily_loss_used: float = 0.0,
    ) -> TribunalTranscript:
        tribunal_id = f"tribunal-{uuid.uuid4().hex[:12]}"
        log.info("tribunal_start", id=tribunal_id, asset=dossier.asset)

        # 1. Prosecutor builds the case
        prosecutor_output = await self.prosecutor.run({
            "dossier": dossier,
            "technical": technical,
        })

        # 2. Defense challenges the case
        defense_output = await self.defense.run({
            "dossier": dossier,
            "technical": technical,
            "prosecutor_case": prosecutor_output.case,
        })

        # 3. Risk Officer evaluates
        risk_output = await self.risk_officer.run({
            "prosecutor_case": prosecutor_output.case,
            "treasury_snapshot": treasury_snapshot,
            "daily_loss_used": daily_loss_used,
            "stop_price": technical.invalidation_price,
        })

        # 4. Run hard veto checks
        veto_results = run_veto_checks(dossier, technical, treasury_snapshot)
        any_veto_failed = any(not v.passed for v in veto_results)

        # 5. Judge makes final decision (receives veto results)
        judge_output = await self.judge.run({
            "prosecutor_case": prosecutor_output.case,
            "defense_case": defense_output.case,
            "risk_assessment": risk_output.assessment,
            "veto_results": veto_results,
        })

        # Determine final verdict
        if any_veto_failed:
            final_verdict = Verdict.REJECT
            veto_reasons = [v.reason for v in veto_results if not v.passed]
            vetoed = True
            veto_reason = "; ".join(veto_reasons)
        else:
            final_verdict = judge_output.verdict.verdict
            vetoed = False
            veto_reason = ""

        transcript = TribunalTranscript(
            id=tribunal_id,
            prosecutor_case=prosecutor_output.case,
            defense_case=defense_output.case,
            risk_assessment=risk_output.assessment,
            veto_results=veto_results,
            judge_verdict=judge_output.verdict,
            final_verdict=final_verdict,
            vetoed=vetoed,
            veto_reason=veto_reason,
        )

        log.info(
            "tribunal_complete",
            id=tribunal_id,
            final_verdict=final_verdict,
            vetoed=vetoed,
        )

        return transcript
