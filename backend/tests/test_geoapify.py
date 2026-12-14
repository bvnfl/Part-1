import httpx
import pytest
from fastapi.testclient import TestClient

from app import geoapify
from app.main import app


def mock_client(payload: dict, status_code: int = 200) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["postcode"] == "16802"
        assert request.url.params["type"] == "postcode"
        assert request.url.params["filter"] == "countrycode:us"
        assert request.url.params["format"] == "json"
        assert request.url.params["apiKey"] == "test-key"
        return httpx.Response(status_code, json=payload, request=request)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_lookup_zip_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geoapify, "get_geoapify_api_key", lambda: "test-key")
    with mock_client({"results": [{"postcode": "16802", "country_code": "us", "lat": 40.8, "lon": -77.86, "city": "University Park"}]}) as client:
        assert geoapify.lookup_zip("16802", client) == {
            "postcode": "16802", "country_code": "us", "latitude": 40.8,
            "longitude": -77.86, "locality": "University Park",
        }


def test_lookup_zip_rejects_mismatched_location(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geoapify, "get_geoapify_api_key", lambda: "test-key")
    with mock_client({"results": [{"postcode": "16801", "country_code": "us", "lat": 40.7, "lon": -77.8}]}) as client:
        with pytest.raises(geoapify.UnresolvedZipError):
            geoapify.lookup_zip("16802", client)


def test_lookup_zip_sanitizes_provider_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geoapify, "get_geoapify_api_key", lambda: "test-key")
    with mock_client({}, status_code=500) as client:
        with pytest.raises(geoapify.ProviderRequestError, match="Geoapify request failed"):
            geoapify.lookup_zip("16802", client)


def places_client(payload: dict, status_code: int = 200) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["categories"] == "accommodation.hotel"
        assert request.url.params["filter"] == "circle:-77.86,40.8,5000"
        assert request.url.params["bias"] == "proximity:-77.86,40.8"
        assert request.url.params["limit"] == "20"
        assert request.url.params["apiKey"] == "test-key"
        return httpx.Response(status_code, json=payload, request=request)

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_lookup_hotels_normalizes_honest_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geoapify, "get_geoapify_api_key", lambda: "test-key")
    payload = {
        "features": [
            {"properties": {"place_id": "hotel-1", "name": "Sample Hotel", "formatted": "1 Main St", "city": "State College", "state": "Pennsylvania", "postcode": "16801", "lat": 40.81, "lon": -77.85}},
            {"properties": {"place_id": "hotel-2", "lat": 40.82, "lon": -77.84}},
            {"properties": {"name": "Missing identifier", "lat": 40.83, "lon": -77.83}},
        ]
    }
    with places_client(payload) as client:
        hotels = geoapify.lookup_hotels(40.8, -77.86, client)
    assert len(hotels) == 2
    assert hotels[0]["name"] == "Sample Hotel"
    assert hotels[1]["name"] == "Name unavailable"
    assert hotels[1]["address"] is None


def test_lookup_hotels_sanitizes_provider_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(geoapify, "get_geoapify_api_key", lambda: "test-key")
    with places_client({}, status_code=429) as client:
        with pytest.raises(geoapify.ProviderRequestError, match="hotel search failed"):
            geoapify.lookup_hotels(40.8, -77.86, client)


def test_demo_route_with_mocked_controller(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.lookup_zip", lambda postcode: {"postcode": postcode, "country_code": "us", "latitude": 40.8, "longitude": -77.86, "locality": "University Park"})
    with TestClient(app) as client:
        response = client.get("/api/demo/zip-location")
    assert response.status_code == 200
    assert response.json()["postcode"] == "16802"


def test_user_zip_route_preserves_leading_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main.lookup_zip", lambda postcode: {"postcode": postcode, "country_code": "us", "latitude": 41.3, "longitude": -72.9, "locality": "New Haven"})
    with TestClient(app) as client:
        response = client.get("/api/zip-location", params={"postcode": "06510"})
    assert response.status_code == 200
    assert response.json()["postcode"] == "06510"


def test_discovery_route_returns_location_and_hotels(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.main.discover_hotels",
        lambda postcode: {
            "location": {"postcode": postcode, "country_code": "us", "latitude": 41.3, "longitude": -72.9, "locality": "New Haven"},
            "radius_meters": 5000,
            "result_limit": 20,
            "hotels": [{"place_id": "hotel-1", "name": "Example Inn", "address": None, "city": "New Haven", "state": "Connecticut", "postcode": postcode, "latitude": 41.31, "longitude": -72.91}],
        },
    )
    with TestClient(app) as client:
        response = client.get("/api/hotels/discover", params={"postcode": "06510"})
    assert response.status_code == 200
    assert response.json()["location"]["postcode"] == "06510"
    assert response.json()["hotels"][0]["place_id"] == "hotel-1"


@pytest.mark.parametrize("postcode", ["1680", "168020", "12A02", "", " 16802"])
def test_user_zip_route_rejects_invalid_input(postcode: str) -> None:
    with TestClient(app) as client:
        response = client.get("/api/zip-location", params={"postcode": postcode})
    assert response.status_code == 422
