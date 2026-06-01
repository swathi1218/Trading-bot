"""
Input validation for the Binance Futures Trading Bot.
All validation raises ValueError with clear, user-friendly messages.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}

# Binance minimum notional per symbol (USDT-M) — simplified reference values.
# In production you would fetch these from the exchange's exchangeInfo endpoint.
MIN_QUANTITY = 0.001   # BTC equivalent; for other coins this differs
MAX_QUANTITY = 1_000_000


def validate_symbol(symbol: str) -> str:
    """Return the symbol uppercased, or raise ValueError if clearly invalid."""
    symbol = symbol.strip().upper()
    if not symbol.isalnum():
        raise ValueError(f"Symbol '{symbol}' is invalid. Use alphanumeric characters only (e.g. BTCUSDT).")
    if len(symbol) < 5:
        raise ValueError(f"Symbol '{symbol}' looks too short. Example: BTCUSDT.")
    return symbol


def validate_side(side: str) -> str:
    """Return side uppercased, or raise ValueError if not BUY/SELL."""
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'.")
    return side


def validate_order_type(order_type: str) -> str:
    """Return order type uppercased, or raise ValueError if unsupported."""
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'."
        )
    return order_type


def validate_quantity(quantity: float | str) -> float:
    """Return quantity as float, or raise ValueError for non-positive values."""
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number, got '{quantity}'.")
    if qty <= 0:
        raise ValueError(f"Quantity must be positive, got {qty}.")
    if qty > MAX_QUANTITY:
        raise ValueError(f"Quantity {qty} exceeds maximum allowed ({MAX_QUANTITY}).")
    return qty


def validate_price(price: float | str | None, order_type: str) -> float | None:
    """
    Return price as float for LIMIT orders, or None for MARKET orders.
    Raises ValueError when price is missing for a LIMIT order.
    """
    if order_type == "MARKET":
        return None  # price is irrelevant for MARKET orders

    if price is None:
        raise ValueError("Price is required for LIMIT and STOP_MARKET orders.")

    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price must be a number, got '{price}'.")

    if p <= 0:
        raise ValueError(f"Price must be positive, got {p}.")

    return p


def validate_stop_price(stop_price: float | str | None, order_type: str) -> float | None:
    """Return stop price for STOP_MARKET orders; None otherwise."""
    if order_type != "STOP_MARKET":
        return None

    if stop_price is None:
        raise ValueError("Stop price (--stop-price) is required for STOP_MARKET orders.")

    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"Stop price must be a number, got '{stop_price}'.")

    if sp <= 0:
        raise ValueError(f"Stop price must be positive, got {sp}.")

    return sp


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float | str,
    price: float | str | None = None,
    stop_price: float | str | None = None,
) -> dict:
    """
    Run all validators and return a clean dict ready for order placement.

    Returns:
        {
            "symbol": str,
            "side": str,
            "order_type": str,
            "quantity": float,
            "price": float | None,
            "stop_price": float | None,
        }
    """
    sym = validate_symbol(symbol)
    s = validate_side(side)
    ot = validate_order_type(order_type)
    qty = validate_quantity(quantity)
    p = validate_price(price, ot)
    sp = validate_stop_price(stop_price, ot)

    return {
        "symbol": sym,
        "side": s,
        "order_type": ot,
        "quantity": qty,
        "price": p,
        "stop_price": sp,
    }
