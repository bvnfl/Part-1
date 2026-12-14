# Assignment 4 design: simulated live-market workstation

## Data flow

`Yahoo Finance chart endpoint -> FastAPI normalization -> SQLite upsert -> REST/WebSocket snapshot -> Vue -> Lightweight Charts`

The public Yahoo chart response supplies AAPL one-minute OHLCV observations. `market_service.py` rejects incomplete provider rows, adds explicit source/receipt metadata, and decides whether the newest candle is current or market-closed replay. `market_repository.py` persists observations before Vue receives them. The WebSocket sends the same typed snapshot as the REST route every five seconds.

## SQLite schema and replay semantics

`market_observations` uses `(symbol, interval, timestamp)` as its identity. Exact duplicates do not write a second row. Changed OHLCV/completeness values update the row and increment `revision`. Out-of-order observations are accepted and retrieval is ordered by source timestamp. Each row retains provider source, receipt timestamp, revision, and completion state. Startup applies `CREATE TABLE IF NOT EXISTS` migrations to the existing local database; deleting the generated database reinitializes it.

`simulated_account` stores cash, shares, average cost, and realized profit/loss. `simulated_trades` stores timestamp, side, quantity, fill price, and decision source. There is no brokerage table, credential, or real-order adapter.

## Indicators, simulation, and backtesting

SMA 5 and SMA 12 use completed candles only. A buy signal occurs when the fast SMA crosses from at-or-below to above the slow SMA; sell is the inverse. The browser displays both lines and the current crossover state.

The simulated account uses immediate fills at the displayed observation price. Cash, shares, average cost, realized P/L, unrealized P/L, market value, and equity are calculated explicitly. The historical backtest calculates a signal from information available through candle `t` and fills at candle `t+1` open. It reports final equity, return, trade count, and maximum drawdown. Results describe one historical path and do not establish future performance.

## AI checks and interaction

The decision request includes symbol, latest price, completed-candle SMA values/signal, simulated account, and five recent simulated fills. Structured output restricts action to `buy`, `sell`, or `hold`, a short explanation, and confidence from zero to one. The application checks the shape again. Automated simulation requires a valid decision, a buy/sell action matching the SMA crossover, and sufficient cash or shares. Otherwise it skips or holds.

The grounded chat receives the same bounded workstation context. Vision receives a client-side screenshot of the chart plus numeric context; numeric values remain the source of truth. The browser obtains a short-lived Realtime client secret from FastAPI before a WebRTC audio session, so the project API key is never exposed. Missing or failed services are labeled mocked, fallback, or unavailable and cannot cause a simulated trade.

## Failure behavior

- Yahoo unavailable: serve persisted SQLite observations as replay; show unavailable only if no observations exist.
- Market closed/stale candle: label Yahoo market-closed replay and show the real observation age.
- Duplicate/revised/out-of-order observation: deduplicate, increment revision, or insert in timestamp order.
- Invalid/unavailable AI response: force hold and preserve the account.
- Vision unavailable: show fallback copy and take no action.
- Audio session failure: show the error and keep chart/trading features available.
