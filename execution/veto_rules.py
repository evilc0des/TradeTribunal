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


# Ordered list of all veto checks
VETO_RULES = [
    check_blackout,
    check_news_risk,
    check_missing_thesis,
    check_treasury_tier,
    check_confidence_floor,
]


def run_veto_checks(
    dossier: ResearchDossier,
    technical: TechnicalConfirmation,
    treasury: TreasuryTierSnapshot,
) -> list[VetoResult]:
    results = []
    for rule in VETO_RULES:
        result = rule(dossier=dossier, technical=technical, treasury=treasury)
        results.append(result)
    return results
