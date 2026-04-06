from __future__ import annotations

import hashlib
import hmac
import base64
import time
import urllib.parse
import uuid
from datetime import datetime, timezone

import httpx

from config import get_settings
from logging_config import get_logger
from schemas.enums import Direction, ExecutionStatus
from schemas.market import Candle, OrderStatus, Position, TickerData
from schemas.trade import ExecutionReceipt, TradeIntent

log = get_logger("kraken")

# Kraken REST API base URLs
KRAKEN_API_URL = "https://api.kraken.com"
# Asset pair mapping
ASSET_PAIRS = {"BTC": "XXBTZUSD", "ETH": "XETHZUSD"}
# Max retries for API calls
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 1.0  # seconds


def _get_kraken_pair(asset: str) -> str:
    return ASSET_PAIRS.get(asset.upper(), f"X{asset.upper()}ZUSD")


def _sign_request(uri_path: str, data: dict, secret: str) -> str:
    """Generate Kraken API signature."""
    post_data = urllib.parse.urlencode(data)
    encoded = (str(data["nonce"]) + post_data).encode()
    message = uri_path.encode() + hashlib.sha256(encoded).digest()
    mac = hmac.new(base64.b64decode(secret), message, hashlib.sha512)
    return base64.b64encode(mac.digest()).decode()


