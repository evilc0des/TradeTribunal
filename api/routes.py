from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel

from execution.orchestrator import TradeCycle
from logging_config import get_logger
from storage.database import get_session_factory
from storage.repository import (
    get_all_cycles,
    get_all_incidents,
    get_all_outcomes,
    get_cycle_by_id,
    get_execution_by_id,
    get_identity_by_agent_id,
    get_intent_by_id,
    get_latest_treasury_tier,
    get_outcome_by_id,
    get_reputation_history,
    get_research_by_id,
    get_technical_by_id,
    get_treasury_tier_history,
    get_tribunal_by_id,
    get_validation_by_cycle,
    get_validations,
    resolve_incident,
)

log = get_logger("api")
router = APIRouter()

# Shared TradeCycle instance to accumulate outcomes/reputation across cycles
_trade_cycle: TradeCycle | None = None


def get_trade_cycle() -> TradeCycle:
    global _trade_cycle
    if _trade_cycle is None:
        _trade_cycle = TradeCycle()
    return _trade_cycle


class RunCycleRequest(BaseModel):
    scenario: Literal["bullish", "bearish", "blackout", "conflicting"] = "bullish"


class CycleSummary(BaseModel):
    cycle_id: str
    scenario: str
    final_verdict: str
    timestamp: str


class CycleDetail(BaseModel):
    cycle_id: str
    scenario: str
    final_verdict: str
    research_dossier: dict
    technical_confirmation: dict
    tribunal_transcript: dict
    trade_intent: dict | None = None
    execution_receipt: dict | None = None
    outcome: dict | None = None
    reputation: dict | None = None
    treasury_snapshot: dict | None = None
    validation: dict | None = None
    errors: list[str] = []
    timestamp: str


@router.post("/cycle/run")
async def run_cycle(req: RunCycleRequest):
    cycle = get_trade_cycle()
    result = await cycle.run_cycle(scenario=req.scenario)

    validation = None
    if result.validation_response:
        validation = result.validation_response.model_dump(mode="json")

    return CycleDetail(
        cycle_id=result.cycle_id,
        scenario=result.scenario,
        final_verdict=result.final_verdict.value,
        research_dossier=result.dossier.model_dump(mode="json"),
        technical_confirmation=result.technical.model_dump(mode="json"),
        tribunal_transcript=result.transcript.model_dump(mode="json"),
        trade_intent=result.trade_intent.model_dump(mode="json") if result.trade_intent else None,
        execution_receipt=result.execution_receipt.model_dump(mode="json") if result.execution_receipt else None,
        outcome=result.outcome.model_dump(mode="json") if result.outcome else None,
        reputation=result.reputation.model_dump(mode="json") if result.reputation else None,
        treasury_snapshot=result.treasury_snapshot.model_dump(mode="json") if result.treasury_snapshot else None,
        validation=validation,
        errors=result.errors,
        timestamp=result.dossier.timestamp.isoformat(),
    )


@router.get("/trades")
async def list_trades():
    factory = get_session_factory()
    async with factory() as session:
        cycles = await get_all_cycles(session)
        return [
            CycleSummary(
                cycle_id=c.id,
                scenario=c.scenario,
                final_verdict=c.final_verdict,
                timestamp=c.timestamp.isoformat(),
            )
            for c in cycles
        ]


@router.get("/trades/{cycle_id}")
async def get_trade(cycle_id: str):
    factory = get_session_factory()
    async with factory() as session:
        cycle = await get_cycle_by_id(session, cycle_id)
        if not cycle:
            return {"error": "Cycle not found"}

        # Get full tribunal transcript
        tribunal = await get_tribunal_by_id(session, cycle.tribunal_id)

        return {
            "cycle_id": cycle.id,
            "scenario": cycle.scenario,
            "final_verdict": cycle.final_verdict,
            "research_dossier_id": cycle.research_dossier_id,
            "technical_confirmation_id": cycle.technical_confirmation_id,
            "tribunal_id": cycle.tribunal_id,
            "tribunal_transcript": json.loads(tribunal.raw_json) if tribunal else None,
            "trade_intent_id": cycle.trade_intent_id,
            "execution_receipt_id": cycle.execution_receipt_id,
            "outcome_id": cycle.outcome_id,
            "timestamp": cycle.timestamp.isoformat(),
        }


@router.get("/treasury")
async def get_treasury():
    factory = get_session_factory()
    async with factory() as session:
        latest = await get_latest_treasury_tier(session)
        if not latest:
            return {"current_tier": "tier_0", "history": []}

        return json.loads(latest.raw_json)


@router.get("/reputation")
async def get_reputation(limit: int = Query(default=20, le=100)):
    factory = get_session_factory()
    async with factory() as session:
        snapshots = await get_reputation_history(session, limit=limit)
        return [json.loads(s.raw_json) for s in snapshots]


@router.get("/incidents")
async def list_incidents(limit: int = Query(default=50, le=200)):
    factory = get_session_factory()
    async with factory() as session:
        incidents = await get_all_incidents(session, limit=limit)
        return [
            {
                "id": i.id,
                "type": i.incident_type,
                "severity": i.severity,
                "description": i.description,
                "penalty": i.penalty_applied,
                "resolved": i.resolved,
                "timestamp": i.timestamp.isoformat(),
            }
            for i in incidents
        ]


