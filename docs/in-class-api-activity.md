# First Public API Request

## Research notes

- Geoapify forward geocoding accepts structured `postcode` input, `type=postcode`, `filter=countrycode:us`, and `format=json`. A valid result includes `postcode`, `country_code`, `lat`, and `lon`.
- Useful interaction pattern: keep the single fixed action visible, disable it while loading, clear stale output before a new request, and show either a compact labeled result or a useful error in the same panel.
- Sources: [Geoapify Forward Geocoding](https://apidocs.geoapify.com/docs/geocoding/forward-geocoding/) and [python-dotenv](https://bbc2.github.io/python-dotenv/).

## Early panel sketch

```text
+----------------------------------------------------------+
| PUBLIC API DEMONSTRATION                                 |
| ZIP location lookup                                      |
| [ Look up ZIP 16802 ]   Loading...                       |
|                         16802 - University Park          |
|                         Latitude: ...  Longitude: ...     |
|                         or: useful backend error          |
+----------------------------------------------------------+
```

## Request trace

1. `frontend/src/App.vue` handles **Look up ZIP 16802**, clears the old result, and requests `/api/demo/zip-location`.
2. `backend/app/main.py` exposes the thin FastAPI route and maps safe controller errors to HTTP responses.
3. `backend/app/geoapify.py` calls Geoapify with the fixed postcode, country filter, finite timeout, and backend-only key.
4. `backend/app/config.py` loads `GEOAPIFY_API_KEY` from the explicit project-root `.env` path.
5. Geoapify returns candidate locations. The controller accepts only an exact U.S. postcode with finite coordinates and sends a small credential-free response back through FastAPI to Vue.

The completed continuation also exposes `GET /api/zip-location?postcode=#####`. Vue accepts a five-digit string, preserves leading zeros, validates before requesting, and displays unresolved-location or provider errors from the backend.

## Verification record

- Tested ZIP: `16802`
- Observation date: September 24, 2026
- Mocked success: returned the requested postcode, U.S. country code, locality, latitude, and longitude.
- Mocked mismatch: rejected a result for postcode `16801`.
- Mocked provider failure: returned a sanitized provider error without a key, URL, or raw exception.
- Mocked FastAPI route: returned the controller response for fixed ZIP `16802`.
- Existing travel behavior: backend integration tests, frontend build, Oxlint, and ESLint passed.
- Live Geoapify request: passed on September 24, 2026. ZIP `16802` resolved to State College, Pennsylvania with valid coordinates. The response contained no API key.
