"""Tests for WatchdogService and incident detectors."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from execution.watchdog import WatchdogService
from schemas.enums import Direction, ExecutionStatus, IncidentType, TreasuryTier
from schemas.outcome import OutcomeRecord
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import TreasuryTierSnapshot


@pytest.fixture
def watchdog():
    return WatchdogService(heartbeat_interval=10.0)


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
def treasury_t1():
    return TreasuryTierSnapshot.from_tier(TreasuryTier.TIER_1)


class TestHeartbeat:
    def test_healthy_heartbeat(self, watchdog):
        watchdog.heartbeat()
        result = watchdog.check_heartbeat()
        assert result is None

    def test_missed_heartbeat(self, watchdog):
        watchdog.last_heartbeat = datetime.now(timezone.utc) - timedelta(seconds=30)
        result = watchdog.check_heartbeat()
        assert result is not None
        assert result.incident_type == IncidentType.MISSED_HEARTBEAT


class TestDrawdown:
    def test_no_breach(self, watchdog, treasury_t1):
        outcomes = [
            OutcomeRecord(
                trade_intent_id="i1", entry_price=67000, exit_price=67100,
                pnl=-10.0, is_open=False,
            )
        ]
        result = watchdog.check_drawdown(treasury_t1, outcomes)
        assert result is None

    def test_drawdown_breach(self, watchdog, treasury_t1):
        outcomes = [
            OutcomeRecord(
                trade_intent_id="i1", entry_price=67000, exit_price=66000,
                pnl=-60.0, is_open=False,
            )
        ]
        result = watchdog.check_drawdown(treasury_t1, outcomes)
        assert result is not None
        assert result.incident_type == IncidentType.DRAWDOWN_BREACH


class TestExecutionMismatch:
    def test_no_mismatch(self, watchdog, sample_intent, sample_receipt):
        result = watchdog.check_execution_mismatch(sample_intent, sample_receipt)
        assert result is None

    def test_large_mismatch(self, watchdog, sample_intent):
        bad_receipt = ExecutionReceipt(
            id="exec-2",
            trade_intent_id="intent-1",
            fill_price=72000.0,  # >5% deviation
            fill_size=0.001,
            status=ExecutionStatus.FILLED,
        )
        result = watchdog.check_execution_mismatch(sample_intent, bad_receipt)
        assert result is not None
        assert result.incident_type == IncidentType.EXECUTION_MISMATCH


class TestBlackoutViolation:
    def test_no_violation(self, watchdog):
        result = watchdog.check_blackout_violation(blackout_active=False)
        assert result is None

    def test_violation(self, watchdog):
        result = watchdog.check_blackout_violation(blackout_active=True)
        assert result is not None
        assert result.incident_type == IncidentType.EVENT_BLACKOUT_VIOLATION


class TestCycleHealth:
    def test_clean_cycle(self, watchdog, sample_intent, sample_receipt, treasury_t1):
        watchdog.heartbeat()
        incidents = watchdog.check_cycle_health(
            intent=sample_intent,
            receipt=sample_receipt,
            treasury=treasury_t1,
            outcomes=[],
        )
        assert len(incidents) == 0

    def test_cycle_with_mismatch(self, watchdog, sample_intent, treasury_t1):
        watchdog.heartbeat()
        bad_receipt = ExecutionReceipt(
            id="exec-3",
            trade_intent_id="intent-1",
            fill_price=72000.0,
            fill_size=0.001,
            status=ExecutionStatus.FILLED,
        )
        incidents = watchdog.check_cycle_health(
            intent=sample_intent,
            receipt=bad_receipt,
            treasury=treasury_t1,
            outcomes=[],
        )
        assert any(i.incident_type == IncidentType.EXECUTION_MISMATCH for i in incidents)

    def test_status_report(self, watchdog):
        watchdog.heartbeat()
        status = watchdog.get_status()
        assert status["healthy"] is True
        assert status["running"] is False
        assert "last_heartbeat" in status
