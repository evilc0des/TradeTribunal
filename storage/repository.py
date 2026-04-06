from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from logging_config import get_logger
from schemas.outcome import OutcomeRecord
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import IncidentRecord, TreasuryTierSnapshot
from schemas.tribunal import TribunalTranscript
from schemas.trust import ReputationSnapshot
from storage.models import (
    AgentIdentityRecord,
    CycleRecord,
    ExecutionReceiptRecord,
    IncidentRecordDB,
    OutcomeRecordDB,
    ReputationSnapshotRecord,
    ResearchDossierRecord,
    TechnicalConfirmationRecord,
    TradeIntentRecord,
    TreasuryTierRecord,
    TribunalVerdictRecord,
    ValidationRecord,
)

log = get_logger("repository")


def _gen_id(prefix: str = "") -> str:
    return f"{prefix}{uuid.uuid4().hex[:12]}"


async def save_dossier(session: AsyncSession, dossier: ResearchDossier) -> str:
    if not dossier.id:
        dossier.id = _gen_id("research-")
    record = ResearchDossierRecord(
        id=dossier.id,
        asset=dossier.asset,
        direction=dossier.direction.value,
        confidence=dossier.confidence,
        news_risk_score=dossier.news_risk_score,
        fed_stance=dossier.fed_stance,
        regime_label=dossier.regime_label.value,
        directional_thesis=dossier.directional_thesis,
        blackout_active=dossier.blackout_active,
        raw_json=dossier.model_dump_json(),
        timestamp=dossier.timestamp,
    )
    session.add(record)
    await session.flush()
    return dossier.id


async def save_technical(session: AsyncSession, tech: TechnicalConfirmation) -> str:
    if not tech.id:
        tech.id = _gen_id("tech-")
    record = TechnicalConfirmationRecord(
        id=tech.id,
        asset=tech.asset,
        trend_direction=tech.trend_direction.value,
        atr_regime=tech.atr_regime.value,
        confirms_thesis=tech.confirms_thesis,
        invalidation_price=tech.invalidation_price,
        raw_json=tech.model_dump_json(),
        timestamp=tech.timestamp,
    )
    session.add(record)
    await session.flush()
    return tech.id


async def save_verdict(session: AsyncSession, transcript: TribunalTranscript) -> str:
    if not transcript.id:
        transcript.id = _gen_id("tribunal-")
    record = TribunalVerdictRecord(
        id=transcript.id,
        final_verdict=transcript.final_verdict.value,
        vetoed=transcript.vetoed,
        veto_reason=transcript.veto_reason,
        judge_confidence=transcript.judge_verdict.confidence,
        raw_json=transcript.model_dump_json(),
        timestamp=transcript.timestamp,
    )
    session.add(record)
    await session.flush()
    return transcript.id


async def save_intent(session: AsyncSession, intent: TradeIntent) -> str:
    if not intent.id:
        intent.id = _gen_id("intent-")
    record = TradeIntentRecord(
        id=intent.id,
        tribunal_id=intent.tribunal_id,
        asset=intent.asset,
        direction=intent.direction.value,
        entry_price=intent.entry_price,
        stop_price=intent.stop_price,
        size=intent.size,
        intent_hash=intent.intent_hash,
        signature=intent.signature,
        signer_address=intent.signer_address,
        raw_json=intent.model_dump_json(),
        timestamp=intent.timestamp,
    )
    session.add(record)
    await session.flush()
    return intent.id


async def save_execution(session: AsyncSession, receipt: ExecutionReceipt) -> str:
    if not receipt.id:
        receipt.id = _gen_id("exec-")
    record = ExecutionReceiptRecord(
        id=receipt.id,
        trade_intent_id=receipt.trade_intent_id,
        order_id=receipt.order_id,
        fill_price=receipt.fill_price,
        fill_size=receipt.fill_size,
        status=receipt.status.value,
        fees=receipt.fees,
        raw_json=receipt.model_dump_json(),
        timestamp=receipt.timestamp,
    )
    session.add(record)
    await session.flush()
    return receipt.id