@router.get("/health")
async def health_check():
    cycle = get_trade_cycle()
    return {
        "status": "ok",
        "treasury_tier": cycle.treasury.current_tier.value,
        "can_trade": cycle.treasury.can_trade(),
        "total_outcomes": len(cycle.outcomes),
        "total_incidents": len(cycle.incidents),
        "watchdog_healthy": cycle.watchdog.healthy,
    }


# --- Watchdog ---

@router.get("/watchdog/status")
async def watchdog_status():
    cycle = get_trade_cycle()
    return cycle.watchdog.get_status()


# --- Incidents ---

@router.post("/incidents/{incident_id}/resolve")
async def resolve_incident_endpoint(incident_id: str):
    factory = get_session_factory()
    async with factory() as session:
        async with session.begin():
            resolved = await resolve_incident(session, incident_id)
            if not resolved:
                return {"error": "Incident not found"}
            return {"status": "resolved", "incident_id": incident_id}


# --- Validation ---

@router.get("/validations")
async def list_validations(limit: int = Query(default=50, le=200)):
    factory = get_session_factory()
    async with factory() as session:
        records = await get_validations(session, limit=limit)
        return [
            {
                "id": v.id,
                "cycle_id": v.cycle_id,
                "overall_score": v.overall_score,
                "checkpoints_passed": v.checkpoints_passed,
                "checkpoints_total": v.checkpoints_total,
                "timestamp": v.timestamp.isoformat(),
            }
            for v in records
        ]


@router.get("/validations/{cycle_id}")
async def get_validation(cycle_id: str):
    factory = get_session_factory()
    async with factory() as session:
        record = await get_validation_by_cycle(session, cycle_id)
        if not record:
            return {"error": "Validation not found"}
        return {
            "id": record.id,
            "cycle_id": record.cycle_id,
            "overall_score": record.overall_score,
            "request": json.loads(record.request_json),
            "response": json.loads(record.response_json),
            "timestamp": record.timestamp.isoformat(),
        }


# --- Trade detail with full data ---

@router.get("/trades/{cycle_id}/full")
async def get_trade_full(cycle_id: str):
    factory = get_session_factory()
    async with factory() as session:
        cycle = await get_cycle_by_id(session, cycle_id)
        if not cycle:
            return {"error": "Cycle not found"}

        result: dict = {
            "cycle_id": cycle.id,
            "scenario": cycle.scenario,
            "final_verdict": cycle.final_verdict,
            "timestamp": cycle.timestamp.isoformat(),
        }

        # Research dossier
        research = await get_research_by_id(session, cycle.research_dossier_id)
        result["research_dossier"] = json.loads(research.raw_json) if research else None

        # Technical
        tech = await get_technical_by_id(session, cycle.technical_confirmation_id)
        result["technical_confirmation"] = json.loads(tech.raw_json) if tech else None

        # Tribunal transcript
        tribunal = await get_tribunal_by_id(session, cycle.tribunal_id)
        result["tribunal_transcript"] = json.loads(tribunal.raw_json) if tribunal else None

        # Trade intent
        if cycle.trade_intent_id:
            intent = await get_intent_by_id(session, cycle.trade_intent_id)
            result["trade_intent"] = json.loads(intent.raw_json) if intent else None
        else:
            result["trade_intent"] = None

        # Execution receipt
        if cycle.execution_receipt_id:
            execution = await get_execution_by_id(session, cycle.execution_receipt_id)
            result["execution_receipt"] = json.loads(execution.raw_json) if execution else None
        else:
            result["execution_receipt"] = None

        # Outcome
        if cycle.outcome_id:
            outcome = await get_outcome_by_id(session, cycle.outcome_id)
            result["outcome"] = json.loads(outcome.raw_json) if outcome else None
        else:
            result["outcome"] = None

        # Validation
        validation = await get_validation_by_cycle(session, cycle_id)
        if validation:
            result["validation"] = {
                "overall_score": validation.overall_score,
                "request": json.loads(validation.request_json),
                "response": json.loads(validation.response_json),
            }
        else:
            result["validation"] = None

        return result


# --- Treasury ---

@router.get("/treasury/tier-history")
async def treasury_tier_history(limit: int = Query(default=50, le=200)):
    factory = get_session_factory()
    async with factory() as session:
        records = await get_treasury_tier_history(session, limit=limit)
        return [json.loads(r.raw_json) for r in records]


# --- Analytics ---

