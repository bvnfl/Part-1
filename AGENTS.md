# Hello Agent project rules

These rules apply to the entire repository.

## Architecture

- Keep backend code in `backend/` and frontend code in `frontend/`.
- Build the backend with FastAPI and Python type hints.
- Build the frontend with Vue 3 Composition API and Vite.
- Keep API contracts explicit and document changes that affect both apps.

## Development

- Prefer small, focused modules and changes.
- Add or update tests when behavior changes.
- Never commit secrets, local environment files, virtual environments,
  dependency directories, or build output.
- Do not install or upgrade dependencies unless the task explicitly requires it.
- Update `README.md` when setup steps or the project structure change.

## Verification

- Run the relevant backend and frontend checks before handing off changes.
- Report checks that could not be run and explain why.

## MVC responsibilities

- Model: Pydantic response models define the public API contract, and repository modules own stored course data.
- View: Vue renders forms, state feedback, the hotel list, and the Leaflet map; it never receives the Geoapify key.
- Controller: FastAPI validates request parameters, coordinates Geoapify calls, normalizes provider data, and maps provider failures to honest HTTP responses.

## Assignment 3 mental-health prototype

- Treat the application as a coursework skills prototype, never therapy, diagnosis, clinical monitoring, or a crisis detector.
- Preserve the paced-breathing sequence exactly: four-second inhale, six-second exhale, seven cycles, with no planned model delay in the exercise.
- Keep crisis-support information, pause, stop, and exit under application control. They must not depend on a language-model or classifier result.
- The model may contribute only after saved session state and must have deterministic fallback copy.
- Minimize required disclosure and input. Do not add distress scoring, free-text collection, microphone/camera use, or automatic routing without revisiting the Part 3.1 design.
- Store mental-health session data in focused repository modules and explicit Pydantic contracts; do not mix it into travel tables.
- Use only fictional scenarios for tests and demonstrations. Do not test with a real person in distress.

## Verification loop

1. Check existing behavior and configuration before changing code or dependencies.
2. Make the smallest complete change while preserving working local-search and reservation behavior.
3. Verify with mocked backend tests, frontend build and lint, then a labeled live browser check.
4. Record expected versus observed behavior and remaining limitations in the submission report.

## Assignment 4 market workstation

- All orders and fills are simulated. Never add brokerage credentials or a real-order path.
- Preserve observation identity, source time, receipt time, revision count, and candle completeness.
- Use only completed candles for SMA decisions and fill backtests on the next candle to avoid look-ahead.
- Label live, market-closed replay, mocked AI, fallback AI, and unavailable audio states honestly.
- Validate model decisions before simulation; invalid or unavailable output must force `hold`.
- Keep API keys backend-only. Browser audio uses a short-lived client secret, never the project key.
