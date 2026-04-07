from __future__ import annotations

import hashlib
import hmac
import time
import uuid
from datetime import datetime, timezone

import httpx

from config import get_settings
from logging_config import get_logger
from schemas.enums import Direction, ExecutionStatus
from schemas.market import Candle, OrderStatus, Position, TickerData
from schemas.trade import ExecutionReceipt, TradeIntent

log = get_logger("binance")

# Base URLs
SPOT_BASE_URL = "https://api.binance.com"
FUTURES_BASE_URL = "https://fapi.binance.com"
SPOT_TESTNET_URL = "https://testnet.binance.vision"
FUTURES_TESTNET_URL = "https://testnet.binancefuture.com"

MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 1.0  # seconds

# Default taker fee rates
SPOT_TAKER_FEE = 0.001  # 0.10%
FUTURES_TAKER_FEE = 0.0004  # 0.04%


def _get_base_url(trading_mode: str, paper: bool) -> str:
    if trading_mode == "futures":
        return FUTURES_TESTNET_URL if paper else FUTURES_BASE_URL
    return SPOT_TESTNET_URL if paper else SPOT_BASE_URL


def _get_symbol(asset: str, quote: str) -> str:
    return f"{asset.upper()}{quote.upper()}"


def _sign_params(params: dict, secret: str) -> str:
    """Generate Binance HMAC-SHA256 signature for query string."""
    from urllib.parse import urlencode

    query_string = urlencode(params)
    return hmac.new(secret.encode(), query_string.encode(), hashlib.sha256).hexdigest()


def _resolve_api_credentials() -> tuple[str, str]:
    """Resolve API key/secret from generic or legacy Kraken fields."""
    settings = get_settings()
    key = settings.exchange_api_key or settings.kraken_api_key
    secret = settings.exchange_api_secret or settings.kraken_api_secret
    return key, secret


def _resolve_quote_currency() -> str:
    settings = get_settings()
    if settings.exchange_quote_currency:
        return settings.exchange_quote_currency
    return "USDT"


