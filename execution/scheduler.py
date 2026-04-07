from __future__ import annotations

import asyncio

from config import get_settings
from logging_config import get_logger

log = get_logger("scheduler")


class CycleScheduler:
    """Runs trade cycles on a fixed interval when scheduler is enabled."""

    def __init__(self, trade_cycle, interval: int | None = None) -> None:
        settings = get_settings()
        self._cycle = trade_cycle
        self._interval = interval or settings.scheduler_interval_seconds
        self._running = False
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        settings = get_settings()
        if settings.manual_mode or not settings.scheduler_enabled:
            log.info("scheduler_skipped", reason="manual_mode or scheduler disabled")
            return
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop())
        log.info("scheduler_started", interval=self._interval)

    def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            self._task = None
        log.info("scheduler_stopped")

    async def _run_loop(self) -> None:
        while self._running:
            try:
                await asyncio.sleep(self._interval)
                log.info("scheduler_trigger", interval=self._interval)
                await self._cycle.run_cycle()
            except asyncio.CancelledError:
                break
            except Exception as e:
                log.error("scheduler_cycle_error", error=str(e))
