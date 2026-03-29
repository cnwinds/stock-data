from fastapi import APIRouter, Depends, HTTPException, Query

from services.api.app.deps import get_store
from services.api.app.schemas import DataStatusResponse
from services.api.app.store import MarketStore

router = APIRouter(prefix="/api/v1/meta", tags=["meta"])


@router.get("/data_status", response_model=DataStatusResponse)
def data_status(symbol: str = Query(...), store: MarketStore = Depends(get_store)) -> DataStatusResponse:
    status = store.get_status(symbol)
    if status is None:
        raise HTTPException(status_code=404, detail="symbol status not found")

    return DataStatusResponse(
        symbol=status.symbol,
        qmt_connected=status.qmt_connected,
        tushare_last_sync=status.tushare_last_sync,
        latest_snapshot_time=status.latest_snapshot_time,
        lag_ms=status.lag_ms,
        daily_finalized=status.daily_finalized,
    )
