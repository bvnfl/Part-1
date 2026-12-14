import csv
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterator


class TravelRepository:
    def __init__(self, data_dir: Path, db_path: Path) -> None:
        self.data_dir = data_dir
        self.db_path = db_path

    def _read_csv(self, name: str) -> list[dict[str, str]]:
        with (self.data_dir / name).open(encoding="utf-8-sig", newline="") as source:
            return list(csv.DictReader(source))

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS hotels (
                    hotel_id TEXT PRIMARY KEY, hotel_name TEXT NOT NULL, city TEXT NOT NULL,
                    state TEXT NOT NULL, nightly_rate_usd NUMERIC NOT NULL
                );
                CREATE TABLE IF NOT EXISTS trips (
                    trip_id TEXT PRIMARY KEY, hotel_id TEXT NOT NULL REFERENCES hotels(hotel_id),
                    trip_name TEXT NOT NULL, check_in TEXT NOT NULL, check_out TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY, display_name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS bookings (
                    booking_id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(user_id),
                    trip_id TEXT NOT NULL REFERENCES trips(trip_id), booked_on TEXT NOT NULL,
                    status TEXT NOT NULL CHECK (status IN ('confirmed', 'cancelled'))
                );
                CREATE TABLE IF NOT EXISTS saved_hotels (
                    hotel_id TEXT PRIMARY KEY,
                    name TEXT,
                    address TEXT,
                    city TEXT,
                    state TEXT,
                    postcode TEXT,
                    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
                    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180)
                );
                CREATE TABLE IF NOT EXISTS saved_hotel_locations (
                    hotel_id TEXT NOT NULL REFERENCES saved_hotels(hotel_id) ON DELETE CASCADE,
                    searched_postcode TEXT NOT NULL,
                    locality TEXT,
                    search_latitude REAL NOT NULL CHECK (search_latitude BETWEEN -90 AND 90),
                    search_longitude REAL NOT NULL CHECK (search_longitude BETWEEN -180 AND 180),
                    PRIMARY KEY (hotel_id, searched_postcode)
                );
                CREATE TABLE IF NOT EXISTS demo_hotel_nights (
                    hotel_id TEXT NOT NULL REFERENCES saved_hotels(hotel_id) ON DELETE CASCADE,
                    stay_date TEXT NOT NULL CHECK (stay_date GLOB '????-??-??'),
                    nightly_rate_cents INTEGER NOT NULL DEFAULT 10000 CHECK (nightly_rate_cents >= 0),
                    rooms_available INTEGER NOT NULL DEFAULT 20 CHECK (rooms_available >= 0),
                    PRIMARY KEY (hotel_id, stay_date)
                );
            """)
            for table, filename, columns in (
                ("hotels", "hotels.csv", "hotel_id, hotel_name, city, state, nightly_rate_usd"),
                ("trips", "trips.csv", "trip_id, hotel_id, trip_name, check_in, check_out"),
                ("users", "users.csv", "user_id, display_name"),
                ("bookings", "bookings.csv", "booking_id, user_id, trip_id, booked_on, status"),
            ):
                if connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0:
                    rows = self._read_csv(filename)
                    keys = columns.replace(" ", "").split(",")
                    placeholders = ", ".join(f":{key}" for key in keys)
                    connection.executemany(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", rows)

    def save_public_hotel(self, hotel: dict[str, Any], location: dict[str, Any]) -> dict[str, Any]:
        """Save one provider hotel, its ZIP context, and five fictional demo nights."""
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO saved_hotels
                    (hotel_id, name, address, city, state, postcode, latitude, longitude)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    hotel["place_id"], hotel.get("name"), hotel.get("address"),
                    hotel.get("city"), hotel.get("state"), hotel.get("postcode"),
                    hotel["latitude"], hotel["longitude"],
                ),
            )
            connection.execute(
                """
                INSERT OR IGNORE INTO saved_hotel_locations
                    (hotel_id, searched_postcode, locality, search_latitude, search_longitude)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    hotel["place_id"], location["postcode"], location.get("locality"),
                    location["latitude"], location["longitude"],
                ),
            )
            start = date(2026, 10, 10)
            connection.executemany(
                "INSERT OR IGNORE INTO demo_hotel_nights (hotel_id, stay_date) VALUES (?, ?)",
                [(hotel["place_id"], (start + timedelta(days=offset)).isoformat()) for offset in range(5)],
            )
        return self.get_saved_hotel(hotel["place_id"])

    def get_saved_hotel(self, hotel_id: str) -> dict[str, Any]:
        with self._connect() as connection:
            hotel_row = connection.execute(
                "SELECT hotel_id AS place_id, name, address, city, state, postcode, latitude, longitude FROM saved_hotels WHERE hotel_id = ?",
                (hotel_id,),
            ).fetchone()
            if hotel_row is None:
                raise LookupError("Saved hotel not found")
            nights = connection.execute(
                "SELECT stay_date, nightly_rate_cents, rooms_available FROM demo_hotel_nights WHERE hotel_id = ? ORDER BY stay_date",
                (hotel_id,),
            ).fetchall()
        return {**dict(hotel_row), "demo_nights": [dict(row) for row in nights]}

    def list_saved_hotel_ids(self) -> list[str]:
        with self._connect() as connection:
            return [row[0] for row in connection.execute("SELECT hotel_id FROM saved_hotels ORDER BY hotel_id")]

    def find_saved_hotels(self, postcode: str) -> dict[str, Any]:
        with self._connect() as connection:
            location_row = connection.execute(
                """
                SELECT searched_postcode AS postcode, 'us' AS country_code,
                       search_latitude AS latitude, search_longitude AS longitude, locality
                FROM saved_hotel_locations WHERE searched_postcode = ?
                ORDER BY hotel_id LIMIT 1
                """,
                (postcode,),
            ).fetchone()
            hotel_rows = connection.execute(
                """
                SELECT h.hotel_id AS place_id, h.name, h.address, h.city, h.state,
                       h.postcode, h.latitude, h.longitude
                FROM saved_hotels h
                JOIN saved_hotel_locations l ON l.hotel_id = h.hotel_id
                WHERE l.searched_postcode = ? ORDER BY h.name, h.hotel_id
                """,
                (postcode,),
            ).fetchall()
            hotels = []
            for hotel_row in hotel_rows:
                nights = connection.execute(
                    "SELECT stay_date, nightly_rate_cents, rooms_available FROM demo_hotel_nights WHERE hotel_id = ? ORDER BY stay_date",
                    (hotel_row["place_id"],),
                ).fetchall()
                hotels.append({**dict(hotel_row), "demo_nights": [dict(row) for row in nights]})
        return {
            "location": dict(location_row) if location_row else None,
            "radius_meters": 5000,
            "result_limit": 20,
            "hotels": hotels,
        }

    def delete_saved_hotel(self, hotel_id: str) -> bool:
        with self._connect() as connection:
            return connection.execute("DELETE FROM saved_hotels WHERE hotel_id = ?", (hotel_id,)).rowcount > 0

    def search_stays(self, query: str) -> list[dict[str, Any]]:
        term = f"%{query.strip().casefold()}%"
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT h.*, t.trip_id, t.trip_name, t.check_in, t.check_out
                FROM hotels h JOIN trips t ON t.hotel_id = h.hotel_id
                WHERE lower(h.hotel_name) LIKE ? OR lower(h.city) LIKE ?
                ORDER BY t.check_in, t.trip_id
            """, (term, term)).fetchall()
        stays = []
        for item in map(dict, rows):
            nights = (datetime.fromisoformat(item["check_out"]) - datetime.fromisoformat(item["check_in"])).days
            stays.append({**item, "nights": nights, "stay_price_usd": nights * float(item["nightly_rate_usd"])})
        return stays

    def list_users(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            return [dict(row) for row in connection.execute("SELECT * FROM users ORDER BY user_id")]

    def list_bookings(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            return [dict(row) for row in connection.execute("""
                SELECT b.*, u.display_name AS traveler_name, t.trip_name, h.hotel_name,
                       h.city, h.state, t.check_in, t.check_out
                FROM bookings b
                JOIN users u ON u.user_id = b.user_id
                JOIN trips t ON t.trip_id = b.trip_id
                JOIN hotels h ON h.hotel_id = t.hotel_id
                ORDER BY b.booking_id DESC
            """)]

    def _validate(self, user_id: str, trip_id: str) -> None:
        with self._connect() as connection:
            if connection.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,)).fetchone() is None:
                raise ValueError("The selected traveler does not exist")
            if connection.execute("SELECT 1 FROM trips WHERE trip_id = ?", (trip_id,)).fetchone() is None:
                raise ValueError("The selected stay does not exist")

    def create_booking(self, user_id: str, trip_id: str) -> dict[str, Any]:
        self._validate(user_id, trip_id)
        with self._connect() as connection:
            values = [int(row[0][1:]) for row in connection.execute("SELECT booking_id FROM bookings") if str(row[0]).startswith("B") and str(row[0])[1:].isdigit()]
            booking_id = f"B{max(values, default=0) + 1:03d}"
            connection.execute(
                "INSERT INTO bookings(booking_id, user_id, trip_id, booked_on, status) VALUES (?, ?, ?, ?, 'confirmed')",
                (booking_id, user_id, trip_id, date.today().isoformat()),
            )
        return next(item for item in self.list_bookings() if item["booking_id"] == booking_id)

    def update_booking(self, booking_id: str, user_id: str, status: str) -> dict[str, Any]:
        with self._connect() as connection:
            row = connection.execute("SELECT trip_id FROM bookings WHERE booking_id = ?", (booking_id,)).fetchone()
        if row is None:
            raise LookupError("Booking not found")
        self._validate(user_id, row["trip_id"])
        with self._connect() as connection:
            connection.execute("UPDATE bookings SET user_id = ?, status = ? WHERE booking_id = ?", (user_id, status, booking_id))
        return next(item for item in self.list_bookings() if item["booking_id"] == booking_id)

    def delete_booking(self, booking_id: str) -> bool:
        with self._connect() as connection:
            return connection.execute("DELETE FROM bookings WHERE booking_id = ?", (booking_id,)).rowcount > 0
