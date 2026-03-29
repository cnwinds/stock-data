from __future__ import annotations

from datetime import date, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class ProRequest(BaseModel):
    api_name: str
    token: str
    params: dict[str, Any] = Field(default_factory=dict)
    fields: str | None = None


class ProData(BaseModel):
    fields: list[str]
    items: list[list[Any]]


class ProResponse(BaseModel):
    code: int = 0
    msg: str = ""
    data: ProData
    request_id: str = Field(default_factory=lambda: str(uuid4()))


class SnapshotResponse(BaseModel):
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
    lag_ms: int
    request_id: str = Field(default_factory=lambda: str(uuid4()))


class Bar1mItem(BaseModel):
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


class Bar1mResponse(BaseModel):
    symbol: str
    bars: list[Bar1mItem]
    request_id: str = Field(default_factory=lambda: str(uuid4()))


class DailyItem(BaseModel):
    trade_date: date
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


class DailyResponse(BaseModel):
    symbol: str
    items: list[DailyItem]
    request_id: str = Field(default_factory=lambda: str(uuid4()))


class DataStatusResponse(BaseModel):
    symbol: str
    qmt_connected: bool
    tushare_last_sync: datetime | None
    latest_snapshot_time: datetime | None
    lag_ms: int
    daily_finalized: bool
    request_id: str = Field(default_factory=lambda: str(uuid4()))


class ErrorResponse(BaseModel):
    code: int
    msg: str
    request_id: str = Field(default_factory=lambda: str(uuid4()))
