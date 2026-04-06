import pytest
from agents.research import ResearchAgent
from agents.technical import TechnicalSignalAgent
from execution.tribunal import TribunalEngine
from schemas.enums import TreasuryTier, Verdict
from schemas.treasury import TreasuryTierSnapshot


@pytest.fixture
def tribunal():
    return TribunalEngine()


@pytest.fixture
def treasury_t1():
    return TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)


async def _run_scenario(tribunal, treasury, scenario):
    research_agent = ResearchAgent()
    tech_agent = TechnicalSignalAgent()

    research_output = await research_agent.run({"scenario": scenario})
    tech_output = await tech_agent.run({"scenario": scenario})

    transcript = await tribunal.run_tribunal(
        dossier=research_output.dossier,
        technical=tech_output.confirmation,
        treasury_snapshot=treasury,
    )
    return transcript


class TestTribunalBullish:
    async def test_bullish_approves(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "bullish")
        assert transcript.final_verdict == Verdict.APPROVE
        assert not transcript.vetoed

    async def test_bullish_has_high_prosecutor_confidence(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "bullish")
        assert transcript.prosecutor_case.confidence >= 0.8


class TestTribunalBearish:
    async def test_bearish_approves_short(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "bearish")
        assert transcript.final_verdict == Verdict.APPROVE
        assert transcript.prosecutor_case.direction == "short"


class TestTribunalBlackout:
    async def test_blackout_rejects(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "blackout")
        assert transcript.final_verdict == Verdict.REJECT
        assert transcript.vetoed

    async def test_blackout_veto_reason(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "blackout")
        assert "blackout" in transcript.veto_reason.lower()


class TestTribunalConflicting:
    async def test_conflicting_does_not_approve(self, tribunal, treasury_t1):
        transcript = await _run_scenario(tribunal, treasury_t1, "conflicting")
        assert transcript.final_verdict in (Verdict.REJECT, Verdict.DEFER)


class TestTribunalTierZero:
    async def test_tier_zero_rejects(self, tribunal):
        treasury_t0 = TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_0)
        transcript = await _run_scenario(tribunal, treasury_t0, "bullish")
        assert transcript.final_verdict == Verdict.REJECT
        assert transcript.vetoed
