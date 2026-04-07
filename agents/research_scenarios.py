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
    # --- Additional demo scenarios ---
    "promotion": ResearchDossier(
        id="research-promotion-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="Retail Sales Beat",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=5),
                impact="medium",
                description="Retail sales beat expectations, consumer strength confirmed",
            ),
        ],
        news_risk_score=0.15,
        fed_stance="dovish",
        open_interest_context="Steadily rising — institutional accumulation visible",
        seasonality_bias="bullish",
        regime_label=RegimeLabel.RISK_ON,
        directional_thesis=(
            "Strong retail data reinforces soft-landing narrative. Dovish Fed backdrop "
            "supports risk-on positioning. Open interest rising steadily. "
            "Thesis: BTC continuation higher within established uptrend."
        ),
        direction=Direction.LONG,
        confidence=0.82,
        data_sources=["fed_calendar", "cme_oi", "seasonality_model", "news_scanner"],
        blackout_active=False,
        stale_data=False,
    ),
    "demotion": ResearchDossier(
        id="research-demotion-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="Flash Crash Event",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=1),
                impact="high",
                description="Sudden liquidation cascade triggered by exchange outage rumor",
            ),
        ],
        news_risk_score=0.90,
        fed_stance="neutral",
        open_interest_context="Collapsing — mass liquidations across exchanges",
        seasonality_bias="bearish",
        regime_label=RegimeLabel.HIGH_VOLATILITY,
        directional_thesis=(
            "Flash crash triggered critical incident. Liquidation cascade in progress. "
            "This scenario is designed to trigger a CRITICAL incident and treasury demotion."
        ),
        direction=Direction.SHORT,
        confidence=0.10,
        data_sources=["news_scanner"],
        blackout_active=True,
        blackout_reason="Flash crash — emergency blackout active",
        stale_data=True,
        stale_fields=["open_interest_context", "seasonality_bias"],
    ),
    "exec_failure": ResearchDossier(
        id="research-exec-failure-001",
        asset="BTC",
        macro_events=[
            MacroEvent(
                name="Quiet Session",
                timestamp=datetime.now(timezone.utc) - timedelta(hours=8),
                impact="low",
                description="Low-impact day — no macro catalysts",
            ),
        ],
        news_risk_score=0.10,
        fed_stance="neutral",
        open_interest_context="Stable — range-bound positioning",
        seasonality_bias="neutral",
        regime_label=RegimeLabel.LOW_VOLATILITY,
        directional_thesis=(
            "Quiet session with no catalysts. Thesis is moderate but execution adapter "
            "will simulate a failure to test error handling paths."
        ),
        direction=Direction.LONG,
        confidence=0.60,
        data_sources=["fed_calendar", "seasonality_model"],
        blackout_active=False,
        stale_data=False,
    ),
    "missing_data": ResearchDossier(
        id="research-missing-data-001",
        asset="BTC",
        macro_events=[],
        news_risk_score=0.0,
        fed_stance="unknown",
        open_interest_context="",
        seasonality_bias="neutral",
        regime_label=RegimeLabel.NEUTRAL,
        directional_thesis="",  # Empty thesis — should trigger veto
        direction=Direction.LONG,
        confidence=0.05,
        data_sources=[],
        blackout_active=False,
        stale_data=True,
        stale_fields=["open_interest_context", "fed_stance", "macro_events"],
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
