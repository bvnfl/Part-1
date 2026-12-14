# Assignment 4.2 - Indicators, Simulated Trading, and Backtesting

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/58ab38cac96ffad471f242bf985a2adc8b2b8028>

Video (30-60 seconds): **Add the instructor-accessible video URL before Canvas submission.**

## Completed work

The workstation displays SMA 5 and SMA 12 on the candlestick chart and identifies completed-candle crossovers. A persistent simulated account tracks cash, shares, average cost, market value, equity, realized P/L, and unrealized P/L. Each simulated fill stores timestamp, side, quantity, price, and source and appears in an understandable trade table.

The backtest uses only observations available through each decision candle and fills the resulting signal at the next candle open. It reports final equity, percentage return, trade count, and maximum drawdown. The result establishes how this exact deterministic strategy behaved on the stored path; it does not establish future profitability.

Execution and calculation assumptions are documented in the [Assignment 4 design note](../../docs/assignment-4-design.md). GitHub Actions runs backend tests plus frontend build and lint on pushes and pull requests.

## Verification

| Check | Expected | Observed |
| --- | --- | --- |
| SMA trusted reference | SMA 5 and 12 match hand calculation | For closes 1-12, SMA 5 = 10.0 and SMA 12 = 6.5. |
| Batch vs incremental | Same point-by-point result | Automated test compared every prefix with the batch series and passed. |
| Unfinished candle | Cannot affect decision | Automated test excluded a fictional close of 500 marked incomplete. |
| Known accounting | Buy 2 at 100, mark at 110 | Cash 9,800; shares 2; equity 10,020; unrealized P/L 20. |
| Realized P/L | Sell 1 at 110 after 100 cost | Realized P/L 10. |
| Look-ahead control | Fill after the signal | Automated test verified every fill used the next candle open. |
| Browser backtest | Show understandable outcome | Browser result: final equity $10,001.69, return 0.02%, 32 trades, 0.03% maximum drawdown for the stored path. |

The complete backend suite passed **47 tests in 1.64 seconds**. The Vite production build, Oxlint, ESLint, and production dependency audit passed. The browser showed SMA overlays, account state, simulated-fill table, and the backtest outcome.

## Limitations

The fill model omits commissions, bid/ask spread, slippage, partial fills, dividends, and corporate actions. Results are a coursework simulation, not investment advice. A 30-60 second accessible video still needs to be recorded and linked.
