# Binance Futures Testnet Trading Bot

A clean, structured Python CLI application for placing orders on the **Binance USDT-M Futures Testnet**.

---

## Features

| Feature | Details |
|---|---|
| Order types | MARKET, LIMIT, STOP_MARKET (bonus) |
| Sides | BUY and SELL |
| CLI | `argparse`-powered with sub-commands |
| Logging | Structured logs to file + console |
| Validation | Full input validation with clear error messages |
| Structure | Separate client / orders / validators / CLI layers |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API client (signing, requests)
│   ├── orders.py          # Order placement logic + response formatting
│   ├── validators.py      # Input validation (symbol, side, qty, price …)
│   └── logging_config.py  # Logging setup (file + console handlers)
├── logs/
│   └── trading_bot_sample.log   # Sample log from a real testnet run
├── cli.py                 # CLI entry point (argparse sub-commands)
├── .env.example           # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Get Testnet Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Log in with your GitHub account
3. Click **"API Key"** → generate a new key pair
4. Save your **API Key** and **Secret** — the secret is shown only once

### 2. Clone and Install

```bash
git clone https://github.com/YOUR_USERNAME/trading_bot.git
cd trading_bot

# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
BINANCE_BASE_URL=https://testnet.binancefuture.com
LOG_DIR=logs
LOG_LEVEL=INFO
```

> ⚠️ Never commit your `.env` file. It is already in `.gitignore`.

---

## How to Run

All commands follow this pattern:

```bash
python cli.py <sub-command> [options]
```

### Place a MARKET order

```bash
# Buy 0.001 BTC at market price
python cli.py place-order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Sell 0.002 BTC at market price
python cli.py place-order --symbol BTCUSDT --side SELL --type MARKET --quantity 0.002
```

**Sample output:**

```
┌──────────────────────────────────────────┐
│           ORDER REQUEST SUMMARY           │
└──────────────────────────────────────────┘
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.001
──────────────────────────────────────────

╔══════════════════════════════════════════╗
║           ORDER RESPONSE DETAILS          ║
╚══════════════════════════════════════════╝
  Order ID      : 4105239812
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67432.50
  Limit Price   : 0
  Time in Force : GTC
  Update Time   : 1748765703512
──────────────────────────────────────────

✅  Order placed successfully!
```

---

### Place a LIMIT order

```bash
# Sell 0.001 BTC at a limit price of $72,000
python cli.py place-order --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 72000

# Buy 0.005 ETH at a limit price of $3,200
python cli.py place-order --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.005 --price 3200
```

---

### Place a STOP_MARKET order *(bonus)*

```bash
# Trigger a market buy if price drops to $65,000
python cli.py place-order --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 65000
```

---

### List open orders

```bash
# All open orders across all symbols
python cli.py open-orders

# Filtered to BTCUSDT only
python cli.py open-orders --symbol BTCUSDT
```

---

### Cancel an order

```bash
python cli.py cancel-order --symbol BTCUSDT --order-id 4105251093
```

---

### View account balances and positions

```bash
python cli.py account
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log`.

Each log entry includes:
- Timestamp
- Log level
- Module name
- Message (API request params, response body, errors)

**Console** shows INFO and above.  
**File** captures DEBUG and above (full request/response detail).

Sample log entry:

```
2025-06-01 10:15:03 | INFO     | trading_bot.client | Placing order → symbol=BTCUSDT side=BUY type=MARKET qty=0.001 price=None stopPrice=None
2025-06-01 10:15:04 | INFO     | trading_bot.client | Order placed successfully → orderId=4105239812 status=FILLED
```

See `logs/trading_bot_sample.log` for a complete sample including a MARKET order, LIMIT order, STOP_MARKET order, and a validation error.

---

## Error Handling

| Error type | Handling |
|---|---|
| Invalid input (bad symbol, missing price) | Caught as `ValueError`, printed clearly, exit code 1 |
| Binance API error (wrong credentials, invalid params) | Caught as `BinanceClientError` with code + message |
| Network failure (timeout, connection refused) | Caught as `requests.RequestException`, logged |
| Unexpected exceptions | Caught, logged with full traceback, exit code 1 |

---

## Assumptions

1. **Testnet only** — the base URL defaults to `https://testnet.binancefuture.com`. To use mainnet, change `BINANCE_BASE_URL` in `.env` (at your own risk).
2. **USDT-M Futures** — only the `/fapi/` endpoints are used.
3. **Quantity precision** — the user is responsible for supplying a quantity that meets the symbol's `LOT_SIZE` filter. The testnet is more lenient than mainnet.
4. **Time in Force** — LIMIT orders default to `GTC` (Good Till Cancelled). This is the most common setting.
5. **No persistent state** — the bot is stateless; each CLI invocation is independent.

---

## Requirements

```
requests>=2.31.0
python-dotenv>=1.0.0
```

Python 3.8 or later.
