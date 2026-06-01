#!/usr/bin/env python3
"""
CLI entry point for the Binance Futures Testnet Trading Bot.

Usage examples:
  # Market buy
  python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit sell
  python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 100000

  # Stop-Market buy (bonus order type)
  python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 95000

  # List open orders
  python cli.py open-orders --symbol BTCUSDT

  # Cancel an order
  python cli.py cancel-order --symbol BTCUSDT --order-id 123456789

  # Account info
  python cli.py account
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceFuturesClient, BinanceClientError
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import validate_symbol

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
load_dotenv()

API_KEY = os.getenv("BINANCE_API_KEY", "")
API_SECRET = os.getenv("BINANCE_API_SECRET", "")
BASE_URL = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
LOG_DIR = os.getenv("LOG_DIR", "logs")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")


# ---------------------------------------------------------------------------
# Sub-command handlers
# ---------------------------------------------------------------------------

def cmd_place_order(args: argparse.Namespace, client: BinanceFuturesClient, logger) -> None:
    """Handle the place-order sub-command."""
    try:
        place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n❌  Validation error: {exc}\n")
        sys.exit(1)
    except BinanceClientError as exc:
        logger.error("Binance API error: %s", exc)
        print(f"\n❌  Binance API error [{exc.code}]: {exc.message}\n")
        sys.exit(1)
    except Exception as exc:
        logger.error("Unexpected error: %s", exc, exc_info=True)
        print(f"\n❌  Unexpected error: {exc}\n")
        sys.exit(1)


def cmd_open_orders(args: argparse.Namespace, client: BinanceFuturesClient, logger) -> None:
    """Handle the open-orders sub-command."""
    symbol = args.symbol.upper() if args.symbol else None
    try:
        orders = client.get_open_orders(symbol=symbol)
        if not orders:
            print("\nNo open orders found.\n")
        else:
            print(f"\nOpen orders ({len(orders)}):\n")
            for o in orders:
                print(
                    f"  [{o.get('orderId')}] {o.get('symbol')} "
                    f"{o.get('side')} {o.get('type')} "
                    f"qty={o.get('origQty')} price={o.get('price')} "
                    f"status={o.get('status')}"
                )
            print()
        logger.info("Fetched %d open order(s) for symbol=%s", len(orders), symbol)
    except BinanceClientError as exc:
        logger.error("Failed to fetch open orders: %s", exc)
        print(f"\n❌  API error [{exc.code}]: {exc.message}\n")
        sys.exit(1)


def cmd_cancel_order(args: argparse.Namespace, client: BinanceFuturesClient, logger) -> None:
    """Handle the cancel-order sub-command."""
    try:
        sym = validate_symbol(args.symbol)
        result = client.cancel_order(symbol=sym, order_id=args.order_id)
        print(f"\n✅  Order {result.get('orderId')} cancelled. Status: {result.get('status')}\n")
        logger.info("Cancelled order %s for %s", args.order_id, sym)
    except (ValueError, BinanceClientError) as exc:
        logger.error("Failed to cancel order: %s", exc)
        print(f"\n❌  Error: {exc}\n")
        sys.exit(1)


def cmd_account(args: argparse.Namespace, client: BinanceFuturesClient, logger) -> None:
    """Handle the account sub-command — print balance and positions."""
    try:
        info = client.get_account_info()
        print("\n── Account Balances ──")
        for asset in info.get("assets", []):
            if float(asset.get("walletBalance", 0)) > 0:
                print(
                    f"  {asset['asset']}: wallet={asset['walletBalance']} "
                    f"unrealised PnL={asset['unrealizedProfit']}"
                )
        print("\n── Open Positions ──")
        positions = [p for p in info.get("positions", []) if float(p.get("positionAmt", 0)) != 0]
        if positions:
            for p in positions:
                print(
                    f"  {p['symbol']} amt={p['positionAmt']} "
                    f"entry={p['entryPrice']} "
                    f"unrealised PnL={p['unrealizedProfit']}"
                )
        else:
            print("  No open positions.")
        print()
        logger.info("Fetched account info successfully.")
    except BinanceClientError as exc:
        logger.error("Failed to fetch account info: %s", exc)
        print(f"\n❌  API error [{exc.code}]: {exc.message}\n")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── place-order ──────────────────────────────────────────────────────────
    po = subparsers.add_parser("place-order", help="Place a new futures order.")
    po.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    po.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side",
    )
    po.add_argument(
        "--type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        dest="type",
        help="Order type",
    )
    po.add_argument("--quantity", required=True, type=float, help="Order quantity (contracts)")
    po.add_argument("--price", type=float, default=None, help="Limit price (required for LIMIT)")
    po.add_argument("--stop-price", type=float, default=None, dest="stop_price",
                    help="Stop trigger price (required for STOP_MARKET)")

    # ── open-orders ──────────────────────────────────────────────────────────
    oo = subparsers.add_parser("open-orders", help="List all open orders.")
    oo.add_argument("--symbol", default=None, help="Filter by symbol (optional)")

    # ── cancel-order ─────────────────────────────────────────────────────────
    co = subparsers.add_parser("cancel-order", help="Cancel an existing order.")
    co.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    co.add_argument("--order-id", required=True, type=int, dest="order_id", help="Order ID to cancel")

    # ── account ──────────────────────────────────────────────────────────────
    subparsers.add_parser("account", help="Show account balances and positions.")

    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    logger = setup_logging(log_dir=LOG_DIR, log_level=LOG_LEVEL)

    # Credential check
    if not API_KEY or not API_SECRET:
        print("\n❌  Missing API credentials.")
        print("    Set BINANCE_API_KEY and BINANCE_API_SECRET in your .env file or environment.\n")
        sys.exit(1)

    client = BinanceFuturesClient(api_key=API_KEY, api_secret=API_SECRET, base_url=BASE_URL)

    logger.info("Command received: %s", args.command)

    dispatch = {
        "place-order": cmd_place_order,
        "open-orders": cmd_open_orders,
        "cancel-order": cmd_cancel_order,
        "account": cmd_account,
    }

    dispatch[args.command](args, client, logger)


if __name__ == "__main__":
    main()
