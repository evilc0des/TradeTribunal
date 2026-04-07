from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field

from agents.research import ResearchAgent
from agents.technical import TechnicalSignalAgent
from connectors import create_adapters
from connectors.exchange import ExecutionAdapter, MarketDataAdapter
from execution.mock_executor import MockExecutionAdapter, MockMarketDataAdapter
from execution.tribunal import TribunalEngine
from execution.watchdog import WatchdogService
from logging_config import get_logger
from schemas.enums import Direction, ExitReason, TreasuryTier, Verdict
from schemas.outcome import OutcomeRecord
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import TreasuryTierSnapshot
from schemas.tribunal import TribunalTranscript
from schemas.trust import ReputationSnapshot, ValidationRequestPayload, ValidationResponsePayload
from storage.database import get_session_factory, init_db
from storage.repository import (
    save_cycle,
    save_dossier,
    save_execution,
    save_incident,
    save_intent,
    save_outcome,
    save_reputation,
    save_technical,
    save_treasury_tier,
    save_validation,
    save_verdict,
)
from trust.reputation import calculate_reputation
from trust.signing import sign_intent
from trust.treasury import TreasuryManager
from trust.validation import ValidationEngine
from trust.wallet import get_wallet
from execution.lifecycle import CycleState, LifecycleStateMachine

log = get_logger("orchestrator")


@dataclass
class CycleResult:
    cycle_id: str
    scenario: str
    dossier: ResearchDossier
    technical: TechnicalConfirmation
    transcript: TribunalTranscript
    final_verdict: Verdict
    trade_intent: TradeIntent | None = None
    execution_receipt: ExecutionReceipt | None = None
    outcome: OutcomeRecord | None = None
    reputation: ReputationSnapshot | None = None
    treasury_snapshot: TreasuryTierSnapshot | None = None
    validation_request: ValidationRequestPayload | None = None
    validation_response: ValidationResponsePayload | None = None
    errors: list[str] = field(default_factory=list)