async def save_outcome(session: AsyncSession, outcome: OutcomeRecord) -> str:
    if not outcome.id:
        outcome.id = _gen_id("outcome-")
    record = OutcomeRecordDB(
        id=outcome.id,
        trade_intent_id=outcome.trade_intent_id,
        execution_receipt_id=outcome.execution_receipt_id,
        asset=outcome.asset,
        entry_price=outcome.entry_price,
        exit_price=outcome.exit_price,
        pnl=outcome.pnl,
        pnl_pct=outcome.pnl_pct,
        duration_seconds=outcome.duration_seconds,
        exit_reason=outcome.exit_reason.value if outcome.exit_reason else None,
        is_open=outcome.is_open,
        raw_json=outcome.model_dump_json(),
        timestamp=outcome.timestamp,
    )
    session.add(record)
    await session.flush()
    return outcome.id


async def save_reputation(session: AsyncSession, snapshot: ReputationSnapshot) -> str:
    if not snapshot.id:
        snapshot.id = _gen_id("rep-")
    record = ReputationSnapshotRecord(
        id=snapshot.id,
        agent_id=snapshot.agent_id,
        total_score=snapshot.total_score,
        pnl_score=snapshot.pnl_score,
        drawdown_penalty=snapshot.drawdown_penalty,
        validation_score=snapshot.validation_score,
        incident_penalty=snapshot.incident_penalty,
        consistency_bonus=snapshot.consistency_bonus,
        trades_count=snapshot.trades_count,
        win_rate=snapshot.win_rate,
        max_drawdown_pct=snapshot.max_drawdown_pct,
        raw_json=snapshot.model_dump_json(),
        timestamp=snapshot.timestamp,
    )
    session.add(record)
    await session.flush()
    return snapshot.id


async def save_treasury_tier(session: AsyncSession, snapshot: TreasuryTierSnapshot) -> str:
    if not snapshot.id:
        snapshot.id = _gen_id("treasury-")
    record = TreasuryTierRecord(
        id=snapshot.id,
        current_tier=snapshot.current_tier.value,
        max_position_size=snapshot.max_position_size,
        daily_loss_cap=snapshot.daily_loss_cap,
        per_trade_max_loss=snapshot.per_trade_max_loss,
        promotion_progress=snapshot.promotion_progress,
        demotion_risk=snapshot.demotion_risk,
        raw_json=snapshot.model_dump_json(),
        timestamp=snapshot.timestamp,
    )
    session.add(record)
    await session.flush()
    return snapshot.id


async def save_incident(session: AsyncSession, incident: IncidentRecord) -> str:
    if not incident.id:
        incident.id = _gen_id("incident-")
    record = IncidentRecordDB(
        id=incident.id,
        incident_type=incident.incident_type.value,
        severity=incident.severity.value,
        description=incident.description,
        penalty_applied=incident.penalty_applied,
        resolved=incident.resolved,
        timestamp=incident.timestamp,
    )
    session.add(record)
    await session.flush()
    return incident.id


async def save_cycle(
    session: AsyncSession,
    cycle_id: str,
    scenario: str,
    research_id: str,
    technical_id: str,
    tribunal_id: str,
    final_verdict: str,
    trade_intent_id: str | None = None,
    execution_receipt_id: str | None = None,
    outcome_id: str | None = None,
    raw_json: str = "{}",
) -> str:
    record = CycleRecord(
        id=cycle_id,
        scenario=scenario,
        research_dossier_id=research_id,
        technical_confirmation_id=technical_id,
        tribunal_id=tribunal_id,
        trade_intent_id=trade_intent_id,
        execution_receipt_id=execution_receipt_id,
        outcome_id=outcome_id,
        final_verdict=final_verdict,
        raw_json=raw_json,
    )
    session.add(record)
    await session.flush()
    return cycle_id


# --- Query functions ---

async def get_all_cycles(session: AsyncSession) -> list[CycleRecord]:
    result = await session.execute(
        select(CycleRecord).order_by(CycleRecord.timestamp.desc())
    )
    return list(result.scalars().all())


async def get_cycle_by_id(session: AsyncSession, cycle_id: str) -> CycleRecord | None:
    result = await session.execute(select(CycleRecord).where(CycleRecord.id == cycle_id))
    return result.scalar_one_or_none()


async def get_tribunal_by_id(session: AsyncSession, tribunal_id: str) -> TribunalVerdictRecord | None:
    result = await session.execute(
        select(TribunalVerdictRecord).where(TribunalVerdictRecord.id == tribunal_id)
    )
    return result.scalar_one_or_none()


async def get_latest_treasury_tier(session: AsyncSession) -> TreasuryTierRecord | None:
    result = await session.execute(
        select(TreasuryTierRecord).order_by(TreasuryTierRecord.timestamp.desc()).limit(1)
    )
    return result.scalar_one_or_none()