class KrakenMarketDataAdapter:
    """Kraken REST API adapter for market data."""

    def __init__(self, dry_run: bool = False) -> None:
        self.dry_run = dry_run
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=KRAKEN_API_URL,
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    async def _public_request(self, endpoint: str, params: dict | None = None) -> dict:
        """Make a public (unauthenticated) API request with retries."""
        client = await self._get_client()
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                resp = await client.get(f"/0/public/{endpoint}", params=params or {})
                resp.raise_for_status()
                data = resp.json()
                if data.get("error"):
                    raise RuntimeError(f"Kraken API error: {data['error']}")
                return data.get("result", {})
            except (httpx.HTTPError, RuntimeError) as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("kraken_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Kraken API failed after {MAX_RETRIES} retries: {last_error}")

    async def get_ticker(self, asset: str = "BTC") -> TickerData:
        if self.dry_run:
            log.info("kraken_dry_run", method="get_ticker", asset=asset)
            from execution.mock_executor import MockMarketDataAdapter
            return await MockMarketDataAdapter().get_ticker(asset)

        pair = _get_kraken_pair(asset)
        result = await self._public_request("Ticker", {"pair": pair})

        ticker_data = next(iter(result.values()))
        bid = float(ticker_data["b"][0])
        ask = float(ticker_data["a"][0])
        last = float(ticker_data["c"][0])
        volume = float(ticker_data["v"][1])  # 24h volume

        log.info("kraken_ticker", asset=asset, bid=bid, ask=ask, last=last)
        return TickerData(asset=asset, bid=bid, ask=ask, last=last, volume_24h=volume)

    async def get_ohlc(
        self, asset: str = "BTC", interval: int = 60, count: int = 100
    ) -> list[Candle]:
        if self.dry_run:
            log.info("kraken_dry_run", method="get_ohlc", asset=asset)
            from execution.mock_executor import MockMarketDataAdapter
            return await MockMarketDataAdapter().get_ohlc(asset, interval, count)

        pair = _get_kraken_pair(asset)
        result = await self._public_request("OHLC", {"pair": pair, "interval": interval})

        candles = []
        ohlc_data = next(iter(result.values())) if isinstance(result, dict) else []
        for row in ohlc_data[-count:]:
            candles.append(
                Candle(
                    timestamp=datetime.fromtimestamp(row[0], tz=timezone.utc),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[6]),
                )
            )
        return candles

    async def get_account_balance(self) -> dict[str, float]:
        if self.dry_run:
            log.info("kraken_dry_run", method="get_account_balance")
            return {"USD": 100_000.0, "BTC": 0.0}

        settings = get_settings()
        if not settings.kraken_api_key:
            raise RuntimeError("Kraken API key not configured")

        client = await self._get_client()
        nonce = str(int(time.time() * 1000))
        data = {"nonce": nonce}
        uri_path = "/0/private/Balance"
        signature = _sign_request(uri_path, data, settings.kraken_api_secret)

        resp = await client.post(
            uri_path,
            data=data,
            headers={
                "API-Key": settings.kraken_api_key,
                "API-Sign": signature,
            },
        )
        resp.raise_for_status()
        result = resp.json()
        if result.get("error"):
            raise RuntimeError(f"Kraken API error: {result['error']}")

        return {k: float(v) for k, v in result.get("result", {}).items()}

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class KrakenExecutionAdapter:
    """Kraken REST API adapter for order execution."""

    def __init__(self, dry_run: bool = False, paper: bool = True) -> None:
        self.dry_run = dry_run
        self.paper = paper
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=KRAKEN_API_URL,
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    async def _private_request(self, endpoint: str, data: dict) -> dict:
        """Make an authenticated API request with retries."""
        settings = get_settings()
        if not settings.kraken_api_key:
            raise RuntimeError("Kraken API key not configured")

        client = await self._get_client()
        last_error = None
        uri_path = f"/0/private/{endpoint}"

        for attempt in range(MAX_RETRIES):
            try:
                nonce = str(int(time.time() * 1000))
                req_data = {**data, "nonce": nonce}
                signature = _sign_request(uri_path, req_data, settings.kraken_api_secret)

                resp = await client.post(
                    uri_path,
                    data=req_data,
                    headers={
                        "API-Key": settings.kraken_api_key,
                        "API-Sign": signature,
                    },
                )
                resp.raise_for_status()
                result = resp.json()
                if result.get("error"):
                    raise RuntimeError(f"Kraken API error: {result['error']}")
                return result.get("result", {})
            except (httpx.HTTPError, RuntimeError) as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("kraken_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Kraken API failed after {MAX_RETRIES} retries: {last_error}")

    async def execute(self, intent: TradeIntent) -> ExecutionReceipt:
        pair = _get_kraken_pair(intent.asset)
        order_type = "limit"
        side = "buy" if intent.direction == Direction.LONG else "sell"

        log.info(
            "kraken_execute",
            asset=intent.asset,
            direction=intent.direction,
            price=intent.entry_price,
            size=intent.size,
            paper=self.paper,
            dry_run=self.dry_run,
        )

        if self.dry_run:
            log.info("kraken_dry_run", method="execute", intent_id=intent.id)
            from execution.mock_executor import MockExecutionAdapter
            return await MockExecutionAdapter().execute(intent)

        order_data = {
            "pair": pair,
            "type": side,
            "ordertype": order_type,
            "price": str(intent.entry_price),
            "volume": str(intent.size),
        }

        if self.paper:
            order_data["validate"] = "true"  # Kraken validate-only mode

        result = await self._private_request("AddOrder", order_data)

        if self.paper:
            # In paper/validate mode, Kraken returns description but no real order
            return ExecutionReceipt(
                id=f"exec-{uuid.uuid4().hex[:12]}",
                trade_intent_id=intent.id,
                order_id=f"PAPER-{uuid.uuid4().hex[:8].upper()}",
                fill_price=intent.entry_price,
                fill_size=intent.size,
                status=ExecutionStatus.FILLED,
                fees=round(intent.entry_price * intent.size * 0.0026, 4),  # Kraken taker fee
                raw_response={"paper": True, "kraken_descr": result.get("descr", {})},
            )

        # Live order
        txid = result.get("txid", [""])[0]
        return ExecutionReceipt(
            id=f"exec-{uuid.uuid4().hex[:12]}",
            trade_intent_id=intent.id,
            order_id=txid,
            fill_price=intent.entry_price,
            fill_size=intent.size,
            status=ExecutionStatus.PENDING,
            fees=0.0,
            raw_response=result,
        )

    async def cancel_order(self, order_id: str) -> bool:
        if self.dry_run:
            log.info("kraken_dry_run", method="cancel_order", order_id=order_id)
            return True

        try:
            await self._private_request("CancelOrder", {"txid": order_id})
            log.info("kraken_cancel_success", order_id=order_id)
            return True
        except RuntimeError:
            log.error("kraken_cancel_failed", order_id=order_id)
            return False

    async def get_order_status(self, order_id: str) -> OrderStatus:
        if self.dry_run:
            log.info("kraken_dry_run", method="get_order_status", order_id=order_id)
            return OrderStatus(order_id=order_id, status="closed", filled_size=0.0)

        result = await self._private_request("QueryOrders", {"txid": order_id})
        order_info = result.get(order_id, {})

        return OrderStatus(
            order_id=order_id,
            status=order_info.get("status", "unknown"),
            filled_size=float(order_info.get("vol_exec", 0)),
            remaining_size=float(order_info.get("vol", 0)) - float(order_info.get("vol_exec", 0)),
            average_price=float(order_info.get("price", 0)),
            fees=float(order_info.get("fee", 0)),
        )

    async def get_open_positions(self, asset: str = "BTC") -> list[Position]:
        if self.dry_run:
            log.info("kraken_dry_run", method="get_open_positions", asset=asset)
            return []

        result = await self._private_request("OpenPositions", {})
        positions = []
        for pos_id, pos_data in result.items():
            pair = pos_data.get("pair", "")
            if asset.upper() not in pair.upper():
                continue
            direction = Direction.LONG if pos_data.get("type") == "buy" else Direction.SHORT
            positions.append(
                Position(
                    asset=asset,
                    direction=direction,
                    size=float(pos_data.get("vol", 0)),
                    entry_price=float(pos_data.get("cost", 0)) / max(float(pos_data.get("vol", 1)), 1e-9),
                    current_price=float(pos_data.get("value", 0)) / max(float(pos_data.get("vol", 1)), 1e-9),
                    unrealized_pnl=float(pos_data.get("net", 0)),
                )
            )
        return positions

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
