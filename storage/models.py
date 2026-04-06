from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ResearchDossierRecord(Base):
    __tablename__ = "research_dossiers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asset: Mapped[str] = mapped_column(String(16), default="BTC")
    direction: Mapped[str] = mapped_column(String(16))
    confidence: Mapped[float] = mapped_column(Float)
    news_risk_score: Mapped[float] = mapped_column(Float)
    fed_stance: Mapped[str] = mapped_column(String(32))
    regime_label: Mapped[str] = mapped_column(String(32))
    directional_thesis: Mapped[str] = mapped_column(Text)
    blackout_active: Mapped[bool] = mapped_column(Boolean, default=False)
    raw_json: Mapped[str] = mapped_column(Text)  # Full serialized dossier
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class TechnicalConfirmationRecord(Base):
    __tablename__ = "technical_confirmations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asset: Mapped[str] = mapped_column(String(16), default="BTC")
    trend_direction: Mapped[str] = mapped_column(String(16))
    atr_regime: Mapped[str] = mapped_column(String(16))
    confirms_thesis: Mapped[bool] = mapped_column(Boolean)
    invalidation_price: Mapped[float] = mapped_column(Float)
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class TribunalVerdictRecord(Base):
    __tablename__ = "tribunal_verdicts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    final_verdict: Mapped[str] = mapped_column(String(16))
    vetoed: Mapped[bool] = mapped_column(Boolean, default=False)
    veto_reason: Mapped[str] = mapped_column(Text, default="")
    judge_confidence: Mapped[float] = mapped_column(Float)
    raw_json: Mapped[str] = mapped_column(Text)  # Full transcript
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class TradeIntentRecord(Base):
    __tablename__ = "trade_intents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tribunal_id: Mapped[str] = mapped_column(String(64))
    asset: Mapped[str] = mapped_column(String(16), default="BTC")
    direction: Mapped[str] = mapped_column(String(16))
    entry_price: Mapped[float] = mapped_column(Float)
    stop_price: Mapped[float] = mapped_column(Float)
    size: Mapped[float] = mapped_column(Float)
    intent_hash: Mapped[str] = mapped_column(String(256), default="")
    signature: Mapped[str] = mapped_column(Text, default="")
    signer_address: Mapped[str] = mapped_column(String(64), default="")
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ExecutionReceiptRecord(Base):
    __tablename__ = "execution_receipts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    trade_intent_id: Mapped[str] = mapped_column(String(64))
    order_id: Mapped[str] = mapped_column(String(128), default="")
    fill_price: Mapped[float] = mapped_column(Float)
    fill_size: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(32))
    fees: Mapped[float] = mapped_column(Float, default=0.0)
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class OutcomeRecordDB(Base):
    __tablename__ = "outcomes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    trade_intent_id: Mapped[str] = mapped_column(String(64))
    execution_receipt_id: Mapped[str] = mapped_column(String(64), default="")
    asset: Mapped[str] = mapped_column(String(16), default="BTC")
    entry_price: Mapped[float] = mapped_column(Float)
    exit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    pnl: Mapped[float] = mapped_column(Float, default=0.0)
    pnl_pct: Mapped[float] = mapped_column(Float, default=0.0)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    exit_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ReputationSnapshotRecord(Base):
    __tablename__ = "reputation_snapshots"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64))
    total_score: Mapped[float] = mapped_column(Float)
    pnl_score: Mapped[float] = mapped_column(Float)
    drawdown_penalty: Mapped[float] = mapped_column(Float)
    validation_score: Mapped[float] = mapped_column(Float)
    incident_penalty: Mapped[float] = mapped_column(Float)
    consistency_bonus: Mapped[float] = mapped_column(Float)
    trades_count: Mapped[int] = mapped_column(Integer)
    win_rate: Mapped[float] = mapped_column(Float)
    max_drawdown_pct: Mapped[float] = mapped_column(Float)
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class TreasuryTierRecord(Base):
    __tablename__ = "treasury_tiers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    current_tier: Mapped[str] = mapped_column(String(16))
    max_position_size: Mapped[float] = mapped_column(Float)
    daily_loss_cap: Mapped[float] = mapped_column(Float)
    per_trade_max_loss: Mapped[float] = mapped_column(Float)
    promotion_progress: Mapped[float] = mapped_column(Float, default=0.0)
    demotion_risk: Mapped[float] = mapped_column(Float, default=0.0)
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class IncidentRecordDB(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    incident_type: Mapped[str] = mapped_column(String(64))
    severity: Mapped[str] = mapped_column(String(16))
    description: Mapped[str] = mapped_column(Text)
    penalty_applied: Mapped[float] = mapped_column(Float, default=0.0)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class CycleRecord(Base):
    __tablename__ = "cycles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario: Mapped[str] = mapped_column(String(64), default="")
    research_dossier_id: Mapped[str] = mapped_column(String(64))
    technical_confirmation_id: Mapped[str] = mapped_column(String(64))
    tribunal_id: Mapped[str] = mapped_column(String(64))
    trade_intent_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    execution_receipt_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    outcome_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    final_verdict: Mapped[str] = mapped_column(String(16))
    raw_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class ValidationRecord(Base):
    __tablename__ = "validations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    cycle_id: Mapped[str] = mapped_column(String(64))
    overall_score: Mapped[float] = mapped_column(Float, default=0.0)
    checkpoints_passed: Mapped[int] = mapped_column(Integer, default=0)
    checkpoints_total: Mapped[int] = mapped_column(Integer, default=0)
    request_json: Mapped[str] = mapped_column(Text)
    response_json: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class AgentIdentityRecord(Base):
    __tablename__ = "agent_identities"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(128), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    wallet_address: Mapped[str] = mapped_column(String(64), default="")
    capabilities: Mapped[str] = mapped_column(Text, default="[]")  # JSON list
    status: Mapped[str] = mapped_column(String(32), default="pending")
    metadata_uri: Mapped[str] = mapped_column(Text, default="")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
