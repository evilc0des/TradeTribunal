from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from schemas.enums import Direction, Verdict


class ProsecutorCase(BaseModel):
    thesis: str = Field(description="The bullish or bearish case")
    direction: Direction
    catalyst: str = Field(description="What drives the trade")
    invalidation: str = Field(description="What would invalidate the thesis")
    confidence: float = Field(ge=0.0, le=1.0)
    supporting_evidence: list[str] = Field(default_factory=list)


class DefenseObjection(BaseModel):
    category: str  # "event_risk", "data_quality", "weak_thesis", "timing", "conflicting_evidence"
    description: str
    severity: str  # "hard" (blocks trade), "soft" (concern only)


class DefenseCase(BaseModel):
    counterarguments: list[str] = Field(default_factory=list)
    objections: list[DefenseObjection] = Field(default_factory=list)
    recommendation: str = Field(description="proceed, delay, or reject")
    has_hard_objections: bool = Field(default=False)
    summary: str = ""


class RiskAssessment(BaseModel):
    position_size: float = Field(ge=0.0, description="Position size in asset units")
    stop_price: float = Field(description="Stop loss price")
    max_loss: float = Field(ge=0.0, description="Maximum loss in USD")
    tier_compliance: bool = Field(description="Whether trade complies with current treasury tier")
    daily_risk_ok: bool = Field(default=True, description="Within daily risk limits")
    vetoes: list[str] = Field(default_factory=list, description="List of risk vetoes")
    notes: str = ""


class JudgeVerdict(BaseModel):
    verdict: Verdict
    reasoning: str = Field(description="Summary of the judge's reasoning")
    required_conditions: list[str] = Field(
        default_factory=list, description="Conditions that must hold for the trade to proceed"
    )
    confidence: float = Field(ge=0.0, le=1.0)


class VetoResult(BaseModel):
    rule_name: str
    passed: bool
    reason: str = ""


class TribunalTranscript(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    prosecutor_case: ProsecutorCase
    defense_case: DefenseCase
    risk_assessment: RiskAssessment
    veto_results: list[VetoResult] = Field(default_factory=list)
    judge_verdict: JudgeVerdict

    final_verdict: Verdict = Field(description="The binding verdict after all checks")
    vetoed: bool = Field(default=False, description="Whether a hard veto overrode the judge")
    veto_reason: str = ""
