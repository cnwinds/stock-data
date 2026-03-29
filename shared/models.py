from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class Snapshot:
    symbol: str
    price: float
    volume: float
    amount: float
    bid1: float | None
    ask1: float | None
    asof_time: datetime
    source: str
    is_final: bool
    version: int


@dataclass(slots=True)
class Bar1m:
    symbol: str
    bar_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    source: str
    is_final: bool
    version: int


@dataclass(slots=True)
class DailyBar:
    symbol: str
    trade_date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float
    adj_factor: float
    source: str
    is_final: bool
    version: int


@dataclass(slots=True)
class DataStatus:
    symbol: str
    qmt_connected: bool
    tushare_last_sync: datetime | None
    latest_snapshot_time: datetime | None
    lag_ms: int
    daily_finalized: bool
