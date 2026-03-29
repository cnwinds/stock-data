from __future__ import annotations

from datetime import datetime

from services.ingest.app.config import settings
from services.ingest.app.tushare_client import TushareClient
from services.ingest.app.writer import IngestWriter


class IngestRunner:
    def __init__(self) -> None:
        if not settings.tushare_token:
            raise ValueError("TUSHARE_TOKEN is empty. Please set it in .env")

        self._client = TushareClient(settings.tushare_token)
        self._writer = IngestWriter(settings.postgres_dsn, settings.clickhouse_dsn, settings.redis_url)

    def sync_stock_basic(self) -> int:
        rows = self._client.query(
            "stock_basic",
            params={"exchange": "", "list_status": "L", "fields": ""},
            fields="ts_code,symbol,name,area,industry,market,list_date,delist_date,exchange",
        )

        payload = []
        for item in rows:
            payload.append(
                {
                    "ts_code": item.get("ts_code"),
                    "qmt_code": item.get("ts_code"),
                    "exchange": item.get("exchange") or "",
                    "sec_name": item.get("name") or "",
                    "list_date": _parse_date(item.get("list_date")),
                    "delist_date": _parse_date(item.get("delist_date")),
                    "status": "listed",
                }
            )

        count = self._writer.upsert_symbol_mapping(payload)
        self._writer.update_checkpoint(
            source="tushare",
            dataset="stock_basic",
            symbol="*",
            freq="na",
            watermark_ts=datetime.now().astimezone(),
        )
        return count

    def sync_daily_for_symbol(self, symbol: str, start_date: str, end_date: str) -> int:
        rows = self._client.query(
            "daily",
            params={"ts_code": symbol, "start_date": start_date, "end_date": end_date},
            fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
        )

        count = self._writer.write_daily(rows, source="tushare")
        self._writer.update_checkpoint(
            source="tushare",
            dataset="daily",
            symbol=symbol,
            freq="1d",
            watermark_ts=datetime.now().astimezone(),
        )
        return count


def _parse_date(raw: str | None):
    if not raw:
        return None
    return datetime.strptime(raw, "%Y%m%d").date()