@router.get("/analytics/performance")
async def analytics_performance():
    factory = get_session_factory()
    async with factory() as session:
        outcomes = await get_all_outcomes(session)
        if not outcomes:
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "avg_pnl": 0.0,
                "total_pnl": 0.0,
                "max_drawdown_pct": 0.0,
                "best_trade": 0.0,
                "worst_trade": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0,
                "max_consecutive_wins": 0,
                "max_consecutive_losses": 0,
            }

        pnls = [o.pnl for o in outcomes]
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p <= 0]

        # Max drawdown
        running = 0.0
        peak = 0.0
        max_dd = 0.0
        for p in pnls:
            running += p
            peak = max(peak, running)
            dd = (peak - running) / peak if peak > 0 else 0.0
            max_dd = max(max_dd, dd)

        # Consecutive streaks
        max_wins = 0
        max_losses = 0
        current_wins = 0
        current_losses = 0
        for p in pnls:
            if p > 0:
                current_wins += 1
                current_losses = 0
                max_wins = max(max_wins, current_wins)
            else:
                current_losses += 1
                current_wins = 0
                max_losses = max(max_losses, current_losses)

        return {
            "total_trades": len(pnls),
            "win_rate": round(len(wins) / len(pnls), 4) if pnls else 0.0,
            "avg_pnl": round(sum(pnls) / len(pnls), 4) if pnls else 0.0,
            "total_pnl": round(sum(pnls), 4),
            "max_drawdown_pct": round(max_dd, 4),
            "best_trade": round(max(pnls), 4) if pnls else 0.0,
            "worst_trade": round(min(pnls), 4) if pnls else 0.0,
            "avg_win": round(sum(wins) / len(wins), 4) if wins else 0.0,
            "avg_loss": round(sum(losses) / len(losses), 4) if losses else 0.0,
            "max_consecutive_wins": max_wins,
            "max_consecutive_losses": max_losses,
        }


@router.get("/analytics/pnl-chart")
async def analytics_pnl_chart():
    factory = get_session_factory()
    async with factory() as session:
        outcomes = await get_all_outcomes(session)
        # Return chronological cumulative PnL series
        outcomes_sorted = sorted(outcomes, key=lambda o: o.timestamp)
        cumulative = 0.0
        series = []
        for o in outcomes_sorted:
            cumulative += o.pnl
            series.append({
                "timestamp": o.timestamp.isoformat(),
                "pnl": o.pnl,
                "cumulative_pnl": round(cumulative, 4),
            })
        return series


@router.get("/analytics/scenarios")
async def analytics_scenarios():
    factory = get_session_factory()
    async with factory() as session:
        cycles = await get_all_cycles(session)
        outcomes = await get_all_outcomes(session)

        # Build outcome lookup by intent_id
        outcome_map = {o.trade_intent_id: o for o in outcomes}

        scenario_stats: dict[str, dict] = {}
        for c in cycles:
            scenario = c.scenario
            if scenario not in scenario_stats:
                scenario_stats[scenario] = {"trades": 0, "wins": 0, "pnl_total": 0.0}
            if c.outcome_id:
                # Find matching outcome
                outcome = outcome_map.get(c.trade_intent_id) if c.trade_intent_id else None
                if outcome:
                    scenario_stats[scenario]["trades"] += 1
                    scenario_stats[scenario]["pnl_total"] += outcome.pnl
                    if outcome.pnl > 0:
                        scenario_stats[scenario]["wins"] += 1

        return [
            {
                "scenario": sc,
                "trades": stats["trades"],
                "win_rate": round(stats["wins"] / stats["trades"], 4) if stats["trades"] else 0.0,
                "total_pnl": round(stats["pnl_total"], 4),
                "avg_pnl": round(stats["pnl_total"] / stats["trades"], 4) if stats["trades"] else 0.0,
            }
            for sc, stats in scenario_stats.items()
        ]


# --- Identity ---

@router.get("/identity/{agent_id}")
async def get_identity(agent_id: str):
    from config import get_settings

    settings = get_settings()
    if settings.identity_mode == "chain":
        from trust.chain_registry import ChainIdentityRegistry

        registry = ChainIdentityRegistry()
        identity = await registry.get(agent_id)
        if not identity:
            return {"error": "Agent not found on-chain"}
        return {
            "agent_id": identity.agent_id,
            "name": identity.name,
            "wallet_address": identity.wallet_address,
            "metadata_uri": identity.metadata_uri,
            "status": identity.status,
            "registered_at": identity.registered_at.isoformat(),
            "source": "chain",
        }

    # Local mode
    factory = get_session_factory()
    async with factory() as session:
        record = await get_identity_by_agent_id(session, agent_id)
        if not record:
            return {"error": "Agent not found"}
        return {
            "agent_id": record.agent_id,
            "name": record.name,
            "wallet_address": record.wallet_address,
            "status": record.status,
            "metadata_uri": record.metadata_uri,
            "registered_at": record.timestamp.isoformat(),
            "source": "local",
        }


@router.get("/identity/{agent_id}/attestations")
async def get_identity_attestation(agent_id: str):
    from config import get_settings

    settings = get_settings()
    if settings.identity_mode != "chain":
        return {"error": "Attestations only available in chain mode"}

    from trust.chain_registry import ChainIdentityRegistry

    registry = ChainIdentityRegistry()
    att = await registry.get_attestation(agent_id)
    if not att:
        return {"agent_id": agent_id, "attestation": None}
    return {"agent_id": agent_id, "attestation": att}
