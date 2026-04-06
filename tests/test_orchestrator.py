import pytest
from execution.orchestrator import TradeCycle
from schemas.enums import Verdict


@pytest.fixture
def trade_cycle():
    return TradeCycle()


class TestOrchestratorBullish:
    async def test_bullish_cycle_approved(self, trade_cycle):
        result = await trade_cycle.run_cycle("bullish")
        assert result.transcript.final_verdict == Verdict.APPROVE
        assert result.execution_receipt is not None
        assert result.outcome is not None
        assert result.trade_intent is not None
        assert result.trade_intent.signature != ""

    async def test_bullish_cycle_has_reputation(self, trade_cycle):
        result = await trade_cycle.run_cycle("bullish")
        assert result.reputation is not None
        assert result.reputation.trades_count >= 1


class TestOrchestratorBlackout:
    async def test_blackout_cycle_rejected(self, trade_cycle):
        result = await trade_cycle.run_cycle("blackout")
        assert result.transcript.final_verdict == Verdict.REJECT
        assert result.execution_receipt is None
        assert result.outcome is None
        assert result.trade_intent is None


class TestOrchestratorConflicting:
    async def test_conflicting_cycle_no_trade(self, trade_cycle):
        result = await trade_cycle.run_cycle("conflicting")
        assert result.transcript.final_verdict in (Verdict.REJECT, Verdict.DEFER)
        assert result.execution_receipt is None


class TestOrchestratorBearish:
    async def test_bearish_cycle_approved_short(self, trade_cycle):
        result = await trade_cycle.run_cycle("bearish")
        assert result.transcript.final_verdict == Verdict.APPROVE
        assert result.trade_intent is not None
        assert result.trade_intent.direction == "short"
