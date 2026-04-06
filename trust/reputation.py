from __future__ import annotations

from logging_config import get_logger
from schemas.outcome import OutcomeRecord
from schemas.treasury import IncidentRecord
from schemas.trust import ReputationSnapshot

log = get_logger("reputation")

# Reputation formula weights
WEIGHTS = {
    "pnl": 0.30,
    "drawdown": 0.20,
    "validation": 0.20,
    "incident": 0.15,
    "consistency": 0.15,
}


def calculate_reputation(
    outcomes: list[OutcomeRecord],
    incidents: list[IncidentRecord],
    validation_score: float = 0.5,
    agent_id: str = "trade_tribunal_v1",
) -> ReputationSnapshot:
    if not outcomes:
        return ReputationSnapshot(agent_id=agent_id)

    # PnL score: average PnL % normalized to 0-100
    total_pnl_pct = sum(o.pnl_pct for o in outcomes)
    avg_pnl_pct = total_pnl_pct / len(outcomes)
    # Map avg PnL % to 0-100 score: +5% = 100, -5% = 0
    pnl_score = max(0.0, min(100.0, (avg_pnl_pct + 5.0) * 10.0))

    # Drawdown penalty: max drawdown across outcomes
    pnl_values = []
    running_pnl = 0.0
    for o in outcomes:
        running_pnl += o.pnl
        pnl_values.append(running_pnl)

    peak = 0.0
    max_dd = 0.0
    for val in pnl_values:
        peak = max(peak, val)
        dd = (peak - val) / peak if peak > 0 else 0.0
        max_dd = max(max_dd, dd)

    drawdown_penalty = min(100.0, max_dd * 500.0)  # 20% drawdown = 100 penalty

    # Validation score: passed through directly (0-100)
    validation_normalized = validation_score * 100.0

    # Incident penalty: sum of penalties, capped at 100
    incident_penalty = min(100.0, sum(i.penalty_applied for i in incidents))

    # Consistency bonus: reward streaks and low variance
    wins = sum(1 for o in outcomes if o.pnl > 0)
    win_rate = wins / len(outcomes) if outcomes else 0.0
    consistency_bonus = win_rate * 100.0  # 100% win rate = 100 bonus

    # Total score
    total = (
        WEIGHTS["pnl"] * pnl_score
        + WEIGHTS["validation"] * validation_normalized
        + WEIGHTS["consistency"] * consistency_bonus
        - WEIGHTS["drawdown"] * drawdown_penalty
        - WEIGHTS["incident"] * incident_penalty
    )
    total = max(0.0, min(100.0, total))

    snapshot = ReputationSnapshot(
        agent_id=agent_id,
        pnl_score=round(pnl_score, 2),
        drawdown_penalty=round(drawdown_penalty, 2),
        validation_score=round(validation_normalized, 2),
        incident_penalty=round(incident_penalty, 2),
        consistency_bonus=round(consistency_bonus, 2),
        total_score=round(total, 2),
        trades_count=len(outcomes),
        win_rate=round(win_rate, 4),
        max_drawdown_pct=round(max_dd, 4),
    )

    log.info(
        "reputation_calculated",
        total_score=snapshot.total_score,
        trades=snapshot.trades_count,
        win_rate=snapshot.win_rate,
    )

    return snapshot
