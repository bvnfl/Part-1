import math
from typing import Any

import httpx

from .config import get_geoapify_api_key


GEOAPIFY_GEOCODE_URL = "https://api.geoapify.com/v1/geocode/search"
GEOAPIFY_PLACES_URL = "https://api.geoapify.com/v2/places"
HOTEL_RADIUS_METERS = 5_000
HOTEL_RESULT_LIMIT = 20


class MissingConfigurationError(RuntimeError):
    pass


class UnresolvedZipError(LookupError):
    pass


class ProviderRequestError(RuntimeError):
    pass


def lookup_zip(postcode: str, client: httpx.Client | None = None) -> dict[str, Any]:
    """Resolve one U.S. postcode through Geoapify and return a credential-free response."""
    api_key = get_geoapify_api_key()
    if not api_key:
        raise MissingConfigurationError("Geoapify is not configured")

    owns_client = client is None
    request_client = client or httpx.Client(timeout=8.0)
    try:
        response = request_client.get(
            GEOAPIFY_GEOCODE_URL,
            params={
                "postcode": postcode,
                "type": "postcode",
                "filter": "countrycode:us",
                "format": "json",
                "apiKey": api_key,
            },
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ProviderRequestError("Geoapify request failed") from error
    finally:
        if owns_client:
            request_client.close()

    for result in payload.get("results", []):
        country_code = str(result.get("country_code", "")).lower()
        returned_postcode = str(result.get("postcode", ""))
        latitude = result.get("lat")
        longitude = result.get("lon")
        if (
            returned_postcode == postcode
            and country_code == "us"
            and isinstance(latitude, (int, float))
            and isinstance(longitude, (int, float))
            and math.isfinite(latitude)
            and math.isfinite(longitude)
        ):
            locality = result.get("city") or result.get("locality") or result.get("county")
            return {
                "postcode": returned_postcode,
                "country_code": country_code,
                "latitude": latitude,
                "longitude": longitude,
                "locality": locality,
            }
    raise UnresolvedZipError(f"No verified U.S. location found for ZIP {postcode}")


def lookup_hotels(
    latitude: float,
    longitude: float,
    client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    """Return a bounded, normalized hotel list within 5 km of a point."""
    api_key = get_geoapify_api_key()
    if not api_key:
        raise MissingConfigurationError("Geoapify is not configured")

    owns_client = client is None
    request_client = client or httpx.Client(timeout=8.0)
    try:
        response = request_client.get(
            GEOAPIFY_PLACES_URL,
            params={
                "categories": "accommodation.hotel",
                "filter": f"circle:{longitude},{latitude},{HOTEL_RADIUS_METERS}",
                "bias": f"proximity:{longitude},{latitude}",
                "limit": HOTEL_RESULT_LIMIT,
                "apiKey": api_key,
            },
        )
        response.raise_for_status()
        payload = response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise ProviderRequestError("Geoapify hotel search failed") from error
    finally:
        if owns_client:
            request_client.close()

    hotels: list[dict[str, Any]] = []
    for feature in payload.get("features", []):
        properties = feature.get("properties", {})
        latitude_value = properties.get("lat")
        longitude_value = properties.get("lon")
        place_id = properties.get("place_id")
        if not (
            isinstance(place_id, str)
            and place_id
            and isinstance(latitude_value, (int, float))
            and isinstance(longitude_value, (int, float))
            and math.isfinite(latitude_value)
            and math.isfinite(longitude_value)
        ):
            continue
        hotels.append(
            {
                "place_id": place_id,
                "name": properties.get("name") or "Name unavailable",
                "address": properties.get("formatted") or properties.get("address_line1"),
                "city": properties.get("city"),
                "state": properties.get("state"),
                "postcode": properties.get("postcode"),
                "latitude": latitude_value,
                "longitude": longitude_value,
            }
        )
    return hotels


def discover_hotels(postcode: str) -> dict[str, Any]:
    """Resolve a verified U.S. ZIP center and search for nearby hotels."""
    with httpx.Client(timeout=8.0) as client:
        location = lookup_zip(postcode, client)
        hotels = lookup_hotels(location["latitude"], location["longitude"], client)
    return {
        "location": location,
        "radius_meters": HOTEL_RADIUS_METERS,
        "result_limit": HOTEL_RESULT_LIMIT,
        "hotels": hotels,
    }
