"""Seed the database with all demo scenarios for demo mode.

Usage:
    uv run python scripts/seed_demo.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from execution.orchestrator import TradeCycle
from logging_config import setup_logging
from storage.database import init_db

DEMO_SCENARIOS = ["bullish", "bearish", "blackout", "conflicting"]


async def main() -> None:
    setup_logging()
    await init_db()

    cycle = TradeCycle()

    print(f"Seeding {len(DEMO_SCENARIOS)} demo scenarios...\n")

    for scenario in DEMO_SCENARIOS:
        print(f"  Running scenario: {scenario}...")
        result = await cycle.run_cycle(scenario=scenario)
        status = "EXECUTED" if result.trade_intent else result.final_verdict.upper()
        print(f"    -> {status} (cycle {result.cycle_id})")
        if result.errors:
            for err in result.errors:
                print(f"    [!] {err}")

    print(f"\nDone. {len(DEMO_SCENARIOS)} cycles persisted to the database.")


if __name__ == "__main__":
    asyncio.run(main())
