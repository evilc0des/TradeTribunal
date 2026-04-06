from __future__ import annotations

import random
import uuid

from logging_config import get_logger
from schemas.enums import ExecutionStatus
from schemas.trade import ExecutionReceipt, TradeIntent

log = get_logger("mock_executor")

# Simulated slippage range (basis points)
SLIPPAGE_BPS_RANGE = (-5, 15)
# Simulated fee rate
FEE_RATE = 0.001  # 0.1%


class MockExecutionAdapter:
    async def execute(self, intent: TradeIntent) -> ExecutionReceipt:
        # Simulate small slippage
        slippage_bps = random.randint(*SLIPPAGE_BPS_RANGE)
        slippage_factor = 1 + (slippage_bps / 10_000)
        fill_price = round(intent.entry_price * slippage_factor, 2)
        fill_size = intent.size
        fees = round(fill_price * fill_size * FEE_RATE, 4)

        receipt = ExecutionReceipt(
            id=f"exec-{uuid.uuid4().hex[:12]}",
            trade_intent_id=intent.id,
            order_id=f"MOCK-{uuid.uuid4().hex[:8].upper()}",
            fill_price=fill_price,
            fill_size=fill_size,
            status=ExecutionStatus.FILLED,
            fees=fees,
            raw_response={
                "mock": True,
                "slippage_bps": slippage_bps,
                "original_price": intent.entry_price,
            },
        )

        log.info(
            "mock_execution",
            intent_id=intent.id,
            direction=intent.direction,
            fill_price=fill_price,
            fill_size=fill_size,
            slippage_bps=slippage_bps,
            fees=fees,
        )

        return receipt