class TradeCycle:
    def __init__(
        self,
        treasury_manager: TreasuryManager | None = None,
        executor: ExecutionAdapter | None = None,
        market_data: MarketDataAdapter | None = None,
        watchdog: WatchdogService | None = None,
    ) -> None:
        self.research_agent = ResearchAgent()
        self.technical_agent = TechnicalSignalAgent()
        self.tribunal = TribunalEngine()
        self.treasury = treasury_manager or TreasuryManager(TreasuryTier.TIER_1)
        self.validation_engine = ValidationEngine()
        self.watchdog = watchdog or WatchdogService()

        if executor is None or market_data is None:
            _md, _ex = create_adapters()
            self.executor: ExecutionAdapter = executor or _ex
            self.market_data: MarketDataAdapter = market_data or _md
        else:
            self.executor = executor
            self.market_data = market_data

        self.outcomes: list[OutcomeRecord] = []
        self.incidents = []
        self.lifecycle = LifecycleStateMachine()

    async def run_cycle(self, scenario: str = "bullish") -> CycleResult:
        cycle_id = f"cycle-{uuid.uuid4().hex[:12]}"
        log.info("cycle_start", cycle_id=cycle_id, scenario=scenario)

        # 1. Research Agent
        self.lifecycle.transition(CycleState.RESEARCHING)
        research_output = await self.research_agent.run({"scenario": scenario})
        dossier = research_output.dossier

        # 2. Technical Agent
        self.lifecycle.transition(CycleState.CONFIRMING)
        technical_output = await self.technical_agent.run({"scenario": scenario})
        technical = technical_output.confirmation

        # 3. Get current treasury snapshot
        treasury_snapshot = self.treasury.get_snapshot()

        # 4. Run Tribunal
        self.lifecycle.transition(CycleState.TRIBUNAL)
        transcript = await self.tribunal.run_tribunal(
            dossier=dossier,
            technical=technical,
            treasury_snapshot=treasury_snapshot,
        )

        result = CycleResult(
            cycle_id=cycle_id,
            scenario=scenario,
            dossier=dossier,
            technical=technical,
            transcript=transcript,
            final_verdict=transcript.final_verdict,
            treasury_snapshot=treasury_snapshot,
        )

        # 5. If approved, sign intent, execute, record outcome
        self.lifecycle.transition(CycleState.EXECUTING)
        if transcript.final_verdict == Verdict.APPROVE:
            try:
                # Fetch current price from market data adapter
                ticker = await self.market_data.get_ticker(dossier.asset)
                current_price = ticker.last

                # Create trade intent
                intent = TradeIntent(
                    id=f"intent-{uuid.uuid4().hex[:12]}",
                    tribunal_id=transcript.id,
                    asset=dossier.asset,
                    direction=dossier.direction,
                    entry_price=current_price,
                    stop_price=technical.invalidation_price,
                    take_profit=self._calc_take_profit(dossier.direction, current_price, technical.invalidation_price),
                    size=transcript.risk_assessment.position_size,
                )

                # Sign intent
                wallet = get_wallet()
                intent = sign_intent(intent, wallet.key.hex())
                result.trade_intent = intent

                # Execute
                receipt = await self.executor.execute(intent)
                result.execution_receipt = receipt

                # Mock outcome (simulate a completed trade)
                outcome = self._generate_mock_outcome(intent, receipt)
                result.outcome = outcome
                self.outcomes.append(outcome)

                log.info(
                    "trade_executed",
                    cycle_id=cycle_id,
                    direction=intent.direction,
                    fill_price=receipt.fill_price,
                    pnl=outcome.pnl,
                )

            except Exception as e:
                log.error("execution_error", cycle_id=cycle_id, error=str(e))
                result.errors.append(str(e))

        # 6. Watchdog: heartbeat + cycle health checks
        self.watchdog.heartbeat()
        cycle_incidents = self.watchdog.check_cycle_health(
            intent=result.trade_intent,
            receipt=result.execution_receipt,
            treasury=treasury_snapshot,
            outcomes=self.outcomes,
            blackout_active=dossier.blackout_active,
        )
        for incident in cycle_incidents:
            self.incidents.append(incident)
            self.treasury.apply_incident(incident)

        # 7. Validation
        self.lifecycle.transition(CycleState.VALIDATING)
        validation_score = 0.5  # default
        try:
            checkpoints = self.validation_engine.create_checkpoints(
                dossier=dossier,
                transcript=transcript,
                treasury=treasury_snapshot,
                intent=result.trade_intent,
                receipt=result.execution_receipt,
                outcome=result.outcome,
            )
            val_request = self.validation_engine.create_request(
                trade_intent_id=result.trade_intent.id if result.trade_intent else cycle_id,
                checkpoints=checkpoints,
            )
            val_response = self.validation_engine.self_validate(val_request)
            result.validation_request = val_request
            result.validation_response = val_response
            validation_score = val_response.overall_score
        except Exception as e:
            log.error("validation_error", cycle_id=cycle_id, error=str(e))
            result.errors.append(f"Validation failed: {e}")

        # 8. Update reputation with real validation score
        self.lifecycle.transition(CycleState.UPDATING)
        reputation = calculate_reputation(
            outcomes=self.outcomes,
            incidents=self.incidents,
            validation_score=validation_score,
        )
        result.reputation = reputation

        # 8b. On-chain attestation (non-blocking, best-effort)
        await self._maybe_attest(cycle_id, reputation)

        # 9. Update treasury tier
        self.treasury.update_tier(reputation, self.incidents)
        result.treasury_snapshot = self.treasury.get_snapshot()

        # 10. Persist to DB
        await self._persist(result)

        self.lifecycle.transition(CycleState.IDLE)

        log.info(
            "cycle_complete",
            cycle_id=cycle_id,
            verdict=transcript.final_verdict,
            treasury_tier=self.treasury.current_tier,
            reputation_score=reputation.total_score,
            validation_score=validation_score,
            incidents_this_cycle=len(cycle_incidents),
        )

        return result

    def _calc_take_profit(
        self, direction: Direction, entry: float, stop: float
    ) -> float:
        risk = abs(entry - stop)
        if direction == Direction.LONG:
            return round(entry + risk * 2, 2)  # 2:1 R:R
        return round(entry - risk * 2, 2)

    def _generate_mock_outcome(
        self, intent: TradeIntent, receipt: ExecutionReceipt
    ) -> OutcomeRecord:
        # Simulate a random outcome — 60% win rate
        import random

        is_win = random.random() < 0.6
        risk = abs(receipt.fill_price - intent.stop_price)

        if is_win:
            # Win: 1x to 2.5x risk
            reward_mult = random.uniform(1.0, 2.5)
            if intent.direction == Direction.LONG:
                exit_price = round(receipt.fill_price + risk * reward_mult, 2)
            else:
                exit_price = round(receipt.fill_price - risk * reward_mult, 2)
            exit_reason = ExitReason.TAKE_PROFIT
        else:
            # Loss: hit stop
            exit_price = intent.stop_price
            exit_reason = ExitReason.STOP_LOSS

        if intent.direction == Direction.LONG:
            pnl = (exit_price - receipt.fill_price) * receipt.fill_size
        else:
            pnl = (receipt.fill_price - exit_price) * receipt.fill_size

        pnl_pct = (pnl / (receipt.fill_price * receipt.fill_size)) * 100 if receipt.fill_size > 0 else 0.0

        return OutcomeRecord(
            id=f"outcome-{uuid.uuid4().hex[:12]}",
            trade_intent_id=intent.id,
            execution_receipt_id=receipt.id,
            asset=intent.asset,
            entry_price=receipt.fill_price,
            exit_price=exit_price,
            pnl=round(pnl, 4),
            pnl_pct=round(pnl_pct, 4),
            duration_seconds=random.randint(3600, 172800),  # 1h to 48h
            exit_reason=exit_reason,
            is_open=False,
        )

    async def _maybe_attest(self, cycle_id: str, reputation: ReputationSnapshot) -> None:
        """Best-effort on-chain reputation attestation when identity_mode == 'chain'."""
        try:
            from config import get_settings

            settings = get_settings()
            if settings.identity_mode != "chain":
                return

            import hashlib

            from trust.chain_registry import ChainIdentityRegistry
            from trust.local_registry import generate_agent_id
            from trust.wallet import get_wallet_address

            registry = ChainIdentityRegistry()
            agent_id = generate_agent_id(get_wallet_address())
            evidence = hashlib.sha256(
                f"{cycle_id}:{reputation.total_score}".encode()
            ).hexdigest()
            score_scaled = int(reputation.total_score * 100)
            await registry.attest_reputation(agent_id, evidence, score_scaled)
        except Exception as e:
            log.warning("chain_attestation_failed", cycle_id=cycle_id, error=str(e))

    async def _persist(self, result: CycleResult) -> None:
        try:
            factory = get_session_factory()
            async with factory() as session:
                async with session.begin():
                    research_id = await save_dossier(session, result.dossier)
                    tech_id = await save_technical(session, result.technical)
                    tribunal_id = await save_verdict(session, result.transcript)

                    intent_id = None
                    exec_id = None
                    outcome_id = None

                    if result.trade_intent:
                        intent_id = await save_intent(session, result.trade_intent)
                    if result.execution_receipt:
                        exec_id = await save_execution(session, result.execution_receipt)
                    if result.outcome:
                        outcome_id = await save_outcome(session, result.outcome)
                    if result.reputation:
                        await save_reputation(session, result.reputation)
                    if result.treasury_snapshot:
                        await save_treasury_tier(session, result.treasury_snapshot)
                    if result.validation_request and result.validation_response:
                        await save_validation(
                            session,
                            cycle_id=result.cycle_id,
                            request=result.validation_request,
                            response=result.validation_response,
                        )

                    await save_cycle(
                        session,
                        cycle_id=result.cycle_id,
                        scenario=result.scenario,
                        research_id=research_id,
                        technical_id=tech_id,
                        tribunal_id=tribunal_id,
                        final_verdict=result.final_verdict.value,
                        trade_intent_id=intent_id,
                        execution_receipt_id=exec_id,
                        outcome_id=outcome_id,
                        raw_json=json.dumps({"errors": result.errors}),
                    )

            log.info("cycle_persisted", cycle_id=result.cycle_id)

        except Exception as e:
            log.error("persist_error", cycle_id=result.cycle_id, error=str(e))
            result.errors.append(f"DB persist failed: {e}")
