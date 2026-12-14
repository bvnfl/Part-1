# Local Hotel Storage and Manual Verification - Activity Evidence

Observation date: October 5, 2026  
Feature branch: `assignment2_part2_in_class`  
Backend URL: <http://127.0.0.1:8000>  
Frontend URL: <http://127.0.0.1:5173>  
Database file: `C:\Users\coolg\Downloads\Code\hello-agent\backend\data\travel.db`

## Manual schema comparison

| API information | Existing Assignment 1 storage finding |
| --- | --- |
| Provider hotel ID | Missing. `hotels.hotel_id` contains supplied course IDs, not Geoapify provider IDs. |
| Hotel name | `hotels.hotel_name` exists for supplied records, but there was no table for names belonging to saved API places. |
| Address | Missing. |
| Latitude | Missing. |
| Longitude | Missing. |
| Nightly API price | Missing from the Geoapify response. The Assignment 1 sample `nightly_rate_usd` does not establish an API-hotel price. |
| Hotel/date/rate/rooms relationship | Missing. A single hotel price could not represent different nights or vacancy counts. |

## Additive schema checkpoint

The migration preserves the Assignment 1 tables and records and creates:

- `saved_hotels`: provider `hotel_id` primary key; nullable `name` and `address`; optional locality fields; required, range-checked latitude and longitude.
- `saved_hotel_locations`: `(hotel_id, searched_postcode)` primary key; foreign key to `saved_hotels` with cascade deletion; stored locality and search-center coordinates.
- `demo_hotel_nights`: `(hotel_id, stay_date)` primary key; foreign key to `saved_hotels` with cascade deletion; `nightly_rate_cents INTEGER NOT NULL DEFAULT 10000 CHECK >= 0`; `rooms_available INTEGER NOT NULL DEFAULT 20 CHECK >= 0`.

Initial real-database row counts after migration:

| Table | Rows |
| --- | ---: |
| `hotels` | 8 |
| `trips` | 12 |
| `users` | 6 |
| `bookings` | 4 |
| `saved_hotels` | 0 |
| `saved_hotel_locations` | 0 |
| `demo_hotel_nights` | 0 |

## Automated verification

Temporary-database tests verify:

- repeated migration succeeds;
- saving one hotel creates one saved hotel, one ZIP association, and five nights for October 10-14, 2026;
- defaults are 10,000 cents and 20 rooms;
- repeated saving does not duplicate rows;
- a test-only manual change to October 10 (`500` cents, `10` rooms) survives a repeated save and is returned by local lookup;
- deletion removes the saved hotel, ZIP association, and demo nights through one transaction while leaving Assignment 1 row counts unchanged;
- FastAPI create, local lookup, saved-ID, and delete endpoints match the typed contracts.

Final automated results:

```text
backend pytest: 16 passed
frontend build: passed
frontend Oxlint: passed
frontend ESLint: passed
```

The automated edit above used a temporary test database. It is not a substitute for the required personal DB Browser checkpoint.

## Required personal browser/database checkpoint

Complete this section yourself because the activity explicitly requires your own DB Browser observation.

1. Search ZIP `__________`. Confirm the first result is labeled **API results**.
2. Add hotel `____________________________` to local storage.
3. In `saved_hotels`, record the provider ID: `____________________________`.
4. In `saved_hotel_locations`, confirm the searched ZIP and location context: `____________________________`.
5. In `demo_hotel_nights`, confirm five rows dated October 10-14, 2026 with initial values `10000` cents and `20` rooms.
6. Repeat the same ZIP search and refresh the page. Confirm the source is labeled **Saved locally** and that no new `/api/hotels/discover` provider request appears in the Network panel.
7. Choose one hotel/date before removing it:
   - hotel ID: `____________________________`
   - stay date: `2026-10-__`
   - original cents/rooms: `__________ / __________`
   - changed cents/rooms: `__________ / __________`
8. Click **Write Changes** in DB Browser, repeat the ZIP search, and record the frontend values: `____________________________`.
9. Use **Remove from Local** for a saved hotel. Confirm its saved hotel, ZIP association, and demo-night rows are gone while unrelated records remain.

## Evidence to capture

- Database table definitions and the initial Assignment 1 row counts.
- API-results label before saving.
- `saved_hotels`, `saved_hotel_locations`, and five `demo_hotel_nights` rows after saving.
- Saved-locally label after refreshing/repeating the ZIP.
- Network evidence showing local-first behavior.
- Before/after database and frontend values for one committed rate/availability edit.
- Removal evidence that unrelated records remain.

Do not capture the `.env` file or API key.
