# RoamReady - Assignment 2 Part 1

## Project access

- Repository: <https://github.com/bvnfl/Part-1>
- Assessed commit: **Replace this line with the final commit link after committing and pushing this submission.**
- Demo video: **Replace this line with an instructor-accessible recording link.**

### Startup and configuration

Requirements: Python 3.11 or newer, Node 22.18 or newer, and a Geoapify API key.

1. Copy `.env.example` to `.env` at the repository root and replace the example value with `GEOAPIFY_API_KEY=...`. The real `.env` is ignored by Git.
2. Start the backend from `backend/`:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
   ```

3. Start the frontend from `frontend/` in a second PowerShell window:

   ```powershell
   npm.cmd install
   npm.cmd run dev
   ```

4. Open <http://localhost:5173>. The frontend calls <http://localhost:8000> unless `VITE_API_URL` is set.

## Research notes and design decisions

The detailed notes are in [Assignment 2 Part 1 research and design notes](../../docs/assignment-2-part-1-research.md).

The Geoapify [Forward Geocoding documentation](https://apidocs.geoapify.com/docs/geocoding/forward-geocoding/) informed the exact postcode and U.S. country checks. The [Places API documentation](https://apidocs.geoapify.com/docs/places/) informed the `accommodation.hotel` category, 5,000-meter circle filter, proximity bias, bounded result count, and provider-field mapping. The [Leaflet reference](https://leafletjs.com/reference.html) informed markers, popups, map events, and cleanup. The [OpenStreetMap tile policy](https://operations.osmfoundation.org/policies/tiles/) informed the visible attribution and responsible tile use. Geoapify's [pricing and usage information](https://www.geoapify.com/pricing/) informed the result limit and the interface statement that the returned list is not exhaustive.

Adopted interaction patterns:

- One shared selection connects each native list button to its Leaflet marker.
- The first hotel is selected when results arrive; list selection pans to and opens the corresponding marker, and marker selection updates the same list state.
- Loading, invalid input, unresolved ZIP, successful empty results, and provider failure have distinct messages.
- Missing provider names and locations use honest labels. The interface never invents prices, ratings, availability, or booking confirmations.
- FastAPI owns both provider requests and the API key. Vue receives only normalized hotel and location data.

## Early mockup

[Open the annotated early mockup](early-mockup.svg).

The mockup established the ZIP form, state area, connected list/map layout, shared selection, radius disclosure, and provider-data disclaimer. The final implementation retains that topology. The responsive version stacks the map below the scrollable list on narrower screens so the controls remain usable without horizontal scrolling.

## Implementation and MVC responsibilities

### Model

`backend/app/models.py` defines explicit `ZipLocation`, `PublicHotel`, and `HotelDiscovery` response contracts. Each public hotel contains its provider identifier, available descriptive fields, and coordinates; it has no fabricated commercial fields.

### Controller

`backend/app/geoapify.py` resolves the submitted ZIP through Geoapify with `type=postcode` and `filter=countrycode:us`. It accepts only an exact U.S. postcode match with finite coordinates. It then requests up to 20 `accommodation.hotel` places within 5 km of that returned point. `backend/app/main.py` exposes `GET /api/hotels/discover?postcode=#####`, validates the five-digit input, and distinguishes unresolved locations, missing configuration, and provider failures with separate status codes.

### View

`frontend/src/App.vue` validates the ZIP without converting it to a number, preserving leading zeros. It renders the live results in a button list and Leaflet map sourced from the same response and `place_id`. The selected card, marker popup, and detail caption remain synchronized. OpenStreetMap attribution remains visible. Existing course-record and reservation behavior remains available in separately labeled sections.

## Verification record

Live observation date: October 1, 2026. Live test ZIP: `16802`.

Live result counts and order are provider data and are not treated as fixed assertions. During the recorded check, Geoapify returned 20 bounded hotel results for the verified State College location; examples included Scholar Hotel State College, Hotel State College, and Nittany Lion Inn.

