# Assignment 4.3 - AI-Assisted Automated Trading and Interaction

Repository: <https://github.com/bvnfl/Part-1>

Submission commit: <https://github.com/bvnfl/Part-1/commit/d87181823c823e0915b3250821a293fc4883915d>

Combined demonstration/process video (30-60 seconds): **Add the instructor-accessible video URL before Canvas submission.**

## Completed work

The decision API sends the latest price, completed-candle SMA values and signal, simulated-account state, and five recent simulated fills to a structured-output model adapter. Responses are restricted to `buy`, `sell`, or `hold`, a short explanation, and confidence from zero to one. The application validates the response again. Automated simulation acts only when a checked buy/sell agrees with the SMA crossover and account constraints; otherwise it shows the skipped reason. No real-order path exists.

The workstation also includes grounded chat, chart-image vision, and two-way Realtime audio over browser WebRTC. Chat receives bounded market/account context. Vision receives the chart screenshot plus numeric context, with numeric calculations identified as the source of truth. Audio requests a short-lived client secret from FastAPI; the project API key never reaches Vue.

## Mocked versus live evidence

- **Live:** Yahoo Finance request, SQLite persistence, WebSocket dashboard, chart, SMA calculation, backtest, account calculation, and browser interaction.
- **Mocked:** No `OPENAI_API_KEY` was configured. Decision, grounded chat, and vision were visibly labeled `mocked` in the browser.
- **Unavailable-service observation:** Starting audio returned a visible `OPENAI_API_KEY is not configured` state without affecting the workstation.
- **Implemented but not live-observed:** Responses structured output, image input, Realtime client-secret creation, and WebRTC SDP exchange.

## Failure and safety verification

| Check | Expected | Observed |
| --- | --- | --- |
| Invalid model JSON | Cannot trade | Automated test forced malformed output; adapter returned fallback `hold`. |
| Model unavailable | Preserve account | Failure path returns `hold`; simulation executes no fill. |
| AI/SMA disagreement | Skip action | Controller reports `skipped: AI and SMA did not agree`. |
| Account constraint | Skip impossible fill | Repository rejects buys without cash and sells without shares. |
| Invalid vision input | Reject request | API returned HTTP 400. |
| Audio session unavailable | Show failure, preserve app | API returned HTTP 503; browser displayed the reason while chart/backtest/chat remained available. |
| Mocked browser flow | Distinguish from live model | Browser showed mocked vision, mocked hold decision, mocked grounded chat, and audio unavailable. |

The complete backend suite passed **47 tests in 1.64 seconds**. The Vite production build, Oxlint, ESLint, and production dependency audit passed. Live browser verification covered the full data-to-indicator-to-checked-decision path, backtest, grounded chat, chart-image transfer, and audio failure state.

## Detailed process account

The implementation began by tracing the required source-to-chart boundary and defining observation identity before adding UI. SQLite tests then fixed duplicate, revision, and out-of-order behavior. SMA and accounting were verified with hand-checkable fictional values before backtesting was connected. The backtest was intentionally changed to fill at the next candle open so a decision cannot use future execution information. AI was added last and kept behind deterministic validation and simulation-only constraints. Browser verification on a Saturday revealed that reachable Yahoo data must be labeled market-closed replay rather than live, so status now depends on newest-candle age.

## Limitations

Live model, vision, and Realtime audio calls could not be demonstrated without an API key; this is a material submission limitation even though the integrations and failure paths are implemented. The required combined 30-60 second demonstration/process video still needs to be recorded and linked. All trading is simulated and the output is not investment advice.
