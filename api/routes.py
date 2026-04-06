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
    get_latest_treasury_tier,
    get_reputation_history,
    get_tribunal_by_id,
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
    errors: list[str] = []
    timestamp: str


@router.post("/cycle/run")
async def run_cycle(req: RunCycleRequest):
    cycle = get_trade_cycle()
    result = await cycle.run_cycle(scenario=req.scenario)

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
    }