async def get_reputation_history(session: AsyncSession, limit: int = 20) -> list[ReputationSnapshotRecord]:
    result = await session.execute(
        select(ReputationSnapshotRecord)
        .order_by(ReputationSnapshotRecord.timestamp.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_all_incidents(session: AsyncSession, limit: int = 50) -> list[IncidentRecordDB]:
    result = await session.execute(
        select(IncidentRecordDB).order_by(IncidentRecordDB.timestamp.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def get_all_outcomes(session: AsyncSession) -> list[OutcomeRecordDB]:
    result = await session.execute(
        select(OutcomeRecordDB).order_by(OutcomeRecordDB.timestamp.desc())
    )
    return list(result.scalars().all())


# --- Validation ---

async def save_validation(
    session: AsyncSession,
    cycle_id: str,
    request: "ValidationRequestPayload",
    response: "ValidationResponsePayload",
) -> str:
    from schemas.trust import ValidationRequestPayload, ValidationResponsePayload

    record_id = _gen_id("val-")
    passed = sum(1 for cp in request.checkpoints if cp.passed)
    record = ValidationRecord(
        id=record_id,
        cycle_id=cycle_id,
        overall_score=response.overall_score,
        checkpoints_passed=passed,
        checkpoints_total=len(request.checkpoints),
        request_json=request.model_dump_json(),
        response_json=response.model_dump_json(),
    )
    session.add(record)
    await session.flush()
    return record_id


async def get_validations(session: AsyncSession, limit: int = 50) -> list[ValidationRecord]:
    result = await session.execute(
        select(ValidationRecord).order_by(ValidationRecord.timestamp.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def get_validation_by_cycle(session: AsyncSession, cycle_id: str) -> ValidationRecord | None:
    result = await session.execute(
        select(ValidationRecord).where(ValidationRecord.cycle_id == cycle_id)
    )
    return result.scalar_one_or_none()


# --- Identity ---

async def save_identity(session: AsyncSession, identity: AgentIdentityRecord) -> str:
    session.add(identity)
    await session.flush()
    return identity.id


async def get_identity_by_agent_id(session: AsyncSession, agent_id: str) -> AgentIdentityRecord | None:
    result = await session.execute(
        select(AgentIdentityRecord).where(AgentIdentityRecord.agent_id == agent_id)
    )
    return result.scalar_one_or_none()


async def get_all_identities(session: AsyncSession) -> list[AgentIdentityRecord]:
    result = await session.execute(select(AgentIdentityRecord))
    return list(result.scalars().all())


# --- Analytics ---

async def get_treasury_tier_history(session: AsyncSession, limit: int = 50) -> list[TreasuryTierRecord]:
    result = await session.execute(
        select(TreasuryTierRecord).order_by(TreasuryTierRecord.timestamp.desc()).limit(limit)
    )
    return list(result.scalars().all())


async def get_outcome_by_id(session: AsyncSession, outcome_id: str) -> OutcomeRecordDB | None:
    result = await session.execute(
        select(OutcomeRecordDB).where(OutcomeRecordDB.id == outcome_id)
    )
    return result.scalar_one_or_none()


async def get_intent_by_id(session: AsyncSession, intent_id: str) -> TradeIntentRecord | None:
    result = await session.execute(
        select(TradeIntentRecord).where(TradeIntentRecord.id == intent_id)
    )
    return result.scalar_one_or_none()


async def get_execution_by_id(session: AsyncSession, exec_id: str) -> ExecutionReceiptRecord | None:
    result = await session.execute(
        select(ExecutionReceiptRecord).where(ExecutionReceiptRecord.id == exec_id)
    )
    return result.scalar_one_or_none()


async def get_research_by_id(session: AsyncSession, research_id: str) -> ResearchDossierRecord | None:
    result = await session.execute(
        select(ResearchDossierRecord).where(ResearchDossierRecord.id == research_id)
    )
    return result.scalar_one_or_none()


async def get_technical_by_id(session: AsyncSession, tech_id: str) -> TechnicalConfirmationRecord | None:
    result = await session.execute(
        select(TechnicalConfirmationRecord).where(TechnicalConfirmationRecord.id == tech_id)
    )
    return result.scalar_one_or_none()


async def resolve_incident(session: AsyncSession, incident_id: str) -> bool:
    result = await session.execute(
        select(IncidentRecordDB).where(IncidentRecordDB.id == incident_id)
    )
    record = result.scalar_one_or_none()
    if record:
        record.resolved = True
        await session.flush()
        return True
    return False
