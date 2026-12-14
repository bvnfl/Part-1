# Assignment 4.1 - Market Data and the Dashboard

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/58ab38cac96ffad471f242bf985a2adc8b2b8028>

Video (30-60 seconds): **Add the instructor-accessible video URL before Canvas submission.**

## Completed work

The Market tab is a working Vue/FastAPI/SQLite dashboard for AAPL one-minute OHLCV observations. FastAPI requests Yahoo Finance, normalizes provider rows, persists them before display, and streams typed snapshots over a WebSocket. Lightweight Charts renders updating candlesticks, volume, SMA overlays, and TradingView attribution. The interface shows provider, observation age, and `live`, `replay`, or `unavailable` status.

SQLite preserves `(symbol, interval, timestamp)` identity, source, receipt time, revision count, and candle completeness. Exact duplicates are ignored, changed observations increment `revision`, and out-of-order rows are stored and replayed in source-time order. When Yahoo is unavailable, the application serves stored replay; when the newest candle is stale because the market is closed, the UI says `Yahoo Finance (market-closed replay)` rather than claiming a live exchange session.

The complete [data flow, schema, and failure design](../../docs/assignment-4-design.md) is maintained with the project setup in [README.md](../../README.md) and repository rules in [AGENTS.md](../../AGENTS.md). No credential is exposed to Vue.

## Verification

| Check | Expected | Observed |
| --- | --- | --- |
| Live Yahoo request | Normalize and persist provider candles | Passed on December 13, 2026; 120 AAPL candles were persisted from Yahoo Finance. |
| Market-closed labeling | Do not call stale candles live | Newest candle age drives `replay` with a market-closed source label. |
| WebSocket dashboard | Chart receives backend snapshots | Browser showed AAPL candlesticks, volume, SMA overlays, source, age, and feed state. |
| Duplicate observation | No duplicate row | Automated test counted an exact repeat as a duplicate. |
| Revised observation | Preserve identity and revision | Automated test updated the row and incremented `revision`. |
| Out-of-order observation | Retrieve by source time | Automated test inserted 120 before 60 and returned 60, 120. |
| Feed unavailable | Preserve replay path | Service catches provider failures and serves SQLite rows; empty storage reports unavailable. |

The complete backend suite passed **47 tests in 1.64 seconds**. The Vite production build, Oxlint, ESLint, and production dependency audit passed. Live browser verification passed for chart rendering and data/status visibility.

## Limitations

Yahoo Finance is an external public data source without an uptime guarantee. The workstation currently demonstrates one symbol and one-minute interval. A 30-60 second accessible video still needs to be recorded and linked. All trading remains simulated.
