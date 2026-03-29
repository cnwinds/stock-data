from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Query

from services.api.app.deps import get_store
from services.api.app.schemas import Bar1mItem, Bar1mResponse, DailyItem, DailyResponse, SnapshotResponse
from services.api.app.store import MarketStore

router = APIRouter(prefix="/api/v1/market", tags=["market"])


@router.get("/snapshot", response_model=SnapshotResponse)
def get_snapshot(symbol: str = Query(...), store: MarketStore = Depends(get_store)) -> SnapshotResponse:
    item = store.get_snapshot(symbol)
    if item is None:
        raise HTTPException(status_code=404, detail="symbol snapshot not found")

    lag_ms = max(int((datetime.now().astimezone() - item.asof_time).total_seconds() * 1000), 0)
    return SnapshotResponse(
        symbol=item.symbol,
        price=item.price,
        volume=item.volume,
        amount=item.amount,
        bid1=item.bid1,
        ask1=item.ask1,
        asof_time=item.asof_time,
        source=item.source,
        is_final=item.is_final,
        version=item.version,
        lag_ms=lag_ms,
    )


@router.get("/bars/1m", response_model=Bar1mResponse)
def get_bars_1m(
    symbol: str = Query(...),
    start: str | None = Query(default=None),
    end: str | None = Query(default=None),
    limit: int = Query(default=240, ge=1, le=5000),
    store: MarketStore = Depends(get_store),
) -> Bar1mResponse:
    start_dt = _parse_iso_datetime(start)
    end_dt = _parse_iso_datetime(end)
    bars = store.get_bars_1m(symbol=symbol, start=start_dt, end=end_dt, limit=limit)
    return Bar1mResponse(
        symbol=symbol,
        bars=[
            Bar1mItem(
                bar_time=item.bar_time,
                open=item.open,
                high=item.high,
                low=item.low,
                close=item.close,
                volume=item.volume,
                amount=item.amount,
                source=item.source,
                is_final=item.is_final,
                version=item.version,
            )
            for item in bars
        ],
    )


@router.get("/daily", response_model=DailyResponse)
def get_daily(
    symbol: str = Query(...),
    start_date: str | None = Query(default=None, description="YYYYMMDD"),
    end_date: str | None = Query(default=None, description="YYYYMMDD"),
    limit: int = Query(default=500, ge=1, le=5000),
    store: MarketStore = Depends(get_store),
) -> DailyResponse:
    start_day = _parse_yyyymmdd(start_date)
    end_day = _parse_yyyymmdd(end_date)
    rows = store.get_daily(symbol=symbol, start_date=start_day, end_date=end_day, limit=limit)

    return DailyResponse(
        symbol=symbol,
        items=[
            DailyItem(
                trade_date=item.trade_date.date(),
                open=item.open,
                high=item.high,
                low=item.low,
                close=item.close,
                volume=item.volume,
                amount=item.amount,
                adj_factor=item.adj_factor,
                source=item.source,
                is_final=item.is_final,
                version=item.version,
            )
            for item in rows
        ],
    )


def _parse_iso_datetime(raw: str | None) -> datetime | None:
    if raw in (None, ""):
        return None
    try:
        return datetime.fromisoformat(raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"invalid datetime format: {raw}") from exc


def _parse_yyyymmdd(raw: str | None) -> date | None:
    if raw in (None, ""):
        return None
    try:
        return datetime.strptime(raw, "%Y%m%d").date()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"invalid yyyymmdd date: {raw}") from exc
