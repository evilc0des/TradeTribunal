"""Tests for ValidationEngine."""
from __future__ import annotations

import pytest

from schemas.enums import Direction, ExecutionStatus, TreasuryTier
from schemas.outcome import OutcomeRecord
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import TreasuryTierSnapshot
from trust.validation import ValidationEngine


@pytest.fixture
def engine():
    return ValidationEngine()


@pytest.fixture
def sample_intent():
    return TradeIntent(
        id="intent-1",
        tribunal_id="tribunal-1",
        direction=Direction.LONG,
        entry_price=67000.0,
        stop_price=65000.0,
        size=0.001,
    )


@pytest.fixture
def sample_receipt():
    return ExecutionReceipt(
        id="exec-1",
        trade_intent_id="intent-1",
        order_id="ORDER-1",
        fill_price=67010.0,
        fill_size=0.001,
        status=ExecutionStatus.FILLED,
        fees=0.07,
    )


@pytest.fixture
def sample_outcome():
    return OutcomeRecord(
        id="outcome-1",
        trade_intent_id="intent-1",
        execution_receipt_id="exec-1",
        entry_price=67010.0,
        exit_price=67500.0,
        pnl=0.49,
        pnl_pct=0.73,
        duration_seconds=3600,
        is_open=False,
    )


@pytest.fixture
def treasury_t1():
    return TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)


def _make_transcript():
    """Build a minimal TribunalTranscript for testing."""
    from schemas.tribunal import (
        DefenseCase,
        JudgeVerdict,
        ProsecutorCase,
        RiskAssessment,
        TribunalTranscript,
    )
    from schemas.enums import Verdict

    return TribunalTranscript(
        id="tribunal-1",
        prosecutor_case=ProsecutorCase(
            thesis="Test thesis",
            direction=Direction.LONG,
            catalyst="Test catalyst",
            invalidation="Below 65000",
            confidence=0.85,
        ),
        defense_case=DefenseCase(
            objections=[],
            has_hard_objections=False,
            recommendation="proceed",
        ),
        risk_assessment=RiskAssessment(
            position_size=0.001,
            stop_price=65000.0,
            max_loss=2.0,
            tier_compliance=True,
            daily_risk_ok=True,
        ),
        judge_verdict=JudgeVerdict(
            verdict=Verdict.APPROVE,
            confidence=0.88,
            reasoning="Clean scenario",
        ),
        final_verdict=Verdict.APPROVE,
    )


def _make_dossier():
    from schemas.research import MacroEvent, ResearchDossier

    return ResearchDossier(
        directional_thesis="Bullish after dovish FOMC statement",
        direction=Direction.LONG,
        confidence=0.78,
        news_risk_score=0.25,
        fed_stance="dovish",
        regime_label="risk_on",
        macro_events=[
            MacroEvent(
                name="FOMC",
                timestamp="2026-04-07T18:00:00Z",
                impact="high",
                description="Fed rate decision",
            )
        ],
    )


class TestCheckpoints:
    def test_research_completeness_pass(self, engine):
        dossier = _make_dossier()
        checkpoint = engine._check_research_completeness(dossier)
        assert checkpoint.passed is True
        assert checkpoint.evidence_hash != ""

    def test_research_completeness_fail_no_thesis(self, engine):
        from schemas.research import ResearchDossier

        dossier = ResearchDossier(
            directional_thesis="",
            direction=Direction.LONG,
            confidence=0.5,
            news_risk_score=0.3,
        )
        checkpoint = engine._check_research_completeness(dossier)
        assert checkpoint.passed is False
        assert "missing directional_thesis" in checkpoint.details

    def test_risk_compliance_pass(self, engine, treasury_t1):
        transcript = _make_transcript()
        checkpoint = engine._check_risk_compliance(transcript, treasury_t1)
        assert checkpoint.passed is True

    def test_execution_integrity_pass(self, engine, sample_intent, sample_receipt):
        checkpoint = engine._check_execution_integrity(sample_intent, sample_receipt)
        assert checkpoint.passed is True

    def test_execution_integrity_high_slippage(self, engine, sample_intent):
        bad_receipt = ExecutionReceipt(
            id="exec-2",
            trade_intent_id="intent-1",
            fill_price=70000.0,  # >2% slippage
            fill_size=0.001,
            status=ExecutionStatus.FILLED,
        )
        checkpoint = engine._check_execution_integrity(sample_intent, bad_receipt)
        assert checkpoint.passed is False
        assert "slippage" in checkpoint.details

    def test_outcome_integrity_pass(self, engine, sample_intent, sample_receipt, sample_outcome):
        checkpoint = engine._check_outcome_integrity(sample_intent, sample_receipt, sample_outcome)
        assert checkpoint.passed is True

    def test_outcome_integrity_entry_mismatch(self, engine, sample_intent, sample_receipt):
        bad_outcome = OutcomeRecord(
            trade_intent_id="intent-1",
            entry_price=60000.0,  # doesn't match fill_price
            exit_price=67500.0,
            pnl=7.5,
            is_open=False,
        )
        checkpoint = engine._check_outcome_integrity(sample_intent, sample_receipt, bad_outcome)
        assert checkpoint.passed is False


class TestValidationWorkflow:
    def test_create_checkpoints_approved_trade(self, engine, sample_intent, sample_receipt, sample_outcome, treasury_t1):
        dossier = _make_dossier()
        transcript = _make_transcript()
        checkpoints = engine.create_checkpoints(
            dossier=dossier,
            transcript=transcript,
            treasury=treasury_t1,
            intent=sample_intent,
            receipt=sample_receipt,
            outcome=sample_outcome,
        )
        assert len(checkpoints) == 4
        names = {cp.name for cp in checkpoints}
        assert names == {"research_completeness", "risk_compliance", "execution_integrity", "outcome_integrity"}

    def test_create_checkpoints_rejected_trade(self, engine, treasury_t1):
        dossier = _make_dossier()
        transcript = _make_transcript()
        checkpoints = engine.create_checkpoints(
            dossier=dossier, transcript=transcript, treasury=treasury_t1,
        )
        # Without intent/receipt/outcome, only 2 checkpoints
        assert len(checkpoints) == 2

    def test_self_validate_all_pass(self, engine, sample_intent, sample_receipt, sample_outcome, treasury_t1):
        dossier = _make_dossier()
        transcript = _make_transcript()
        checkpoints = engine.create_checkpoints(
            dossier=dossier,
            transcript=transcript,
            treasury=treasury_t1,
            intent=sample_intent,
            receipt=sample_receipt,
            outcome=sample_outcome,
        )
        request = engine.create_request("intent-1", checkpoints)
        response = engine.self_validate(request)
        assert response.overall_score == 1.0
        assert len(response.checkpoint_scores) == 4
        assert "All validation checkpoints passed" in response.comments

    def test_evidence_hashes_unique(self, engine, sample_intent, sample_receipt, sample_outcome, treasury_t1):
        dossier = _make_dossier()
        transcript = _make_transcript()
        checkpoints = engine.create_checkpoints(
            dossier=dossier,
            transcript=transcript,
            treasury=treasury_t1,
            intent=sample_intent,
            receipt=sample_receipt,
            outcome=sample_outcome,
        )
        hashes = [cp.evidence_hash for cp in checkpoints]
        assert len(set(hashes)) == len(hashes)  # All unique
