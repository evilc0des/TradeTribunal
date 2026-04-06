"""Run a single trade cycle with a given scenario.

Usage:
    uv run python scripts/run_cycle.py --scenario bullish
    uv run python scripts/run_cycle.py --scenario blackout
    uv run python scripts/run_cycle.py --scenario bearish
    uv run python scripts/run_cycle.py --scenario conflicting
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys

# Ensure project root is on path
sys.path.insert(0, ".")

from execution.orchestrator import TradeCycle
from logging_config import setup_logging
from storage.database import init_db


async def main(scenario: str) -> None:
    setup_logging()

    # Initialize database
    await init_db()

    # Run cycle
    cycle = TradeCycle()
    result = await cycle.run_cycle(scenario=scenario)

    # Print summary
    print("\n" + "=" * 60)
    print(f"  TRADE CYCLE RESULT: {result.cycle_id}")
    print("=" * 60)
    print(f"  Scenario:      {result.scenario}")
    print(f"  Asset:         {result.dossier.asset}")
    print(f"  Direction:     {result.dossier.direction.value}")
    print(f"  Confidence:    {result.dossier.confidence:.0%}")
    print(f"  Blackout:      {'YES' if result.dossier.blackout_active else 'No'}")
    print("-" * 60)
    print(f"  Prosecutor:    {result.transcript.prosecutor_case.confidence:.0%} confidence")
    print(f"  Defense:       {len(result.transcript.defense_case.objections)} objections "
          f"({'HARD' if result.transcript.defense_case.has_hard_objections else 'soft'})")
    print(f"  Risk:          {'PASS' if result.transcript.risk_assessment.tier_compliance else 'FAIL'} "
          f"| Size: {result.transcript.risk_assessment.position_size} BTC")
    print(f"  Vetoed:        {'YES — ' + result.transcript.veto_reason if result.transcript.vetoed else 'No'}")
    print(f"  VERDICT:       {result.final_verdict.value.upper()}")
    print("-" * 60)

    if result.trade_intent:
        print(f"  Intent ID:     {result.trade_intent.id}")
        print(f"  Signed:        {'Yes' if result.trade_intent.signature else 'No'}")
        print(f"  Signer:        {result.trade_intent.signer_address[:10]}...")
    if result.execution_receipt:
        print(f"  Fill Price:    ${result.execution_receipt.fill_price:,.2f}")
        print(f"  Fill Size:     {result.execution_receipt.fill_size} BTC")
        print(f"  Status:        {result.execution_receipt.status.value}")
    if result.outcome:
        print(f"  PnL:           ${result.outcome.pnl:,.4f} ({result.outcome.pnl_pct:+.2f}%)")
        print(f"  Exit:          {result.outcome.exit_reason.value if result.outcome.exit_reason else 'open'}")

    print("-" * 60)
    if result.reputation:
        print(f"  Reputation:    {result.reputation.total_score:.1f}/100")
        print(f"  Win Rate:      {result.reputation.win_rate:.0%}")
    if result.treasury_snapshot:
        print(f"  Treasury Tier: {result.treasury_snapshot.current_tier.value}")
        print(f"  Max Size:      {result.treasury_snapshot.max_position_size} BTC")

    if result.errors:
        print("-" * 60)
        print("  ERRORS:")
        for err in result.errors:
            print(f"    - {err}")

    print("=" * 60 + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run a Trade Tribunal cycle")
    parser.add_argument(
        "--scenario",
        choices=["bullish", "bearish", "blackout", "conflicting"],
        default="bullish",
        help="Mock research scenario to use",
    )
    args = parser.parse_args()
    asyncio.run(main(args.scenario))
