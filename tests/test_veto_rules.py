import pytest
from schemas.enums import RegimeLabel, TrendDirection, TreasuryTier
from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.treasury import TreasuryTierSnapshot
from execution.veto_rules import (
    check_blackout,
    check_confidence_floor,
    check_missing_thesis,
    check_news_risk,
    check_treasury_tier,
    run_veto_checks,
)


@pytest.fixture
def clean_dossier():
    return ResearchDossier(
        directional_thesis="Test thesis",
        direction="long",
        confidence=0.75,
        news_risk_score=0.2,
    )


@pytest.fixture
def clean_technical():
    return TechnicalConfirmation(
        trend_direction=TrendDirection.UP,
        atr_regime="normal",
        trigger_signal="test",
        confirms_thesis=True,
        invalidation_price=60000.0,
    )


@pytest.fixture
def treasury_t1():
    return TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)


class TestBlackoutVeto:
    def test_no_blackout_passes(self, clean_dossier):
        result = check_blackout(clean_dossier)
        assert result.passed

    def test_blackout_fails(self, clean_dossier):
        clean_dossier.blackout_active = True
        clean_dossier.blackout_reason = "CPI imminent"
        result = check_blackout(clean_dossier)
        assert not result.passed
        assert "blackout" in result.reason.lower()


class TestNewsRiskVeto:
    def test_low_news_risk_passes(self, clean_dossier):
        result = check_news_risk(clean_dossier)
        assert result.passed

    def test_extreme_news_risk_fails(self, clean_dossier):
        clean_dossier.news_risk_score = 0.85
        result = check_news_risk(clean_dossier)
        assert not result.passed


class TestMissingThesisVeto:
    def test_has_thesis_passes(self, clean_dossier):
        result = check_missing_thesis(clean_dossier)
        assert result.passed

    def test_empty_thesis_fails(self, clean_dossier):
        clean_dossier.directional_thesis = ""
        result = check_missing_thesis(clean_dossier)
        assert not result.passed


class TestTreasuryTierVeto:
    def test_tier_1_passes(self, treasury_t1):
        result = check_treasury_tier(treasury_t1)
        assert result.passed

    def test_tier_0_fails(self):
        t0 = TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_0)
        result = check_treasury_tier(t0)
        assert not result.passed


class TestConfidenceFloorVeto:
    def test_normal_confidence_passes(self, clean_dossier):
        result = check_confidence_floor(clean_dossier)
        assert result.passed

    def test_very_low_confidence_fails(self, clean_dossier):
        clean_dossier.confidence = 0.1
        result = check_confidence_floor(clean_dossier)
        assert not result.passed


class TestRunAllVetoChecks:
    def test_clean_scenario_all_pass(self, clean_dossier, clean_technical, treasury_t1):
        results = run_veto_checks(clean_dossier, clean_technical, treasury_t1)
        assert all(r.passed for r in results)
        assert len(results) == 7

    def test_blackout_scenario_has_failures(self, clean_technical):
        dossier = ResearchDossier(
            directional_thesis="Test",
            direction="long",
            confidence=0.15,
            news_risk_score=0.85,
            blackout_active=True,
            blackout_reason="NFP imminent",
        )
        t1 = TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)
        results = run_veto_checks(dossier, clean_technical, t1)
        failed = [r for r in results if not r.passed]
        assert len(failed) >= 2  # blackout + news_risk + confidence floor