| Input or action | Expected | Observed |
| --- | --- | --- |
| Submit `16802` | Resolve the exact U.S. ZIP, use its returned point as the center, and show live hotels within the configured 5 km search. | The backend returned postcode `16802`, locality `State College`, a 5,000-meter radius, and 20 bounded hotel records. |
| Inspect live list and map | Every returned hotel appears in the list and as a marker; attribution remains visible. | The browser accessibility tree contained 20 hotel buttons and 20 named map-marker buttons. The rendered map displayed OpenStreetMap attribution. |
| Select a hotel card | The card becomes selected and the corresponding marker is panned into view with its popup. | Shared `place_id` selection updated the highlighted card, detail caption, and Leaflet marker popup. |
| Enter fewer or more than five digits, or letters | No provider request; show an invalid-input message. | Vue rejects nonmatching input; FastAPI also returns 422 for invalid query strings. Parameterized tests cover `1680`, `168020`, `12A02`, blank input, and whitespace. |
| Provider returns a different postcode | Do not silently search the wrong location. | Mocked mismatch `16801` for requested `16802` raises `UnresolvedZipError`; the route maps unresolved ZIPs to 404. |
| Provider returns a quota/server failure | Show a service failure, not a successful empty result; do not expose credentials or raw exceptions. | Mocked 429/500 responses raise sanitized provider errors and map to a failed-request state. |
| Provider returns no places | Show a successful empty state distinct from failure. | The frontend `empty` state states that the ZIP resolved but no hotels were reported within 5 km. |
| Missing name/address | Use an honest label or omission. | Mocked normalization verifies `Name unavailable`; missing address falls back only to available location fields or `Location details unavailable`. |
| Keyboard review | ZIP search and hotel selections are keyboard-operable. | ZIP controls and every hotel card are native form/button elements with visible focus styling and `aria-pressed` selection state. |
| Existing local behavior | Preserve the supplied course-data search and reservation interface. | Existing API integration test and live page load remained successful. |

Automated checks run on October 1, 2026:

```text
backend: .\.venv\Scripts\python.exe -m pytest -q
result: 14 passed (one third-party Starlette deprecation warning)

frontend: npm.cmd run build
result: passed

frontend: npm.cmd run lint
result: Oxlint passed; ESLint passed
```

The mocked provider fixtures are labeled test data. The successful `16802` observation used the live provider. The result limit is 20, so the interface does not claim to show every hotel.

## Demonstration plan

The recording should show the following without exposing the `.env` file or API key:

1. Start at the empty ZIP-search state.
2. Submit `16802` and show the loading state, verified location heading, live list, map, radius disclosure, and attribution.
3. Select one hotel from the list, then a different map marker, and show the shared selection changing.
4. Submit invalid input and an unresolved ZIP to demonstrate distinct feedback.
5. Explain that no price, rating, availability, or booking claim is made from the Geoapify response.
6. Briefly show the passing backend tests and frontend build/lint commands.

## AI disclosure and evidence log

- Tool/model: OpenAI Codex (GPT-5).
- Use: interpreted the assignment requirements, audited the existing Vue/FastAPI project, implemented the Geoapify Places and Leaflet flow, added typed contracts and tests, revised documentation, and assisted with live verification.
- Main user prompt excerpt: “do all of assignment 2 part 1 for me to submit.” This prompted the end-to-end Part 1 implementation in the existing hotel project rather than creation of a separate project.
- Earlier clarification excerpt: “am i supposed to make a new project or work on the hotel one i already made.” The assignment language was checked and the existing project was retained.
- Verification prompt context: the user asked multiple times to start or restart the local server. Those runs were used to confirm frontend and backend startup behavior and document PowerShell-safe commands.
- Failed/revised approach: the first frontend build could not resolve `leaflet` because the dependency installation had not completed inside the restricted environment. The exact dependency was then installed with approval, the Vite development server was restarted, and build, lint, automated tests, the live API request, and the rendered map were rechecked successfully.

No API key, private value, or full chat export is included in this report.

## Known limitations

- Geoapify coverage, fields, ordering, and result counts can change. The application intentionally limits each search to 20 results.
- OpenStreetMap public tiles require network access and responsible use.
- The repository commit link and instructor-accessible demonstration video must be inserted immediately before submission.