class BinanceMarketDataAdapter:
    """Binance REST API adapter for market data (spot and futures)."""

    def __init__(self, dry_run: bool = False, trading_mode: str = "spot", paper: bool = False) -> None:
        self.dry_run = dry_run
        self.trading_mode = trading_mode
        self.paper = paper
        self._base_url = _get_base_url(trading_mode, paper)
        self._quote = _resolve_quote_currency()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    async def _public_request(self, endpoint: str, params: dict | None = None) -> dict | list:
        """Make a public API request with retries."""
        client = await self._get_client()
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                resp = await client.get(endpoint, params=params or {})
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPError as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("binance_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Binance API failed after {MAX_RETRIES} retries: {last_error}")

    async def _signed_request(self, method: str, endpoint: str, params: dict | None = None) -> dict | list:
        """Make an authenticated API request with retries."""
        api_key, api_secret = _resolve_api_credentials()
        if not api_key:
            raise RuntimeError("Binance API key not configured")

        client = await self._get_client()
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                req_params = {**(params or {}), "timestamp": int(time.time() * 1000)}
                req_params["signature"] = _sign_params(req_params, api_secret)
                headers = {"X-MBX-APIKEY": api_key}

                if method == "GET":
                    resp = await client.get(endpoint, params=req_params, headers=headers)
                else:
                    resp = await client.post(endpoint, params=req_params, headers=headers)
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPError as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("binance_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Binance API failed after {MAX_RETRIES} retries: {last_error}")

    async def get_ticker(self, asset: str = "BTC") -> TickerData:
        if self.dry_run:
            log.info("binance_dry_run", method="get_ticker", asset=asset)
            from execution.mock_executor import MockMarketDataAdapter
            return await MockMarketDataAdapter().get_ticker(asset)

        symbol = _get_symbol(asset, self._quote)

        if self.trading_mode == "futures":
            endpoint = "/fapi/v1/ticker/24hr"
        else:
            endpoint = "/api/v3/ticker/24hr"

        data = await self._public_request(endpoint, {"symbol": symbol})

        bid = float(data.get("bidPrice", 0))
        ask = float(data.get("askPrice", 0))
        last = float(data.get("lastPrice", 0))
        volume = float(data.get("volume", 0))

        log.info("binance_ticker", asset=asset, bid=bid, ask=ask, last=last, mode=self.trading_mode)
        return TickerData(asset=asset, bid=bid, ask=ask, last=last, volume_24h=volume)

    async def get_ohlc(
        self, asset: str = "BTC", interval: int = 60, count: int = 100
    ) -> list[Candle]:
        if self.dry_run:
            log.info("binance_dry_run", method="get_ohlc", asset=asset)
            from execution.mock_executor import MockMarketDataAdapter
            return await MockMarketDataAdapter().get_ohlc(asset, interval, count)

        symbol = _get_symbol(asset, self._quote)

        # Map interval (minutes) to Binance kline interval strings
        interval_map = {1: "1m", 5: "5m", 15: "15m", 30: "30m", 60: "1h", 240: "4h", 1440: "1d"}
        binance_interval = interval_map.get(interval, f"{interval}m")

        if self.trading_mode == "futures":
            endpoint = "/fapi/v1/klines"
        else:
            endpoint = "/api/v3/klines"

        data = await self._public_request(endpoint, {
            "symbol": symbol,
            "interval": binance_interval,
            "limit": count,
        })

        candles = []
        for row in data:
            candles.append(
                Candle(
                    timestamp=datetime.fromtimestamp(row[0] / 1000, tz=timezone.utc),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
            )
        return candles

    async def get_account_balance(self) -> dict[str, float]:
        if self.dry_run:
            log.info("binance_dry_run", method="get_account_balance")
            return {"USDT": 100_000.0, "BTC": 0.0}

        if self.trading_mode == "futures":
            data = await self._signed_request("GET", "/fapi/v2/balance")
            return {item["asset"]: float(item["balance"]) for item in data if float(item["balance"]) > 0}
        else:
            data = await self._signed_request("GET", "/api/v3/account")
            return {
                b["asset"]: float(b["free"]) + float(b["locked"])
                for b in data.get("balances", [])
                if float(b["free"]) + float(b["locked"]) > 0
            }

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class BinanceExecutionAdapter:
    """Binance REST API adapter for order execution (spot and futures)."""

    def __init__(self, dry_run: bool = False, paper: bool = True, trading_mode: str = "spot") -> None:
        self.dry_run = dry_run
        self.paper = paper
        self.trading_mode = trading_mode
        self._base_url = _get_base_url(trading_mode, paper)
        self._quote = _resolve_quote_currency()
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(30.0),
            )
        return self._client

    async def _signed_request(self, method: str, endpoint: str, params: dict | None = None) -> dict | list:
        """Make an authenticated API request with retries."""
        api_key, api_secret = _resolve_api_credentials()
        if not api_key:
            raise RuntimeError("Binance API key not configured")

        client = await self._get_client()
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                req_params = {**(params or {}), "timestamp": int(time.time() * 1000)}
                req_params["signature"] = _sign_params(req_params, api_secret)
                headers = {"X-MBX-APIKEY": api_key}

                if method == "GET":
                    resp = await client.get(endpoint, params=req_params, headers=headers)
                else:
                    resp = await client.post(endpoint, params=req_params, headers=headers)
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPError as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("binance_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Binance API failed after {MAX_RETRIES} retries: {last_error}")

    async def execute(self, intent: TradeIntent) -> ExecutionReceipt:
        symbol = _get_symbol(intent.asset, self._quote)
        side = "BUY" if intent.direction == Direction.LONG else "SELL"

        log.info(
            "binance_execute",
            asset=intent.asset,
            direction=intent.direction,
            price=intent.entry_price,
            size=intent.size,
            paper=self.paper,
            dry_run=self.dry_run,
            mode=self.trading_mode,
        )

        if self.dry_run:
            log.info("binance_dry_run", method="execute", intent_id=intent.id)
            from execution.mock_executor import MockExecutionAdapter
            return await MockExecutionAdapter().execute(intent)

        if self.trading_mode == "futures":
            endpoint = "/fapi/v1/order"
        else:
            endpoint = "/api/v3/order"

        order_params: dict = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "timeInForce": "GTC",
            "price": str(intent.entry_price),
            "quantity": str(intent.size),
        }

        result = await self._signed_request("POST", endpoint, order_params)

        order_id = str(result.get("orderId", ""))
        status_str = result.get("status", "NEW")
        exec_status = ExecutionStatus.FILLED if status_str == "FILLED" else ExecutionStatus.PENDING

        fill_price = float(result.get("avgPrice", 0) or result.get("price", intent.entry_price))
        fill_size = float(result.get("executedQty", 0) or intent.size)

        fee_rate = FUTURES_TAKER_FEE if self.trading_mode == "futures" else SPOT_TAKER_FEE
        fees = round(fill_price * fill_size * fee_rate, 4)

        return ExecutionReceipt(
            id=f"exec-{uuid.uuid4().hex[:12]}",
            trade_intent_id=intent.id,
            order_id=order_id,
            fill_price=fill_price,
            fill_size=fill_size,
            status=exec_status,
            fees=fees,
            raw_response=result if isinstance(result, dict) else {"data": result},
        )

    async def cancel_order(self, order_id: str) -> bool:
        if self.dry_run:
            log.info("binance_dry_run", method="cancel_order", order_id=order_id)
            return True

        try:
            if self.trading_mode == "futures":
                endpoint = "/fapi/v1/order"
            else:
                endpoint = "/api/v3/order"

            # Binance cancel requires symbol; we store it as part of workflow context.
            # For now cancel by orderId across known symbols.
            await self._signed_request("DELETE", endpoint, {"orderId": order_id})
            log.info("binance_cancel_success", order_id=order_id)
            return True
        except RuntimeError:
            log.error("binance_cancel_failed", order_id=order_id)
            return False

    async def _cancel_request(self, endpoint: str, params: dict) -> dict | list:
        """Make an authenticated DELETE request with retries."""
        api_key, api_secret = _resolve_api_credentials()
        if not api_key:
            raise RuntimeError("Binance API key not configured")

        client = await self._get_client()
        last_error = None

        for attempt in range(MAX_RETRIES):
            try:
                req_params = {**params, "timestamp": int(time.time() * 1000)}
                req_params["signature"] = _sign_params(req_params, api_secret)
                headers = {"X-MBX-APIKEY": api_key}
                resp = await client.delete(endpoint, params=req_params, headers=headers)
                resp.raise_for_status()
                return resp.json()
            except httpx.HTTPError as e:
                last_error = e
                if attempt < MAX_RETRIES - 1:
                    wait = RETRY_BACKOFF_BASE * (2**attempt)
                    log.warning("binance_retry", endpoint=endpoint, attempt=attempt + 1, wait=wait)
                    import asyncio
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Binance API failed after {MAX_RETRIES} retries: {last_error}")

    async def get_order_status(self, order_id: str) -> OrderStatus:
        if self.dry_run:
            log.info("binance_dry_run", method="get_order_status", order_id=order_id)
            return OrderStatus(order_id=order_id, status="closed", filled_size=0.0)

        if self.trading_mode == "futures":
            endpoint = "/fapi/v1/order"
        else:
            endpoint = "/api/v3/order"

        result = await self._signed_request("GET", endpoint, {"orderId": order_id})

        binance_status = result.get("status", "UNKNOWN")
        # Map Binance statuses to our internal format
        status_map = {
            "NEW": "open",
            "PARTIALLY_FILLED": "open",
            "FILLED": "closed",
            "CANCELED": "canceled",
            "EXPIRED": "expired",
            "REJECTED": "canceled",
        }
        status = status_map.get(binance_status, "unknown")

        return OrderStatus(
            order_id=order_id,
            status=status,
            filled_size=float(result.get("executedQty", 0)),
            remaining_size=float(result.get("origQty", 0)) - float(result.get("executedQty", 0)),
            average_price=float(result.get("avgPrice", 0) or result.get("price", 0)),
            fees=0.0,  # Binance doesn't return fees in order query; would need /myTrades
        )

    async def get_open_positions(self, asset: str = "BTC") -> list[Position]:
        if self.dry_run:
            log.info("binance_dry_run", method="get_open_positions", asset=asset)
            return []

        if self.trading_mode == "futures":
            data = await self._signed_request("GET", "/fapi/v2/positionRisk")
            positions = []
            for pos in data:
                if asset.upper() not in pos.get("symbol", "").upper():
                    continue
                size = abs(float(pos.get("positionAmt", 0)))
                if size == 0:
                    continue
                direction = Direction.LONG if float(pos.get("positionAmt", 0)) > 0 else Direction.SHORT
                positions.append(
                    Position(
                        asset=asset,
                        direction=direction,
                        size=size,
                        entry_price=float(pos.get("entryPrice", 0)),
                        current_price=float(pos.get("markPrice", 0)),
                        unrealized_pnl=float(pos.get("unRealizedProfit", 0)),
                        liquidation_price=float(pos.get("liquidationPrice", 0)) or None,
                    )
                )
            return positions
        else:
            # Spot doesn't have a native "positions" concept — return empty
            return []

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()
