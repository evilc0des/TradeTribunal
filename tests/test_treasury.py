import pytest
from schemas.enums import IncidentSeverity, IncidentType, TreasuryTier
from schemas.treasury import IncidentRecord
from schemas.trust import ReputationSnapshot
from trust.treasury import TreasuryManager


class TestTreasuryTierZero:
    def test_tier_zero_cannot_trade(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        assert not tm.can_trade()

    def test_tier_zero_snapshot(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        snap = tm.get_snapshot()
        assert snap.max_position_size == 0.0


class TestTreasuryPromotion:
    def test_promote_from_tier_0(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        rep = ReputationSnapshot(
            total_score=65.0,
            trades_count=6,
            win_rate=0.6,
            max_drawdown_pct=0.05,
        )
        assert tm.evaluate_promotion(rep)

    def test_promote_increments_tier(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        tm.promote()
        assert tm.current_tier == TreasuryTier.TIER_1

    def test_cannot_promote_above_tier_3(self):
        tm = TreasuryManager(TreasuryTier.TIER_3)
        rep = ReputationSnapshot(total_score=90.0, trades_count=20, win_rate=0.8, max_drawdown_pct=0.01)
        assert not tm.evaluate_promotion(rep)

    def test_no_promote_with_few_trades(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        rep = ReputationSnapshot(total_score=90.0, trades_count=2, win_rate=0.8, max_drawdown_pct=0.01)
        assert not tm.evaluate_promotion(rep)


class TestTreasuryDemotion:
    def test_demote_on_low_score(self):
        tm = TreasuryManager(TreasuryTier.TIER_2)
        rep = ReputationSnapshot(total_score=20.0, trades_count=10, win_rate=0.3)
        assert tm.evaluate_demotion(rep, [])

    def test_demote_decrements_tier(self):
        tm = TreasuryManager(TreasuryTier.TIER_2)
        tm.demote()
        assert tm.current_tier == TreasuryTier.TIER_1

    def test_cannot_demote_below_tier_0(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        rep = ReputationSnapshot(total_score=10.0)
        assert not tm.evaluate_demotion(rep, [])

    def test_demote_on_critical_incident(self):
        tm = TreasuryManager(TreasuryTier.TIER_1)
        rep = ReputationSnapshot(total_score=80.0, trades_count=10, win_rate=0.8)
        incidents = [
            IncidentRecord(
                incident_type=IncidentType.DRAWDOWN_BREACH,
                severity=IncidentSeverity.CRITICAL,
                description="Test",
            )
        ]
        assert tm.evaluate_demotion(rep, incidents)


class TestTreasuryIncidents:
    def test_apply_incident_penalty(self):
        tm = TreasuryManager(TreasuryTier.TIER_1)
        incident = IncidentRecord(
            incident_type=IncidentType.MISSED_HEARTBEAT,
            severity=IncidentSeverity.MEDIUM,
            description="Test",
        )
        penalty = tm.apply_incident(incident)
        assert penalty == 5.0
        assert tm.incident_penalty_total == 5.0


class TestTreasuryUpdateTier:
    def test_update_promotes_on_good_reputation(self):
        tm = TreasuryManager(TreasuryTier.TIER_0)
        rep = ReputationSnapshot(total_score=70.0, trades_count=10, win_rate=0.7, max_drawdown_pct=0.03)
        result = tm.update_tier(rep, [])
        assert result == TreasuryTier.TIER_1

    def test_update_demotes_on_bad_reputation(self):
        tm = TreasuryManager(TreasuryTier.TIER_2)
        rep = ReputationSnapshot(total_score=25.0, trades_count=10, win_rate=0.2, max_drawdown_pct=0.15)
        result = tm.update_tier(rep, [])
        assert result == TreasuryTier.TIER_1
