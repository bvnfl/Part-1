# Assignment 2 Part 1 research and design notes

Observation date: October 1, 2026

## Sources consulted

- [Geoapify Forward Geocoding](https://apidocs.geoapify.com/docs/geocoding/forward-geocoding/): structured postcode input, `type=postcode`, country filters, response coordinates, and provider error behavior.
- [Geoapify Places API](https://apidocs.geoapify.com/docs/places/): `accommodation.hotel`, circle filters, proximity bias, result limits, place identifiers, and available address fields.
- [Leaflet reference](https://leafletjs.com/reference.html): map initialization, tile layers, markers, popups, events, and map cleanup.
- [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/): required attribution and responsible use of the public tile service.
- [Geoapify pricing](https://www.geoapify.com/pricing/): plan and request-limit context. The interface avoids claims that results are exhaustive.

## Patterns and weaknesses observed

- Travel search products commonly keep the list and map visible together and use one shared selection. This helps users connect a hotel name with its location.
- Map-only interfaces are difficult to scan and less keyboard-friendly, so RoamReady keeps every hotel in a native button list.
- Provider data can omit names or addresses. The application uses `Name unavailable` or `Location details unavailable` instead of fabricating data.
- A generic empty state can conceal provider outages. RoamReady separates invalid input, unresolved ZIP, successful empty results, and request failure.
- Live place results do not establish price, rating, room availability, or bookability. Those fields are not displayed.

## Adopted design decisions

- Search from the verified Geoapify postcode point, never the browser's location.
- Require the returned country code and postcode to match the requested U.S. ZIP exactly.
- Query `accommodation.hotel` within a 5,000-meter circle, use proximity bias, and cap results at 20.
- Keep the Geoapify credential and both provider calls in FastAPI.
- Present list cards and Leaflet markers from the same normalized response, keyed by the provider `place_id`.
- Make list choices native buttons and visibly highlight the current selection. Marker clicks update the same selection.
- Retain visible Leaflet/OpenStreetMap attribution and disclose the search radius and result limit.

## Early mockup

The early interaction mockup is stored at [`submissions/part-1/early-mockup.svg`](../submissions/part-1/early-mockup.svg). The implementation kept its ZIP search, status message, list/map split, shared selection, and provider-data disclaimer. The final responsive layout stacks the map below the list on narrow screens.
