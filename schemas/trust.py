from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


class ValidationCheckpoint(BaseModel):
    name: str  # "research_completeness", "risk_compliance", "execution_integrity", "outcome_integrity"
    passed: bool
    evidence_hash: str = ""
    details: str = ""


class ValidationRequestPayload(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    trade_intent_id: str
    checkpoints: list[ValidationCheckpoint] = Field(default_factory=list)
    evidence_hashes: list[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ValidationResponsePayload(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    request_id: str
    validator_id: str = ""
    overall_score: float = Field(ge=0.0, le=1.0)
    checkpoint_scores: dict[str, float] = Field(default_factory=dict)
    comments: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ReputationSnapshot(BaseModel):
    id: str = Field(default="", description="Unique identifier")
    agent_id: str = "trade_tribunal_v1"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    pnl_score: float = 0.0
    drawdown_penalty: float = 0.0
    validation_score: float = 0.0
    incident_penalty: float = 0.0
    consistency_bonus: float = 0.0
    total_score: float = 0.0

    trades_count: int = 0
    win_rate: float = 0.0
    max_drawdown_pct: float = 0.0
