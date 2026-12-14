import json
import re
import sqlite3
from pathlib import Path
from typing import Any

import httpx

SCHEMA = """saved_hotels(hotel_id, name, address, city, state, postcode, latitude, longitude)
demo_hotel_nights(hotel_id, stay_date, nightly_rate_cents, rooms_available)"""
ALLOWED_TABLES = {"saved_hotels", "demo_hotel_nights"}


class UnsafeQueryError(ValueError):
    pass


def validate_read_only_sql(sql: str) -> str:
    normalized = " ".join(sql.strip().split())
    lowered = normalized.casefold()
    if not lowered.startswith("select ") or ";" in normalized or "--" in normalized or "/*" in normalized:
        raise UnsafeQueryError("Only one read-only SELECT statement is allowed")
    forbidden = (" insert ", " update ", " delete ", " drop ", " alter ", " create ", " attach ", " pragma ", " replace ")
    if any(token in f" {lowered} " for token in forbidden):
        raise UnsafeQueryError("The proposed query contains a forbidden operation")
    tables = set(re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)", lowered))
    if not tables or not tables.issubset(ALLOWED_TABLES):
        raise UnsafeQueryError("The proposed query references a table outside the hotel analytics schema")
    return normalized if re.search(r"\blimit\s+\d+\b", lowered) else f"{normalized} LIMIT 25"


class HotelRagService:
    def __init__(self, db_path: Path, api_key: str | None, model: str) -> None:
        self.db_path, self.api_key, self.model = db_path, api_key, model

    def _model_text(self, prompt: str) -> str:
        response = httpx.post("https://api.openai.com/v1/responses",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "store": False, "input": prompt}, timeout=20)
        response.raise_for_status()
        return str(response.json().get("output_text", "")).strip()

    @staticmethod
    def _mock_sql(question: str) -> str:
        lowered = question.casefold()
        where = "WHERE n.rooms_available = 0" if "unavailable" in lowered or "sold out" in lowered else "WHERE n.rooms_available > 0"
        order = "n.nightly_rate_cents DESC" if "most expensive" in lowered or "highest" in lowered else "n.nightly_rate_cents ASC"
        return ("SELECT h.name, h.city, h.state, n.stay_date, n.nightly_rate_cents, n.rooms_available "
                "FROM saved_hotels h JOIN demo_hotel_nights n ON n.hotel_id = h.hotel_id "
                f"{where} ORDER BY {order} LIMIT 10")

    def ask(self, question: str) -> dict[str, Any]:
        source = "live"
        try:
            if not self.api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured")
            proposed = self._model_text("Return only one SQLite SELECT query. Use only this schema:\n"
                f"{SCHEMA}\nRates are cents and availability is rooms_available. Question: {question}")
        except (httpx.HTTPError, RuntimeError):
            source, proposed = "mocked", self._mock_sql(question)
        checked_sql = validate_read_only_sql(proposed)
        with sqlite3.connect(self.db_path) as connection:
            connection.row_factory = sqlite3.Row
            records = [dict(row) for row in connection.execute(checked_sql).fetchall()]
        if source == "live":
            try:
                answer = self._model_text("Answer using only the records. State that rates and availability are simulated classroom data.\n"
                    f"Question: {question}\nRecords: {json.dumps(records, default=str)}")
            except httpx.HTTPError:
                source, answer = "fallback", self._fallback_answer(records)
        else:
            answer = self._fallback_answer(records)
        return {"question": question, "proposed_sql": proposed, "executed_sql": checked_sql,
                "records": records, "answer": answer, "source": source}

    @staticmethod
    def _fallback_answer(records: list[dict[str, Any]]) -> str:
        if not records:
            return "No saved hotel nights matched the question. Rates and availability are simulated classroom data."
        first = records[0]
        return (f"The best matching saved option is {first.get('name') or 'an unnamed hotel'} in "
                f"{first.get('city') or 'the saved area'} on {first['stay_date']} at "
                f"${float(first['nightly_rate_cents']) / 100:.2f} per night, with {first['rooms_available']} "
                "simulated rooms available. Rates and availability are simulated classroom data.")
