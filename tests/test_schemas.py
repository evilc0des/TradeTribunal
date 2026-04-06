import pytest
from schemas.enums import Direction, Verdict, TreasuryTier, IncidentType, RegimeLabel, TrendDirection
from schemas.research import ResearchDossier, MacroEvent
from schemas.technical import TechnicalConfirmation
from schemas.tribunal import ProsecutorCase, DefenseCase, RiskAssessment, JudgeVerdict, TribunalTranscript, VetoResult
from schemas.trade import TradeIntent, ExecutionReceipt
from schemas.outcome import OutcomeRecord
from schemas.trust import ReputationSnapshot
from schemas.treasury import TreasuryTierSnapshot, IncidentRecord


class TestEnums:
    def test_direction_values(self):
        assert Direction.LONG == "long"
        assert Direction.SHORT == "short"

    def test_verdict_values(self):
        assert Verdict.APPROVE == "approve"
        assert Verdict.REJECT == "reject"
        assert Verdict.DEFER == "defer"

    def test_treasury_tier_values(self):
        assert TreasuryTier.TIER_0 == "tier_0"
        assert TreasuryTier.TIER_3 == "tier_3"


class TestResearchDossier:
    def test_create_valid(self):
        dossier = ResearchDossier(
            directional_thesis="Test thesis",
            direction=Direction.LONG,
            confidence=0.75,
            news_risk_score=0.3,
        )
        assert dossier.asset == "BTC"
        assert dossier.confidence == 0.75

    def test_confidence_bounds(self):
        with pytest.raises(Exception):
            ResearchDossier(
                directional_thesis="Test",
                direction=Direction.LONG,
                confidence=1.5,
                news_risk_score=0.3,
            )

    def test_serialization_roundtrip(self):
        dossier = ResearchDossier(
            directional_thesis="Test",
            direction=Direction.LONG,
            confidence=0.5,
            news_risk_score=0.2,
        )
        json_str = dossier.model_dump_json()
        restored = ResearchDossier.model_validate_json(json_str)
        assert restored.confidence == dossier.confidence


class TestTechnicalConfirmation:
    def test_create_valid(self):
        tech = TechnicalConfirmation(
            trend_direction=TrendDirection.UP,
            atr_regime="normal",
            trigger_signal="Test signal",
            confirms_thesis=True,
            invalidation_price=60000.0,
        )
        assert tech.confirms_thesis is True


class TestTribunalSchemas:
    def test_prosecutor_case(self):
        case = ProsecutorCase(
            thesis="Bull case",
            direction=Direction.LONG,
            catalyst="Fed dovish",
            invalidation="Price breaks 60000",
            confidence=0.8,
        )
        assert case.confidence == 0.8

    def test_judge_verdict(self):
        verdict = JudgeVerdict(
            verdict=Verdict.APPROVE,
            reasoning="Strong case",
            confidence=0.85,
        )
        assert verdict.verdict == Verdict.APPROVE


class TestTradeSchemas:
    def test_trade_intent(self):
        intent = TradeIntent(
            tribunal_id="test-123",
            direction=Direction.LONG,
            entry_price=67000.0,
            stop_price=65000.0,
            size=0.001,
        )
        assert intent.asset == "BTC"
        assert intent.signature == ""

    def test_execution_receipt(self):
        receipt = ExecutionReceipt(
            trade_intent_id="test-123",
            fill_price=67000.0,
            fill_size=0.001,
            status="filled",
        )
        assert receipt.status == "filled"


class TestTreasurySchemas:
    def test_tier_snapshot_from_tier(self):
        snapshot = TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)
        assert snapshot.max_position_size == 0.001
        assert snapshot.daily_loss_cap == 50.0

    def test_tier_0_no_position(self):
        snapshot = TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_0)
        assert snapshot.max_position_size == 0.0

    def test_incident_record(self):
        incident = IncidentRecord(
            incident_type=IncidentType.DRAWDOWN_BREACH,
            severity="high",
            description="Daily drawdown exceeded",
        )
        assert incident.penalty_applied == 0.0


class TestReputationSchema:
    def test_default_reputation(self):
        rep = ReputationSnapshot()
        assert rep.total_score == 0.0
        assert rep.trades_count == 0
