from enum import StrEnum


class Direction(StrEnum):
    LONG = "long"
    SHORT = "short"


class Verdict(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    DEFER = "defer"


class TreasuryTier(StrEnum):
    TIER_0 = "tier_0"
    TIER_1 = "tier_1"
    TIER_2 = "tier_2"
    TIER_3 = "tier_3"


class IncidentType(StrEnum):
    MISSED_HEARTBEAT = "missed_heartbeat"
    EMERGENCY_CANCEL = "emergency_cancel"
    STOP_OVERRIDE = "stop_override"
    MISSING_ARTIFACT = "missing_artifact"
    INVALID_SIGNATURE = "invalid_signature"
    DRAWDOWN_BREACH = "drawdown_breach"
    EXECUTION_MISMATCH = "execution_mismatch"
    EVENT_BLACKOUT_VIOLATION = "event_blackout_violation"


class RegimeLabel(StrEnum):
    RISK_ON = "risk_on"
    RISK_OFF = "risk_off"
    NEUTRAL = "neutral"
    HIGH_VOLATILITY = "high_volatility"
    LOW_VOLATILITY = "low_volatility"


class TrendDirection(StrEnum):
    UP = "up"
    DOWN = "down"
    SIDEWAYS = "sideways"


class AtrRegime(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    EXTREME = "extreme"


class ExitReason(StrEnum):
    TAKE_PROFIT = "take_profit"
    STOP_LOSS = "stop_loss"
    TRAILING_STOP = "trailing_stop"
    TIME_EXIT = "time_exit"
    MANUAL = "manual"
    EMERGENCY = "emergency"


class ExecutionStatus(StrEnum):
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    PENDING = "pending"


class IncidentSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
