from datetime import date
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel


class ZipLocation(BaseModel):
    postcode: str
    country_code: str
    latitude: float
    longitude: float
    locality: str | None = None


class PublicHotel(BaseModel):
    place_id: str
    name: str
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postcode: str | None = None
    latitude: float
    longitude: float


class HotelDiscovery(BaseModel):
    location: ZipLocation
    radius_meters: int
    result_limit: int
    hotels: list[PublicHotel]


class DemoHotelNight(BaseModel):
    stay_date: date
    nightly_rate_cents: int
    rooms_available: int


class SavedHotel(BaseModel):
    place_id: str
    name: str | None = None
    address: str | None = None
    city: str | None = None
    state: str | None = None
    postcode: str | None = None
    latitude: float
    longitude: float
    demo_nights: list[DemoHotelNight]


class SavedHotelDiscovery(BaseModel):
    location: ZipLocation | None = None
    radius_meters: int = 5000
    result_limit: int = 20
    hotels: list[SavedHotel]


class SavedHotelCreate(BaseModel):
    hotel: PublicHotel
    location: ZipLocation


class SavedHotelIds(BaseModel):
    hotel_ids: list[str]


class HotelStay(BaseModel):
    hotel_id: str
    hotel_name: str
    city: str
    state: str
    trip_id: str
    trip_name: str
    check_in: date
    check_out: date
    nights: int
    nightly_rate_usd: Decimal
    stay_price_usd: Decimal


class UserRead(BaseModel):
    user_id: str
    display_name: str


class BookingCreate(BaseModel):
    user_id: str
    trip_id: str


class BookingUpdate(BaseModel):
    user_id: str
    status: Literal["confirmed", "cancelled"]


class BookingRead(BaseModel):
    booking_id: str
    user_id: str
    traveler_name: str
    trip_id: str
    trip_name: str
    hotel_name: str
    city: str
    state: str
    check_in: date
    check_out: date
    booked_on: date
    status: str


class HotelQuestion(BaseModel):
    question: str


class HotelRagReply(BaseModel):
    question: str
    proposed_sql: str
    executed_sql: str
    records: list[dict[str, Any]]
    answer: str
    source: Literal["live", "mocked", "fallback"]
