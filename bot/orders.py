"""
Order placement and response formatting logic.

This layer sits between the CLI and the raw API client.
It validates inputs, calls the client, and formats the response for display.
"""

from __future__ import annotations

import logging
from typing import Any

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.validators import validate_all

logger = logging.getLogger("trading_bot.orders")


# ---------------------------------------------------------------------------
# Response formatter
# ---------------------------------------------------------------------------

def format_order_response(response: dict[str, Any]) -> str:
    """
    Build a human-readable summary string from a Binance order response.

    Fields shown: orderId, symbol, side, type, status,
                  origQty, executedQty, avgPrice, price, updateTime.
    """
    lines = [
        "",
        "╔══════════════════════════════════════════╗",
        "║           ORDER RESPONSE DETAILS          ║",
        "╚══════════════════════════════════════════╝",
        f"  Order ID      : {response.get('orderId', 'N/A')}",
        f"  Symbol        : {response.get('symbol', 'N/A')}",
        f"  Side          : {response.get('side', 'N/A')}",
        f"  Type          : {response.get('type', 'N/A')}",
        f"  Status        : {response.get('status', 'N/A')}",
        f"  Orig Qty      : {response.get('origQty', 'N/A')}",
        f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
        f"  Avg Price     : {response.get('avgPrice', 'N/A')}",
        f"  Limit Price   : {response.get('price', 'N/A')}",
        f"  Time in Force : {response.get('timeInForce', 'N/A')}",
        f"  Update Time   : {response.get('updateTime', 'N/A')}",
        "──────────────────────────────────────────",
    ]
    return "\n".join(lines)


def format_request_summary(params: dict) -> str:
    """Return a formatted summary of what is about to be sent."""
    lines = [
        "",
        "┌──────────────────────────────────────────┐",
        "│           ORDER REQUEST SUMMARY           │",
        "└──────────────────────────────────────────┘",
        f"  Symbol     : {params['symbol']}",
        f"  Side       : {params['side']}",
        f"  Order Type : {params['order_type']}",
        f"  Quantity   : {params['quantity']}",
    ]
    if params.get("price"):
        lines.append(f"  Limit Price: {params['price']}")
    if params.get("stop_price"):
        lines.append(f"  Stop Price : {params['stop_price']}")
    lines.append("──────────────────────────────────────────")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    stop_price: float | str | None = None,
) -> dict[str, Any]:
    """
    Validate inputs, place the order, log the full cycle, and return the response.

    Args:
        client: An authenticated BinanceFuturesClient instance.
        symbol: Trading pair symbol (e.g. "BTCUSDT").
        side: "BUY" or "SELL".
        order_type: "MARKET", "LIMIT", or "STOP_MARKET".
        quantity: Number of contracts.
        price: Limit price (LIMIT orders).
        stop_price: Trigger price (STOP_MARKET orders).

    Returns:
        Raw Binance API response dict.

    Raises:
        ValueError: On invalid inputs.
        BinanceClientError: On API-level errors.
        requests.exceptions.RequestException: On network failures.
    """
    # --- 1. Validate ---
    logger.debug(
        "Validating inputs: symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )
    params = validate_all(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        stop_price=stop_price,
    )
    logger.info("Validation passed: %s", params)

    # --- 2. Print request summary ---
    print(format_request_summary(params))

    # --- 3. Place order ---
    try:
        response = client.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )
    except BinanceClientError as exc:
        logger.error("API error placing order: code=%s msg=%s", exc.code, exc.message)
        raise
    except Exception as exc:
        logger.error("Unexpected error placing order: %s", exc)
        raise

    # --- 4. Log and print response ---
    logger.info("Order response: %s", response)
    print(format_order_response(response))
    print("\n✅  Order placed successfully!\n")

    return response
