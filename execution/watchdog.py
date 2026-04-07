from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from logging_config import get_logger
from schemas.enums import IncidentSeverity, IncidentType
from schemas.outcome import OutcomeRecord
from schemas.trade import ExecutionReceipt, TradeIntent
from schemas.treasury import IncidentRecord, TreasuryTierSnapshot

log = get_logger("watchdog")


class WatchdogService:
    """Monitors system health and detects incidents."""

    DEAD_MAN_MULTIPLIER = 3  # trigger cancel-all after N missed heartbeats

    def __init__(self, heartbeat_interval: float = 30.0) -> None:
        self.heartbeat_interval = heartbeat_interval
        self.last_heartbeat: datetime = datetime.now(timezone.utc)
        self.healthy: bool = True
        self._running: bool = False
        self._task: asyncio.Task | None = None
        self._executor = None  # set externally to enable cancel-all
        self._emergency_stopped: bool = False

    def heartbeat(self) -> None:
        self.last_heartbeat = datetime.now(timezone.utc)

    def start(self) -> None:
        if not self._running:
            self._running = True
            self._task = asyncio.create_task(self._run_loop())
            log.info("watchdog_started", interval=self.heartbeat_interval)

    def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        log.info("watchdog_stopped")

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self.heartbeat_interval)
                incident = self.check_heartbeat()
                if incident:
                    self.healthy = False
                    log.warning("watchdog_incident", type=incident.incident_type)
                    # Dead-man switch: if no heartbeat for N×interval, cancel all
                    elapsed = (datetime.now(timezone.utc) - self.last_heartbeat).total_seconds()
                    if elapsed > self.heartbeat_interval * self.DEAD_MAN_MULTIPLIER:
                        await self.emergency_cancel_all()
                else:
                    self.healthy = True
            except asyncio.CancelledError:
                break

    async def emergency_stop(self) -> None:
        """Trigger emergency stop: cancel all open orders and mark unhealthy."""
        self._emergency_stopped = True
        self.healthy = False
        await self.emergency_cancel_all()
        log.critical("emergency_stop_triggered")

    async def emergency_cancel_all(self) -> None:
        """Cancel all open orders via the executor adapter (best-effort)."""
        if self._executor is None:
            log.warning("cancel_all_skipped", reason="no executor attached")
            return
        try:
            positions = await self._executor.get_open_positions()
            for pos in positions:
                try:
                    await self._executor.cancel_order(pos.order_id)
                    log.info("order_cancelled", order_id=pos.order_id)
                except Exception as e:
                    log.error("cancel_order_failed", order_id=pos.order_id, error=str(e))
        except Exception as e:
            log.error("cancel_all_failed", error=str(e))

    # --- Incident detectors ---

    def check_heartbeat(self) -> IncidentRecord | None:
        now = datetime.now(timezone.utc)
        elapsed = (now - self.last_heartbeat).total_seconds()
        if elapsed > self.heartbeat_interval * 2:
            return IncidentRecord(
                incident_type=IncidentType.MISSED_HEARTBEAT,
                severity=IncidentSeverity.MEDIUM,
                description=f"No heartbeat for {elapsed:.0f}s (limit: {self.heartbeat_interval * 2:.0f}s)",
                penalty_applied=5.0,
            )
        return None

    def check_drawdown(
        self, treasury: TreasuryTierSnapshot, outcomes: list[OutcomeRecord]
    ) -> IncidentRecord | None:
        daily_pnl = sum(o.pnl for o in outcomes if not o.is_open)
        if treasury.daily_loss_cap > 0 and abs(daily_pnl) > treasury.daily_loss_cap and daily_pnl < 0:
            return IncidentRecord(
                incident_type=IncidentType.DRAWDOWN_BREACH,
                severity=IncidentSeverity.HIGH,
                description=(
                    f"Daily PnL ${daily_pnl:,.2f} exceeds daily loss cap "
                    f"${treasury.daily_loss_cap:,.2f}"
                ),
                penalty_applied=15.0,
            )
        return None

    def check_execution_mismatch(
        self, intent: TradeIntent, receipt: ExecutionReceipt
    ) -> IncidentRecord | None:
        if intent.entry_price == 0:
            return None
        deviation = abs(receipt.fill_price - intent.entry_price) / intent.entry_price
        if deviation > 0.05:  # >5% deviation
            return IncidentRecord(
                incident_type=IncidentType.EXECUTION_MISMATCH,
                severity=IncidentSeverity.HIGH,
                description=(
                    f"Fill price ${receipt.fill_price:,.2f} deviates {deviation:.1%} "
                    f"from intent ${intent.entry_price:,.2f}"
                ),
                penalty_applied=15.0,
            )
        return None

    def check_blackout_violation(
        self, blackout_active: bool, trade_time: datetime | None = None
    ) -> IncidentRecord | None:
        if blackout_active:
            return IncidentRecord(
                incident_type=IncidentType.EVENT_BLACKOUT_VIOLATION,
                severity=IncidentSeverity.CRITICAL,
                description="Trade attempted during active macro blackout window",
                penalty_applied=30.0,
            )
        return None

    def check_cycle_health(
        self,
        intent: TradeIntent | None = None,
        receipt: ExecutionReceipt | None = None,
        treasury: TreasuryTierSnapshot | None = None,
        outcomes: list[OutcomeRecord] | None = None,
        blackout_active: bool = False,
    ) -> list[IncidentRecord]:
        """Run all applicable checks for a completed cycle."""
        incidents: list[IncidentRecord] = []

        heartbeat = self.check_heartbeat()
        if heartbeat:
            incidents.append(heartbeat)

        if intent and receipt:
            mismatch = self.check_execution_mismatch(intent, receipt)
            if mismatch:
                incidents.append(mismatch)

        if treasury and outcomes:
            drawdown = self.check_drawdown(treasury, outcomes)
            if drawdown:
                incidents.append(drawdown)

        if blackout_active:
            violation = self.check_blackout_violation(blackout_active)
            if violation:
                incidents.append(violation)

        return incidents

    def get_status(self) -> dict:
        now = datetime.now(timezone.utc)
        elapsed = (now - self.last_heartbeat).total_seconds()
        return {
            "healthy": self.healthy,
            "running": self._running,
            "emergency_stopped": self._emergency_stopped,
            "last_heartbeat": self.last_heartbeat.isoformat(),
            "seconds_since_heartbeat": round(elapsed, 1),
            "heartbeat_interval": self.heartbeat_interval,
        }
