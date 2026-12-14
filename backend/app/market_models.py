from typing import Literal

from pydantic import BaseModel, Field


class Candle(BaseModel):
    symbol: str
    interval: str
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: int
    source: str
    received_at: str
    revision: int = 0
    complete: bool


class MarketSnapshot(BaseModel):
    symbol: str
    interval: str
    source: str
    feed_status: Literal["live", "replay", "unavailable"]
    observed_at: str
    age_seconds: float
    candles: list[Candle]


class IndicatorPoint(BaseModel):
    timestamp: int
    close: float
    sma_fast: float | None
    sma_slow: float | None
    signal: Literal["buy", "sell", "hold"]


class AccountState(BaseModel):
    cash: float
    shares: int
    market_price: float
    market_value: float
    equity: float
    realized_pnl: float
    unrealized_pnl: float


class TradeRead(BaseModel):
    id: int
    timestamp: int
    side: Literal["buy", "sell"]
    quantity: int
    price: float
    source: str


class TradingSummary(BaseModel):
    account: AccountState
    trades: list[TradeRead]


class BacktestRead(BaseModel):
    initial_cash: float
    final_equity: float
    return_percent: float
    trade_count: int
    max_drawdown_percent: float
    trades: list[TradeRead]


class DecisionRequest(BaseModel):
    execute: bool = False


class DecisionRead(BaseModel):
    action: Literal["buy", "sell", "hold"]
    explanation: str
    confidence: float = Field(ge=0, le=1)
    source: Literal["live", "mocked", "fallback"]
    checked: bool
    application_action: str
    account: AccountState


class MarketChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=500)


class MarketChatRead(BaseModel):
    reply: str
    source: Literal["live", "mocked", "fallback"]


class VisionRequest(BaseModel):
    image_data_url: str = Field(min_length=20, max_length=2_500_000)


class VisionRead(BaseModel):
    interpretation: str
    source: Literal["live", "mocked", "fallback"]
