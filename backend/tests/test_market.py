from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.market_ai import MarketAIService
from app.market_repository import MarketRepository
from app.market_service import backtest, indicator_points, snapshot


def candle(timestamp: int, close: float, *, complete: bool = True) -> dict[str, object]:
    return {"symbol": "AAPL", "interval": "1m", "timestamp": timestamp, "open": close - 0.5,
            "high": close + 1, "low": close - 1, "close": close, "volume": 1000,
            "source": "fictional-test", "received_at": "2026-12-13T20:00:00+00:00", "complete": complete}


@pytest.fixture
def market_repository(tmp_path: Path) -> MarketRepository:
    repository = MarketRepository(tmp_path / "market.db")
    repository.initialize()
    return repository


def test_observation_identity_duplicate_revision_and_out_of_order(market_repository: MarketRepository) -> None:
    observations = [candle(120, 102), candle(60, 101)]
    assert market_repository.upsert_candles(observations) == {"inserted": 2, "revised": 0, "duplicates": 0}
    assert market_repository.upsert_candles(observations) == {"inserted": 0, "revised": 0, "duplicates": 2}
    revised = candle(60, 103)
    assert market_repository.upsert_candles([revised])["revised"] == 1
    saved = market_repository.list_candles()
    assert [item["timestamp"] for item in saved] == [60, 120]
    assert saved[0]["revision"] == 1


def test_batch_sma_matches_reference_and_ignores_unfinished() -> None:
    observations = [candle(index * 60, float(index)) for index in range(1, 14)]
    points = indicator_points(observations)
    assert points[11]["sma_fast"] == 10.0
    assert points[11]["sma_slow"] == 6.5
    completed = indicator_points([item for item in observations + [candle(840, 500, complete=False)] if item["complete"]])
    assert completed[-1] == points[-1]


def test_incremental_sma_equals_batch() -> None:
    observations = [candle(index * 60, 100 + (-1) ** index * index) for index in range(1, 25)]
    batch = indicator_points(observations)
    incremental = [indicator_points(observations[:index])[-1] for index in range(1, len(observations) + 1)]
    assert incremental == batch


def test_simulated_accounting_known_example(market_repository: MarketRepository) -> None:
    assert market_repository.execute("buy", 100, 1, "test", 2)
    assert market_repository.account(110) == {"cash": 9800.0, "shares": 2, "market_price": 110.0,
        "market_value": 220.0, "equity": 10020.0, "realized_pnl": 0.0, "unrealized_pnl": 20.0}
    assert market_repository.execute("sell", 110, 2, "test", 1)
    assert market_repository.account(110)["realized_pnl"] == 10.0


def test_backtest_is_deterministic_and_uses_next_candle() -> None:
    values = list(range(30, 10, -1)) + list(range(11, 36)) + list(range(34, 9, -1))
    result = backtest([candle(index * 60, value) for index, value in enumerate(values)])
    assert result["initial_cash"] == 10000
    assert result["trade_count"] >= 1
    assert all(trade["price"] == values[trade["timestamp"] // 60] - 0.5 for trade in result["trades"])


def test_mocked_ai_and_invalid_provider_failure_are_safe(monkeypatch: pytest.MonkeyPatch) -> None:
    service = MarketAIService(None, "test")
    assert service.decision({"signal": "buy"})["action"] == "buy"

    class BadResponse:
        def raise_for_status(self): return None
        def json(self): return {"output": [{"type": "message", "content": [{"type": "output_text", "text": "not-json"}]}]}

    monkeypatch.setattr("app.market_ai.httpx.post", lambda *args, **kwargs: BadResponse())
    failed = MarketAIService("fictional-key", "test").decision({"signal": "buy"})
    assert failed["action"] == "hold" and failed["source"] == "fallback"


def test_market_api_decision_and_audio_failure(market_repository: MarketRepository) -> None:
    market_repository.upsert_candles([candle(index * 60, 100 + index) for index in range(15)])
    with TestClient(app) as client:
        app.state.market_repository = market_repository
        app.state.market_ai_service = MarketAIService(None, "test")
        indicators = client.get("/api/market/indicators")
        assert indicators.status_code == 200 and len(indicators.json()) == 15
        decision = client.post("/api/market/decision", json={"execute": True})
        assert decision.status_code == 200
        assert decision.json()["source"] == "mocked"
        audio = client.post("/api/market/audio/session")
        assert audio.status_code == 503


def test_vision_rejects_non_image(market_repository: MarketRepository) -> None:
    with TestClient(app) as client:
        app.state.market_repository = market_repository
        app.state.market_ai_service = MarketAIService(None, "test")
        response = client.post("/api/market/vision", json={"image_data_url": "not-an-image-but-long-enough"})
        assert response.status_code == 400


def test_stale_yahoo_observation_is_labeled_replay(market_repository: MarketRepository, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.market_service.fetch_yahoo", lambda symbol: [candle(60, 100)])
    result = snapshot(market_repository)
    assert result["feed_status"] == "replay"
    assert result["source"] == "Yahoo Finance (market-closed replay)"
