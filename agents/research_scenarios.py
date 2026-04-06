from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

from schemas.enums import Direction, RegimeLabel
from schemas.research import MacroEvent, ResearchDossier

SCENARIOS: dict[str, ResearchDossier] = {
    "bullish": ResearchDossier(
        id="research-bullish-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="FOMC Rate Decision",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=6),
                impact="high",
                description="Fed held rates steady with dovish commentary suggesting cuts ahead",
            ),
        ],
        news_risk_score=0.2,
        fed_stance="dovish",
        open_interest_context="Rising — new longs entering, bullish positioning building",
        seasonality_bias="bullish",
        regime_label=RegimeLabel.RISK_ON,
        directional_thesis=(
            "Post-FOMC dovish pivot supports risk assets. BTC open interest rising with "
            "bullish positioning. Seasonality supportive for the period. Low news risk. "
            "Thesis: BTC likely to push higher over next 24-48 hours."
        ),
        direction=Direction.LONG,
        confidence=0.78,
        data_sources=["fed_calendar", "cme_oi", "seasonality_model", "news_scanner"],
        blackout_active=False,
        stale_data=False,
    ),
    "bearish": ResearchDossier(
        id="research-bearish-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="CPI Release",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=3),
                impact="high",
                description="CPI came in hotter than expected, hawkish repricing underway",
            ),
        ],
        news_risk_score=0.35,
        fed_stance="hawkish",
        open_interest_context="Declining — longs exiting, risk-off flows visible",
        seasonality_bias="bearish",
        regime_label=RegimeLabel.RISK_OFF,
        directional_thesis=(
            "Hawkish CPI surprise forces rate-cut expectations lower. Risk assets under pressure. "
            "Open interest declining as longs liquidate. Funding rates turning negative. "
            "Thesis: BTC likely to sell off over next 24 hours."
        ),
        direction=Direction.SHORT,
        confidence=0.72,
        data_sources=["fed_calendar", "cme_oi", "seasonality_model", "news_scanner"],
        blackout_active=False,
        stale_data=False,
    ),
    "blackout": ResearchDossier(
        id="research-blackout-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="NFP Employment Report",
                timestamp=datetime.now(timezone.utc) + timedelta(hours=2),
                impact="high",
                description="Non-Farm Payrolls release imminent — high uncertainty window",
            ),
        ],
        news_risk_score=0.85,
        fed_stance="neutral",
        open_interest_context="Flat — market waiting for data",
        seasonality_bias="neutral",
        regime_label=RegimeLabel.HIGH_VOLATILITY,
        directional_thesis=(
            "Major macro event (NFP) in 2 hours. Uncertainty too high to form a reliable thesis. "
            "Market is in wait-and-see mode. No trade until event passes and data is digested."
        ),
        direction=Direction.LONG,  # Irrelevant — blackout blocks trade
        confidence=0.15,
        data_sources=["fed_calendar", "news_scanner"],
        blackout_active=True,
        blackout_reason="NFP release in 2 hours — macro blackout window active",
        stale_data=False,
    ),
    "conflicting": ResearchDossier(
        id="research-conflicting-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="ECB Rate Decision",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=4),
                impact="medium",
                description="ECB cut rates but signaled caution — mixed market reaction",
            ),
        ],
        news_risk_score=0.5,
        fed_stance="neutral",
        open_interest_context="Mixed — some new shorts but longs holding",
        seasonality_bias="neutral",
        regime_label=RegimeLabel.NEUTRAL,
        directional_thesis=(
            "ECB cut rates (bullish for risk) but hawkish guidance (bearish for risk). "
            "Open interest mixed. Seasonality neutral. No clear directional edge. "
            "Thesis is weak — defer until signals align."
        ),
        direction=Direction.LONG,
        confidence=0.40,
        data_sources=["fed_calendar", "cme_oi", "seasonality_model", "news_scanner"],
        blackout_active=False,
        stale_data=True,
        stale_fields=["open_interest_context"],
    ),
}


def get_scenario(name: str) -> ResearchDossier:
    if name not in SCENARIOS:
        available = ", ".join(SCENARIOS.keys())
        raise ValueError(f"Unknown scenario '{name}'. Available: {available}")
    dossier = SCENARIOS[name].model_copy(deep=True)
    dossier.id = f"research-{name}-{uuid.uuid4().hex[:8]}"
    return dossier


def list_scenarios() -> list[str]:
    return list(SCENARIOS.keys())
