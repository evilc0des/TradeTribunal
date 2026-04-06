from __future__ import annotations

import hashlib
import json

from logging_config import get_logger
from schemas.outcome import OutcomeRecord
from schemas.research import ResearchDossier
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import TreasuryTierSnapshot
from schemas.tribunal import TribunalTranscript
from schemas.trust import ValidationCheckpoint, ValidationRequestPayload, ValidationResponsePayload

log = get_logger("validation")


def _evidence_hash(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()


class ValidationEngine:
    """Creates validation checkpoints and self-validates trade cycles."""

    def create_checkpoints(
        self,
        dossier: ResearchDossier,
        transcript: TribunalTranscript,
        treasury: TreasuryTierSnapshot,
        intent: TradeIntent | None = None,
        receipt: ExecutionReceipt | None = None,
        outcome: OutcomeRecord | None = None,
    ) -> list[ValidationCheckpoint]:
        checkpoints = []

        # 1. Research completeness
        checkpoints.append(self._check_research_completeness(dossier))

        # 2. Risk compliance
        checkpoints.append(self._check_risk_compliance(transcript, treasury))

        # 3. Execution integrity (only if trade was executed)
        if intent and receipt:
            checkpoints.append(self._check_execution_integrity(intent, receipt))

        # 4. Outcome integrity (only if outcome recorded)
        if intent and receipt and outcome:
            checkpoints.append(self._check_outcome_integrity(intent, receipt, outcome))

        return checkpoints

    def create_request(
        self, trade_intent_id: str, checkpoints: list[ValidationCheckpoint]
    ) -> ValidationRequestPayload:
        evidence_hashes = [cp.evidence_hash for cp in checkpoints if cp.evidence_hash]
        return ValidationRequestPayload(
            trade_intent_id=trade_intent_id,
            checkpoints=checkpoints,
            evidence_hashes=evidence_hashes,
        )

    def self_validate(self, request: ValidationRequestPayload) -> ValidationResponsePayload:
        """Local self-validation: score each checkpoint."""
        checkpoint_scores: dict[str, float] = {}
        for cp in request.checkpoints:
            checkpoint_scores[cp.name] = 1.0 if cp.passed else 0.0

        total = len(checkpoint_scores)
        overall = sum(checkpoint_scores.values()) / total if total > 0 else 0.0

        response = ValidationResponsePayload(
            request_id=request.id,
            validator_id="self_validator_v1",
            overall_score=round(overall, 4),
            checkpoint_scores=checkpoint_scores,
            comments=self._generate_comments(request.checkpoints),
        )

        log.info(
            "self_validation_complete",
            overall_score=response.overall_score,
            checkpoints=len(request.checkpoints),
            passed=sum(1 for cp in request.checkpoints if cp.passed),
        )
        return response

    # --- Checkpoint implementations ---

    def _check_research_completeness(self, dossier: ResearchDossier) -> ValidationCheckpoint:
        issues = []
        if not dossier.directional_thesis or not dossier.directional_thesis.strip():
            issues.append("missing directional_thesis")
        if dossier.confidence <= 0:
            issues.append("confidence is zero or negative")
        if not dossier.fed_stance:
            issues.append("missing fed_stance")
        if not dossier.regime_label:
            issues.append("missing regime_label")
        if not dossier.macro_events:
            issues.append("no macro_events listed")

        passed = len(issues) == 0
        evidence = _evidence_hash(dossier.model_dump_json())

        return ValidationCheckpoint(
            name="research_completeness",
            passed=passed,
            evidence_hash=evidence,
            details="; ".join(issues) if issues else "All required research fields present",
        )

    def _check_risk_compliance(
        self, transcript: TribunalTranscript, treasury: TreasuryTierSnapshot
    ) -> ValidationCheckpoint:
        issues = []
        risk = transcript.risk_assessment

        if risk.position_size > treasury.max_position_size and treasury.max_position_size > 0:
            issues.append(
                f"position size {risk.position_size} exceeds tier max {treasury.max_position_size}"
            )

        if risk.max_loss > treasury.per_trade_max_loss and treasury.per_trade_max_loss > 0:
            issues.append(
                f"max loss ${risk.max_loss:.2f} exceeds per-trade limit ${treasury.per_trade_max_loss:.2f}"
            )

        if not risk.tier_compliance:
            issues.append("risk officer flagged tier non-compliance")

        passed = len(issues) == 0
        evidence = _evidence_hash(json.dumps({
            "position_size": risk.position_size,
            "max_loss": risk.max_loss,
            "tier_compliance": risk.tier_compliance,
            "treasury_tier": treasury.current_tier.value,
        }))

        return ValidationCheckpoint(
            name="risk_compliance",
            passed=passed,
            evidence_hash=evidence,
            details="; ".join(issues) if issues else "Risk within treasury tier limits",
        )

    def _check_execution_integrity(
        self, intent: TradeIntent, receipt: ExecutionReceipt
    ) -> ValidationCheckpoint:
        issues = []

        if intent.entry_price > 0:
            slippage = abs(receipt.fill_price - intent.entry_price) / intent.entry_price
            if slippage > 0.02:  # >2% slippage
                issues.append(f"fill slippage {slippage:.2%} exceeds 2% threshold")

        if receipt.fees < 0:
            issues.append("negative fees reported")

        if receipt.fill_size != intent.size:
            issues.append(
                f"fill size {receipt.fill_size} differs from intent size {intent.size}"
            )

        passed = len(issues) == 0
        evidence = _evidence_hash(json.dumps({
            "intent_price": intent.entry_price,
            "fill_price": receipt.fill_price,
            "intent_size": intent.size,
            "fill_size": receipt.fill_size,
            "fees": receipt.fees,
        }))

        return ValidationCheckpoint(
            name="execution_integrity",
            passed=passed,
            evidence_hash=evidence,
            details="; ".join(issues) if issues else "Execution matches intent within tolerances",
        )

    def _check_outcome_integrity(
        self, intent: TradeIntent, receipt: ExecutionReceipt, outcome: OutcomeRecord
    ) -> ValidationCheckpoint:
        issues = []

        # Check PnL math
        if outcome.exit_price is not None:
            from schemas.enums import Direction

            if intent.direction == Direction.LONG:
                expected_pnl = (outcome.exit_price - receipt.fill_price) * receipt.fill_size
            else:
                expected_pnl = (receipt.fill_price - outcome.exit_price) * receipt.fill_size

            pnl_diff = abs(outcome.pnl - expected_pnl)
            if pnl_diff > 0.01:  # Allow small rounding tolerance
                issues.append(
                    f"PnL ${outcome.pnl:.4f} doesn't match expected ${expected_pnl:.4f} "
                    f"(diff: ${pnl_diff:.4f})"
                )

        if outcome.entry_price != receipt.fill_price:
            issues.append("outcome entry_price doesn't match receipt fill_price")

        passed = len(issues) == 0
        evidence = _evidence_hash(json.dumps({
            "entry_price": outcome.entry_price,
            "exit_price": outcome.exit_price,
            "pnl": outcome.pnl,
            "pnl_pct": outcome.pnl_pct,
            "fill_price": receipt.fill_price,
        }))

        return ValidationCheckpoint(
            name="outcome_integrity",
            passed=passed,
            evidence_hash=evidence,
            details="; ".join(issues) if issues else "Outcome PnL consistent with execution data",
        )

    def _generate_comments(self, checkpoints: list[ValidationCheckpoint]) -> str:
        failed = [cp for cp in checkpoints if not cp.passed]
        if not failed:
            return "All validation checkpoints passed."
        return f"{len(failed)} checkpoint(s) failed: " + "; ".join(
            f"{cp.name}: {cp.details}" for cp in failed
        )
