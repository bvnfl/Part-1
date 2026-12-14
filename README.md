# RoamReady and Assignment 3 design

RoamReady is a local travel application for IST 402. Its Assignment 2 Part 1 flow accepts a five-digit U.S. ZIP code, asks FastAPI to verify the postcode and fetch Geoapify hotels within 5 km, and presents the response in a synchronized Vue list and Leaflet map. The existing course-data search and SQLite reservation history remain available below the live discovery experience.

Assignment 3 implements **Steady**, a mental-health skills coursework prototype centered on a 70-second paced-breathing exercise. Each milestone has its own submission README: [Part 3.1](submissions/part-3-1/README.md), [Part 3.2](submissions/part-3-2/README.md), and [Part 3.3](submissions/part-3-3/README.md). The supporting [design note](docs/assignment-3-1-design.md) and [experience flow](docs/assignment-3-1-flow.svg) remain available.

## Project structure

```text
backend/app/        FastAPI routes, models, and data repository
backend/data/       CSV source data and generated travel.db
backend/tests/      API integration tests
frontend/src/       Vue 3 interface and styles
handoffs/current.md Design decisions and handoff status
submissions/        Separate Part 1 and Part 2 report.md files
docs/               Research, design, and API activity evidence
AI-USE.md            Tool/model disclosure and role summary
```

The four files in `backend/data/` are the official fictional classroom dataset. Their text IDs and leading zeros are preserved, and the backend reads UTF-8 files with or without a byte-order mark.

## Run locally

Backend (Python 3.11 or newer):

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend (Node 22.18 or newer), in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend uses `http://localhost:8000` by default; set `VITE_API_URL` to override it. If PowerShell blocks script files, use `npm.cmd run dev` and run the backend directly with `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`.

The frontend now opens Steady. Travel endpoints and data remain in the backend for prior-assignment verification.

Live model reflections are optional. Without an OpenAI key, the app uses labeled mocked copy:

```text
OPENAI_API_KEY=your-optional-key
OPENAI_MODEL=gpt-4o-mini
```

The key remains backend-only. Model failure never controls the breathing sequence, saved state, exit controls, or crisis-support route.

## Geoapify ZIP demonstration

The project-root `.env` stores the backend-only configuration:

```text
GEOAPIFY_API_KEY=your-key-here
```

The file is ignored by Git. Never put the key in Vue code, a `VITE_` variable, a report, or a prompt. Restart the backend after editing `.env`, then check `http://127.0.0.1:8000/api/health`. The response reports only whether the key is configured.

The frontend calls `GET /api/hotels/discover?postcode=#####` through FastAPI. FastAPI first requires an exact U.S. postcode match, then requests up to 20 `accommodation.hotel` places within 5 km of that returned point. The response contains only normalized place identifiers, names, available address fields, and coordinates. The original location-only routes remain available for the in-class demonstration.

Leaflet renders OpenStreetMap tiles in the browser with visible attribution. No Geoapify credential is placed in a `VITE_` variable or sent to the frontend.

## Local hotel storage activity

The project database is `backend/data/travel.db`. Startup applies an additive migration for:

- `saved_hotels`: provider ID, nullable name/address, available locality fields, and validated coordinates.
- `saved_hotel_locations`: the ZIP and returned search-center context associated with each saved hotel.
- `demo_hotel_nights`: October 10-14, 2026 rows with fictional defaults of 10,000 cents and 20 rooms.

ZIP discovery is local-first: `GET /api/local-hotels?postcode=#####` runs before the frozen Part 1 `GET /api/hotels/discover` request. A successful local response with saved hotels is displayed without a provider hotel lookup. The frontend clearly labels `Saved locally` versus `API results`, and all nightly rates and room counts are labeled simulated classroom data.

Assignment 2.2 adds `POST /api/hotels/ask`. The backend asks the configured OpenAI model for one schema-bounded SQLite `SELECT`, rejects mutating or out-of-schema SQL, executes at most 25 local rows, and sends those records plus the original question back for a grounded answer. The Hotels screen displays the question, proposed SQL, validated SQL, retrieved records, answer, and whether the result was live, mocked, or fallback. Without `OPENAI_API_KEY`, the same retrieval path uses clearly labeled deterministic mock SQL and answer copy.

Saving uses `POST /api/local-hotels`; removal uses `DELETE /api/local-hotels/{hotel_id}`. Repeated saves use insert-if-absent behavior, so they do not duplicate rows or overwrite manually edited demo values. Removal cascades through the saved ZIP association and demo-night rows without affecting the Assignment 1 tables.

## Verify

```powershell
cd backend
pytest
cd ..\frontend
npm run build
npm run lint
```

Search is case-insensitive and accepts partial city or hotel names. New and edited bookings persist across server restarts in `backend/data/travel.db`. Delete that generated file to reseed all four tables from the official CSV files.

## Assignment 3 status

Parts 3.2 and 3.3 are implemented. Steady provides a fixed seven-cycle 4/6 breathing flow, permission to stop, pause and early finish, persistent SQLite session/conversation history, deletable records, lightweight personalization, an optional structured model reflection with mocked/fallback modes, a persistent U.S. crisis-information route, and reduced-motion styling. Automated tests use fictional scenarios only.

## Assignment 4 market workstation

Open the `Market` tab for the simulated AAPL workstation. FastAPI requests Yahoo Finance one-minute candles, normalizes and upserts them into SQLite, and streams snapshots to Vue over `/ws/market`. Lightweight Charts renders candlesticks, volume, SMA 5, and SMA 12. When the newest Yahoo candle is older than five minutes, the interface labels the feed as market-closed replay rather than live.

Part 4.2 adds completed-candle SMA crossovers, a simulated account, persistent fills, and a next-candle-open backtest. Part 4.3 adds a strict checked decision API, an automated simulation that requires AI/SMA agreement, grounded chat, chart-image vision, and a Realtime WebRTC path. Without `OPENAI_API_KEY`, decision/chat/vision responses are visibly mocked and audio returns an honest unavailable state; no real order can ever be placed.

The schema and failure behavior are documented in [the Assignment 4 design note](docs/assignment-4-design.md). GitHub Actions runs backend tests plus the frontend build and lint on pushes and pull requests.
