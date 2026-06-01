"""
Binance Futures Testnet API client.

Handles:
  - HMAC-SHA256 request signing
  - Authenticated and public REST calls
  - Structured logging of every request / response / error
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceFuturesClient:
    """
    Thin wrapper around the Binance USDT-M Futures Testnet REST API.

    Args:
        api_key: Your testnet API key.
        api_secret: Your testnet API secret.
        base_url: Override the base URL (defaults to testnet).
        timeout: HTTP request timeout in seconds.
    """

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 10,
    ) -> None:
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.debug("BinanceFuturesClient initialised (base_url=%s)", self.base_url)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append a HMAC-SHA256 signature to *params* in-place and return it."""
        query = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _get(self, path: str, params: dict | None = None, signed: bool = False) -> Any:
        """Perform a signed or unsigned GET request."""
        params = params or {}
        if signed:
            params["timestamp"] = int(time.time() * 1000)
            params = self._sign(params)
        url = f"{self.base_url}{path}"
        logger.debug("GET %s | params=%s", url, {k: v for k, v in params.items() if k != "signature"})
        try:
            response = self._session.get(url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on GET %s: %s", url, exc)
            raise
        return self._handle_response(response)

    def _post(self, path: str, params: dict) -> Any:
        """Perform a signed POST request (used for order placement)."""
        params["timestamp"] = int(time.time() * 1000)
        params = self._sign(params)
        url = f"{self.base_url}{path}"
        logger.debug(
            "POST %s | body=%s",
            url,
            {k: v for k, v in params.items() if k != "signature"},
        )
        try:
            response = self._session.post(url, data=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error on POST %s: %s", url, exc)
            raise
        return self._handle_response(response)

    @staticmethod
    def _handle_response(response: requests.Response) -> Any:
        """Parse response JSON; raise BinanceClientError on API errors."""
        logger.debug("Response [%s]: %s", response.status_code, response.text[:500])
        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return response.text

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceClientError(code=data["code"], message=data.get("msg", "Unknown error"))

        response.raise_for_status()
        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return the Binance server time as a Unix timestamp (ms)."""
        data = self._get("/fapi/v1/time")
        return data["serverTime"]

    def get_exchange_info(self, symbol: str | None = None) -> dict:
        """Return exchange info, optionally filtered to one symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._get("/fapi/v1/exchangeInfo", params=params)

    def get_account_info(self) -> dict:
        """Return authenticated account details (balances, positions)."""
        return self._get("/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a futures order on the testnet.

        Args:
            symbol: Trading pair, e.g. "BTCUSDT".
            side: "BUY" or "SELL".
            order_type: "MARKET", "LIMIT", or "STOP_MARKET".
            quantity: Contract quantity.
            price: Limit price (required for LIMIT orders).
            stop_price: Trigger price (required for STOP_MARKET orders).
            time_in_force: "GTC", "IOC", or "FOK" (LIMIT orders only).

        Returns:
            Raw API response dict.
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        logger.info(
            "Placing order → symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
            symbol,
            side,
            order_type,
            quantity,
            price,
            stop_price,
        )
        response = self._post("/fapi/v1/order", params)
        logger.info("Order placed successfully → orderId=%s status=%s", response.get("orderId"), response.get("status"))
        return response

    def get_open_orders(self, symbol: str | None = None) -> list[dict]:
        """Return all open orders, optionally filtered by symbol."""
        params = {}
        if symbol:
            params["symbol"] = symbol.upper()
        return self._get("/fapi/v1/openOrders", params=params, signed=True)

    def cancel_order(self, symbol: str, order_id: int) -> dict:
        """Cancel an existing order by orderId."""
        params = {"symbol": symbol.upper(), "orderId": order_id}
        params["timestamp"] = int(time.time() * 1000)
        params = self._sign(params)
        url = f"{self.base_url}/fapi/v1/order"
        logger.info("Cancelling order → symbol=%s orderId=%s", symbol, order_id)
        try:
            response = self._session.delete(url, params=params, timeout=self.timeout)
        except requests.exceptions.RequestException as exc:
            logger.error("Network error cancelling order: %s", exc)
            raise
        return self._handle_response(response)
