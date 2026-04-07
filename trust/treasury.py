from __future__ import annotations

from datetime import datetime, timezone

from logging_config import get_logger
from schemas.enums import IncidentSeverity, TreasuryTier
from schemas.treasury import TIER_CONFIGS, IncidentRecord, TreasuryTierSnapshot
from schemas.trust import ReputationSnapshot

log = get_logger("treasury_manager")

# Promotion thresholds
PROMOTION_MIN_TRADES = 5
PROMOTION_MIN_SCORE = 60.0
PROMOTION_MIN_WIN_RATE = 0.55

# Demotion thresholds
DEMOTION_SCORE_THRESHOLD = 30.0
DEMOTION_DRAWDOWN_THRESHOLD = 0.10  # 10% max drawdown

# Freeze thresholds
FREEZE_CRITICAL_COUNT = 2  # >=2 critical incidents in window → freeze
FREEZE_WINDOW_HOURS = 24

# Incident penalties
INCIDENT_PENALTIES: dict[IncidentSeverity, float] = {
    IncidentSeverity.LOW: 2.0,
    IncidentSeverity.MEDIUM: 5.0,
    IncidentSeverity.HIGH: 15.0,
    IncidentSeverity.CRITICAL: 30.0,
}

TIER_ORDER = [TreasuryTier.TIER_0, TreasuryTier.TIER_1, TreasuryTier.TIER_2, TreasuryTier.TIER_3]


class TreasuryManager:
    def __init__(self, initial_tier: TreasuryTier = TreasuryTier.TIER_0) -> None:
        self.current_tier = initial_tier
        self.incident_penalty_total = 0.0
        self.frozen = False
        self._freeze_reason = ""
        self._recent_critical_times: list[datetime] = []

    def get_snapshot(self) -> TreasuryTierSnapshot:
        return TreasuryTierSnapshot.from_tier(self.current_tier)

    def can_trade(self) -> bool:
        return not self.frozen and self.current_tier != TreasuryTier.TIER_0

    def freeze(self, reason: str = "manual freeze") -> None:
        self.frozen = True
        self._freeze_reason = reason
        log.warning("treasury_frozen", reason=reason)

    def unfreeze(self) -> None:
        old_reason = self._freeze_reason
        self.frozen = False
        self._freeze_reason = ""
        self._recent_critical_times.clear()
        log.info("treasury_unfrozen", previous_reason=old_reason)

    def _check_auto_freeze(self) -> None:
        """Auto-freeze if too many critical incidents in the time window."""
        now = datetime.now(timezone.utc)
        cutoff = now.timestamp() - FREEZE_WINDOW_HOURS * 3600
        self._recent_critical_times = [
            t for t in self._recent_critical_times if t.timestamp() > cutoff
        ]
        if len(self._recent_critical_times) >= FREEZE_CRITICAL_COUNT:
            self.freeze(
                f">={FREEZE_CRITICAL_COUNT} critical incidents in {FREEZE_WINDOW_HOURS}h"
            )

    def evaluate_promotion(self, reputation: ReputationSnapshot) -> bool:
        if self.current_tier == TreasuryTier.TIER_3:
            return False  # Already at max tier

        if reputation.trades_count < PROMOTION_MIN_TRADES:
            return False
        if reputation.total_score < PROMOTION_MIN_SCORE:
            return False
        if reputation.win_rate < PROMOTION_MIN_WIN_RATE:
            return False
        if reputation.max_drawdown_pct > DEMOTION_DRAWDOWN_THRESHOLD:
            return False

        return True

    def evaluate_demotion(
        self, reputation: ReputationSnapshot, recent_incidents: list[IncidentRecord]
    ) -> bool:
        if self.current_tier == TreasuryTier.TIER_0:
            return False  # Already at min tier

        # Demote on low score
        if reputation.total_score < DEMOTION_SCORE_THRESHOLD:
            return True

        # Demote on high drawdown
        if reputation.max_drawdown_pct > DEMOTION_DRAWDOWN_THRESHOLD:
            return True

        # Demote on critical incidents
        critical_count = sum(
            1 for i in recent_incidents if i.severity == IncidentSeverity.CRITICAL
        )
        if critical_count > 0:
            return True

        # Demote on accumulated high-severity incidents
        high_count = sum(
            1 for i in recent_incidents if i.severity in (IncidentSeverity.HIGH, IncidentSeverity.CRITICAL)
        )
        if high_count >= 3:
            return True

        return False

    def apply_incident(self, incident: IncidentRecord) -> float:
        penalty = INCIDENT_PENALTIES.get(incident.severity, 0.0)
        self.incident_penalty_total += penalty
        log.info(
            "incident_penalty_applied",
            type=incident.incident_type,
            severity=incident.severity,
            penalty=penalty,
            total_penalty=self.incident_penalty_total,
        )
        # Track critical incidents for auto-freeze
        if incident.severity == IncidentSeverity.CRITICAL:
            self._recent_critical_times.append(datetime.now(timezone.utc))
            self._check_auto_freeze()
        return penalty

    def promote(self) -> TreasuryTier:
        idx = TIER_ORDER.index(self.current_tier)
        if idx < len(TIER_ORDER) - 1:
            old_tier = self.current_tier
            self.current_tier = TIER_ORDER[idx + 1]
            self.incident_penalty_total = 0.0  # Reset on promotion
            log.info("tier_promoted", old=old_tier, new=self.current_tier)
        return self.current_tier

    def demote(self) -> TreasuryTier:
        idx = TIER_ORDER.index(self.current_tier)
        if idx > 0:
            old_tier = self.current_tier
            self.current_tier = TIER_ORDER[idx - 1]
            log.info("tier_demoted", old=old_tier, new=self.current_tier)
        return self.current_tier

    def update_tier(
        self, reputation: ReputationSnapshot, recent_incidents: list[IncidentRecord]
    ) -> TreasuryTier:
        if self.evaluate_demotion(reputation, recent_incidents):
            return self.demote()
        if self.evaluate_promotion(reputation):
            return self.promote()
        return self.current_tier
