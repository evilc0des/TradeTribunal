from __future__ import annotations

from schemas.research import ResearchDossier
from schemas.technical import TechnicalConfirmation
from schemas.tribunal import VetoResult
from schemas.treasury import TreasuryTierSnapshot
from schemas.enums import TreasuryTier


def check_blackout(dossier: ResearchDossier, **_) -> VetoResult:
    if dossier.blackout_active:
        return VetoResult(
            rule_name="macro_blackout",
            passed=False,
            reason=f"Macro blackout active: {dossier.blackout_reason}",
        )
    return VetoResult(rule_name="macro_blackout", passed=True)


def check_news_risk(dossier: ResearchDossier, **_) -> VetoResult:
    if dossier.news_risk_score >= 0.8:
        return VetoResult(
            rule_name="news_risk_extreme",
            passed=False,
            reason=f"News risk score {dossier.news_risk_score:.0%} exceeds hard limit (80%)",
        )
    return VetoResult(rule_name="news_risk_extreme", passed=True)


def check_missing_thesis(dossier: ResearchDossier, **_) -> VetoResult:
    if not dossier.directional_thesis or not dossier.directional_thesis.strip():
        return VetoResult(
            rule_name="missing_thesis",
            passed=False,
            reason="No directional thesis provided in research dossier",
        )
    return VetoResult(rule_name="missing_thesis", passed=True)


def check_treasury_tier(treasury: TreasuryTierSnapshot, **_) -> VetoResult:
    if treasury.current_tier == TreasuryTier.TIER_0:
        return VetoResult(
            rule_name="treasury_tier_zero",
            passed=False,
            reason="Treasury tier 0 — observe only, no trading allowed",
        )
    return VetoResult(rule_name="treasury_tier_zero", passed=True)


def check_confidence_floor(dossier: ResearchDossier, **_) -> VetoResult:
    if dossier.confidence < 0.2:
        return VetoResult(
            rule_name="confidence_floor",
            passed=False,
            reason=f"Research confidence {dossier.confidence:.0%} below absolute floor (20%)",
        )
    return VetoResult(rule_name="confidence_floor", passed=True)


def check_watchdog_healthy(watchdog=None, **_) -> VetoResult:
    if watchdog is not None and not watchdog.healthy:
        return VetoResult(
            rule_name="watchdog_unhealthy",
            passed=False,
            reason="Watchdog reports system unhealthy — trading suspended",
        )
    return VetoResult(rule_name="watchdog_unhealthy", passed=True)


def check_daily_drawdown(treasury: TreasuryTierSnapshot = None, daily_pnl: float = 0.0, **_) -> VetoResult:
    if treasury and treasury.daily_loss_cap > 0 and daily_pnl < 0:
        if abs(daily_pnl) >= treasury.daily_loss_cap:
            return VetoResult(
                rule_name="daily_drawdown_breached",
                passed=False,
                reason=(
                    f"Daily PnL ${daily_pnl:,.2f} has breached daily loss cap "
                    f"${treasury.daily_loss_cap:,.2f}"
                ),
            )
    return VetoResult(rule_name="daily_drawdown_breached", passed=True)


def check_validation_backlog(unresolved_validations: int = 0, **_) -> VetoResult:
    threshold = 3
    if unresolved_validations > threshold:
        return VetoResult(
            rule_name="validation_backlog_unresolved",
            passed=False,
            reason=(
                f"{unresolved_validations} unresolved validations exceed "
                f"backlog threshold ({threshold})"
            ),
        )
    return VetoResult(rule_name="validation_backlog_unresolved", passed=True)


def check_treasury_frozen(treasury: TreasuryTierSnapshot = None, frozen: bool = False, **_) -> VetoResult:
    if frozen:
        return VetoResult(
            rule_name="treasury_frozen",
            passed=False,
            reason="Treasury is frozen — all trading suspended until unfrozen",
        )
    return VetoResult(rule_name="treasury_frozen", passed=True)


# Ordered list of all veto checks
VETO_RULES = [
    check_blackout,
    check_news_risk,
    check_missing_thesis,
    check_treasury_tier,
    check_treasury_frozen,
    check_confidence_floor,
    check_watchdog_healthy,
    check_daily_drawdown,
    check_validation_backlog,
]


def run_veto_checks(
    dossier: ResearchDossier,
    technical: TechnicalConfirmation,
    treasury: TreasuryTierSnapshot,
    watchdog=None,
    daily_pnl: float = 0.0,
    unresolved_validations: int = 0,
    frozen: bool = False,
) -> list[VetoResult]:
    results = []
    for rule in VETO_RULES:
        result = rule(
            dossier=dossier,
            technical=technical,
            treasury=treasury,
            watchdog=watchdog,
            daily_pnl=daily_pnl,
            unresolved_validations=unresolved_validations,
            frozen=frozen,
        )
        results.append(result)
    return results
