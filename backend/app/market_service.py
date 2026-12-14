from datetime import datetime, timezone
from math import floor

import httpx

from .market_repository import MarketRepository


YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def fetch_yahoo(symbol: str = "AAPL", interval: str = "1m") -> list[dict[str, object]]:
    response = httpx.get(YAHOO_URL.format(symbol=symbol), params={"range": "1d", "interval": interval},
                         headers={"User-Agent": "Mozilla/5.0 Assignment4Coursework/1.0"}, timeout=8)
    response.raise_for_status()
    result = response.json()["chart"]["result"][0]
    quote = result["indicators"]["quote"][0]
    timestamps = result["timestamp"]
    received = utc_now()
    now = int(datetime.now(timezone.utc).timestamp())
    candles = []
    for index, timestamp in enumerate(timestamps):
        values = [quote[name][index] for name in ("open", "high", "low", "close", "volume")]
        if any(value is None for value in values):
            continue
        candles.append({"symbol": symbol, "interval": interval, "timestamp": timestamp,
                        "open": round(values[0], 4), "high": round(values[1], 4), "low": round(values[2], 4),
                        "close": round(values[3], 4), "volume": int(values[4]), "source": "Yahoo Finance",
                        "received_at": received, "complete": timestamp + 60 <= now})
    return candles


def snapshot(repository: MarketRepository, symbol: str = "AAPL") -> dict[str, object]:
    status = "live"
    source = "Yahoo Finance"
    try:
        candles = fetch_yahoo(symbol)
        repository.upsert_candles(candles)
        if candles and int(datetime.now(timezone.utc).timestamp()) - int(candles[-1]["timestamp"]) > 300:
            status = "replay"
            source = "Yahoo Finance (market-closed replay)"
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError):
        candles = repository.list_candles(symbol)
        status = "replay" if candles else "unavailable"
        source = "SQLite replay" if candles else "Unavailable"
    stored = repository.list_candles(symbol)
    observed = datetime.fromtimestamp(int(stored[-1]["timestamp"]), timezone.utc).isoformat() if stored else utc_now()
    age = max(0.0, (datetime.now(timezone.utc) - datetime.fromisoformat(observed)).total_seconds())
    return {"symbol": symbol, "interval": "1m", "source": source, "feed_status": status,
            "observed_at": observed, "age_seconds": round(age, 1), "candles": stored}


def indicator_points(candles: list[dict[str, object]], fast: int = 5, slow: int = 12) -> list[dict[str, object]]:
    closes: list[float] = []
    points = []
    previous_fast = previous_slow = None
    for candle in candles:
        closes.append(float(candle["close"]))
        sma_fast = sum(closes[-fast:]) / fast if len(closes) >= fast else None
        sma_slow = sum(closes[-slow:]) / slow if len(closes) >= slow else None
        signal = "hold"
        if None not in (sma_fast, sma_slow, previous_fast, previous_slow):
            if previous_fast <= previous_slow and sma_fast > sma_slow:
                signal = "buy"
            elif previous_fast >= previous_slow and sma_fast < sma_slow:
                signal = "sell"
        points.append({"timestamp": candle["timestamp"], "close": candle["close"],
                       "sma_fast": round(sma_fast, 4) if sma_fast is not None else None,
                       "sma_slow": round(sma_slow, 4) if sma_slow is not None else None, "signal": signal})
        previous_fast, previous_slow = sma_fast, sma_slow
    return points


def backtest(candles: list[dict[str, object]], initial_cash: float = 10000) -> dict[str, object]:
    points = indicator_points([c for c in candles if c["complete"]])
    cash, shares, average, realized = initial_cash, 0, 0.0, 0.0
    trades, peak, max_drawdown = [], initial_cash, 0.0
    for index, point in enumerate(points[:-1]):
        execution = candles[index + 1]
        price = float(execution["open"])
        if point["signal"] == "buy" and cash >= price:
            quantity = max(1, floor((cash * 0.1) / price))
            quantity = min(quantity, floor(cash / price))
            average = ((average * shares) + price * quantity) / (shares + quantity)
            cash -= price * quantity; shares += quantity
            trades.append({"id": len(trades) + 1, "timestamp": execution["timestamp"], "side": "buy", "quantity": quantity, "price": price, "source": "backtest"})
        elif point["signal"] == "sell" and shares:
            realized += (price - average) * shares
            trades.append({"id": len(trades) + 1, "timestamp": execution["timestamp"], "side": "sell", "quantity": shares, "price": price, "source": "backtest"})
            cash += price * shares; shares = 0; average = 0
        equity = cash + shares * float(point["close"])
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, (peak - equity) / peak * 100)
    final_price = float(candles[-1]["close"]) if candles else 0
    final_equity = cash + shares * final_price
    return {"initial_cash": initial_cash, "final_equity": round(final_equity, 2),
            "return_percent": round((final_equity / initial_cash - 1) * 100, 2), "trade_count": len(trades),
            "max_drawdown_percent": round(max_drawdown, 2), "trades": trades}
