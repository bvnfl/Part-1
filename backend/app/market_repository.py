import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


class MarketRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS market_observations (
                    symbol TEXT NOT NULL, interval TEXT NOT NULL, timestamp INTEGER NOT NULL,
                    open REAL NOT NULL, high REAL NOT NULL, low REAL NOT NULL, close REAL NOT NULL,
                    volume INTEGER NOT NULL, source TEXT NOT NULL, received_at TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0, complete INTEGER NOT NULL,
                    PRIMARY KEY (symbol, interval, timestamp)
                );
                CREATE TABLE IF NOT EXISTS simulated_account (
                    id INTEGER PRIMARY KEY CHECK (id = 1), cash REAL NOT NULL,
                    shares INTEGER NOT NULL, average_cost REAL NOT NULL, realized_pnl REAL NOT NULL
                );
                INSERT OR IGNORE INTO simulated_account (id, cash, shares, average_cost, realized_pnl)
                VALUES (1, 10000, 0, 0, 0);
                CREATE TABLE IF NOT EXISTS simulated_trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp INTEGER NOT NULL,
                    side TEXT NOT NULL CHECK (side IN ('buy', 'sell')), quantity INTEGER NOT NULL,
                    price REAL NOT NULL, source TEXT NOT NULL
                );
            """)

    def upsert_candles(self, candles: list[dict[str, object]]) -> dict[str, int]:
        inserted = revised = duplicates = 0
        with self._connect() as connection:
            for candle in candles:
                key = (candle["symbol"], candle["interval"], candle["timestamp"])
                current = connection.execute(
                    "SELECT open, high, low, close, volume, complete, revision FROM market_observations WHERE symbol=? AND interval=? AND timestamp=?",
                    key,
                ).fetchone()
                values = tuple(candle[name] for name in ("open", "high", "low", "close", "volume")) + (int(bool(candle["complete"])),)
                if current is None:
                    connection.execute(
                        "INSERT INTO market_observations VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
                        key + values[:5] + (candle["source"], candle["received_at"], values[5]),
                    )
                    inserted += 1
                elif tuple(current[name] for name in ("open", "high", "low", "close", "volume", "complete")) != values:
                    connection.execute(
                        "UPDATE market_observations SET open=?, high=?, low=?, close=?, volume=?, source=?, received_at=?, revision=?, complete=? WHERE symbol=? AND interval=? AND timestamp=?",
                        values[:5] + (candle["source"], candle["received_at"], current["revision"] + 1, values[5]) + key,
                    )
                    revised += 1
                else:
                    duplicates += 1
        return {"inserted": inserted, "revised": revised, "duplicates": duplicates}

    def list_candles(self, symbol: str = "AAPL", interval: str = "1m", limit: int = 120) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM market_observations WHERE symbol=? AND interval=? ORDER BY timestamp DESC LIMIT ?",
                (symbol, interval, limit),
            ).fetchall()
        return [dict(row) | {"complete": bool(row["complete"])} for row in reversed(rows)]

    def account(self, price: float) -> dict[str, object]:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM simulated_account WHERE id=1").fetchone()
        market_value = row["shares"] * price
        unrealized = (price - row["average_cost"]) * row["shares"]
        return {"cash": round(row["cash"], 2), "shares": row["shares"], "market_price": round(price, 2),
                "market_value": round(market_value, 2), "equity": round(row["cash"] + market_value, 2),
                "realized_pnl": round(row["realized_pnl"], 2), "unrealized_pnl": round(unrealized, 2)}

    def execute(self, side: str, price: float, timestamp: int, source: str, quantity: int = 1) -> bool:
        with self._connect() as connection:
            account = connection.execute("SELECT * FROM simulated_account WHERE id=1").fetchone()
            if side == "buy" and account["cash"] >= price * quantity:
                new_shares = account["shares"] + quantity
                average = ((account["average_cost"] * account["shares"]) + price * quantity) / new_shares
                connection.execute("UPDATE simulated_account SET cash=?, shares=?, average_cost=? WHERE id=1",
                                   (account["cash"] - price * quantity, new_shares, average))
            elif side == "sell" and account["shares"] >= quantity:
                realized = account["realized_pnl"] + (price - account["average_cost"]) * quantity
                new_shares = account["shares"] - quantity
                connection.execute("UPDATE simulated_account SET cash=?, shares=?, average_cost=?, realized_pnl=? WHERE id=1",
                                   (account["cash"] + price * quantity, new_shares, 0 if new_shares == 0 else account["average_cost"], realized))
            else:
                return False
            connection.execute("INSERT INTO simulated_trades (timestamp, side, quantity, price, source) VALUES (?, ?, ?, ?, ?)",
                               (timestamp, side, quantity, price, source))
        return True

    def trades(self) -> list[dict[str, object]]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM simulated_trades ORDER BY id DESC LIMIT 100").fetchall()
        return [dict(row) for row in rows]
