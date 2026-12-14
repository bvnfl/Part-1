import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.repository import TravelRepository
from app.hotel_rag import HotelRagService, UnsafeQueryError, validate_read_only_sql


def test_search_and_booking_crud(tmp_path: Path) -> None:
    repository = TravelRepository(Path(__file__).parents[1] / "data", tmp_path / "test.db")
    repository.initialize()
    with TestClient(app) as client:
        app.state.repository = repository
        assert {item["trip_id"] for item in client.get("/api/hotels/search", params={"name": "boston"}).json()} == {"T001", "T002", "T009", "T010"}
        assert client.get("/api/hotels/search", params={"name": "miami"}).json() == []
        created = client.post("/api/bookings", json={"user_id": "U006", "trip_id": "T012"})
        assert created.status_code == 201
        booking_id = created.json()["booking_id"]
        updated = client.put(f"/api/bookings/{booking_id}", json={"user_id": "U001", "status": "cancelled"})
        assert updated.json()["status"] == "cancelled"
        assert client.delete(f"/api/bookings/{booking_id}").status_code == 204
        assert all(item["booking_id"] != booking_id for item in client.get("/api/bookings").json())


def sample_hotel() -> dict[str, object]:
    return {
        "place_id": "provider-hotel-001",
        "name": "Classroom Hotel",
        "address": "1 Learning Lane",
        "city": "State College",
        "state": "Pennsylvania",
        "postcode": "16801",
        "latitude": 40.801,
        "longitude": -77.861,
    }


def sample_location() -> dict[str, object]:
    return {
        "postcode": "16802",
        "country_code": "us",
        "latitude": 40.8,
        "longitude": -77.86,
        "locality": "State College",
    }


def test_saved_hotel_schema_is_repeatable_and_preserves_manual_values(tmp_path: Path) -> None:
    db_path = tmp_path / "saved-hotels.db"
    repository = TravelRepository(Path(__file__).parents[1] / "data", db_path)
    repository.initialize()
    repository.initialize()
    repository.save_public_hotel(sample_hotel(), sample_location())

    with sqlite3.connect(db_path) as connection:
        original_counts = {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("hotels", "trips", "users", "bookings")
        }
        assert connection.execute("SELECT COUNT(*) FROM saved_hotels").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM saved_hotel_locations").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM demo_hotel_nights").fetchone()[0] == 5
        assert connection.execute(
            "SELECT nightly_rate_cents, rooms_available FROM demo_hotel_nights WHERE hotel_id = ? AND stay_date = '2026-10-10'",
            (sample_hotel()["place_id"],),
        ).fetchone() == (10000, 20)
        connection.execute(
            "UPDATE demo_hotel_nights SET nightly_rate_cents = 500, rooms_available = 10 WHERE hotel_id = ? AND stay_date = '2026-10-10'",
            (sample_hotel()["place_id"],),
        )
        connection.commit()

    repository.save_public_hotel(sample_hotel(), sample_location())
    saved = repository.find_saved_hotels("16802")
    assert len(saved["hotels"]) == 1
    assert saved["hotels"][0]["demo_nights"][0] == {
        "stay_date": "2026-10-10", "nightly_rate_cents": 500, "rooms_available": 10,
    }

    assert repository.delete_saved_hotel("provider-hotel-001") is True
    with sqlite3.connect(db_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM saved_hotels").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM saved_hotel_locations").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM demo_hotel_nights").fetchone()[0] == 0
        assert {
            table: connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in ("hotels", "trips", "users", "bookings")
        } == original_counts


def test_saved_hotel_endpoints(tmp_path: Path) -> None:
    repository = TravelRepository(Path(__file__).parents[1] / "data", tmp_path / "api-saved-hotels.db")
    repository.initialize()
    with TestClient(app) as client:
        app.state.repository = repository
        assert client.get("/api/local-hotels", params={"postcode": "16802"}).json()["hotels"] == []
        created = client.post("/api/local-hotels", json={"hotel": sample_hotel(), "location": sample_location()})
        assert created.status_code == 201
        assert len(created.json()["demo_nights"]) == 5
        assert client.get("/api/local-hotels/saved-ids").json() == {"hotel_ids": ["provider-hotel-001"]}
        local = client.get("/api/local-hotels", params={"postcode": "16802"}).json()
        assert local["location"]["postcode"] == "16802"
        assert local["hotels"][0]["demo_nights"][0]["nightly_rate_cents"] == 10000
        assert client.delete("/api/local-hotels/provider-hotel-001").status_code == 204
        assert client.delete("/api/local-hotels/provider-hotel-001").status_code == 404


def test_hotel_rag_complete_trace_and_read_only_guard(tmp_path: Path) -> None:
    repository = TravelRepository(Path(__file__).parents[1] / "data", tmp_path / "rag.db")
    repository.initialize()
    repository.save_public_hotel(sample_hotel(), sample_location())
    trace = HotelRagService(repository.db_path, None, "gpt-4o-mini").ask(
        "What is the cheapest available saved hotel?"
    )
    assert trace["source"] == "mocked"
    assert trace["executed_sql"].lower().startswith("select ")
    assert trace["records"][0]["name"] == "Classroom Hotel"
    assert "simulated classroom data" in trace["answer"]
    try:
        validate_read_only_sql("DELETE FROM saved_hotels")
    except UnsafeQueryError:
        pass
    else:
        raise AssertionError("Mutating SQL must be rejected")
