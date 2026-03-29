from __future__ import annotations

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from services.ingest.app.config import settings
from services.ingest.app.tushare_client import TushareClient
from services.ingest.app.writer import IngestWriter


class IngestRunner:
    def __init__(self) -> None:
        if not settings.tushare_token:
            raise ValueError("TUSHARE_TOKEN is empty. Please set it in .env")

        self._client = TushareClient(settings.tushare_token)
        self._writer = IngestWriter(settings.postgres_dsn, settings.clickhouse_dsn, settings.redis_url)
        self._tz = ZoneInfo(settings.timezone)

    def mark_qmt_unavailable(self) -> None:
        self._writer.mark_qmt_disconnected()

    def sync_stock_basic(self) -> int:
        rows = self._client.query(
            "stock_basic",
            params={"exchange": "", "list_status": "L"},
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
            watermark_ts=datetime.now(self._tz),
        )
        return count

    def get_open_trade_dates(self, start_date: str, end_date: str) -> list[str]:
        rows = self._client.query(
            "trade_cal",
            params={"exchange": "SSE", "start_date": start_date, "end_date": end_date},
            fields="exchange,cal_date,is_open,pretrade_date",
        )
        dates = [str(item.get("cal_date")) for item in rows if str(item.get("is_open")) in {"1", "Y", "y", "true", "True"}]
        return sorted(dates)

    def get_daily_checkpoint_date(self) -> date | None:
        checkpoint = self._writer.get_checkpoint("tushare", "daily_all", "*", "1d")
        if checkpoint is None:
            return None
        return checkpoint.astimezone(self._tz).date()

    def sync_daily_by_trade_date(self, trade_date: str, publish_snapshot: bool = False) -> int:
        daily_rows = self._client.query(
            "daily",
            params={"trade_date": trade_date},
            fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
        )
        if not daily_rows:
            self._writer.update_checkpoint(
                source="tushare",
                dataset="daily_all",
                symbol="*",
                freq="1d",
                watermark_ts=self._trade_date_eod(trade_date),
                status="ok",
            )
            return 0

        try:
            adj_rows = self._client.query(
                "adj_factor",
                params={"trade_date": trade_date},
                fields="ts_code,trade_date,adj_factor",
            )
            adj_map = {str(item.get("ts_code")): float(item.get("adj_factor") or 1.0) for item in adj_rows}
        except Exception:  # noqa: BLE001
            adj_map = {}

        for item in daily_rows:
            item["adj_factor"] = adj_map.get(str(item.get("ts_code")), 1.0)

        count = self._writer.write_daily(daily_rows, source="tushare")
        self._writer.update_checkpoint(
            source="tushare",
            dataset="daily_all",
            symbol="*",
            freq="1d",
            watermark_ts=self._trade_date_eod(trade_date),
            status="ok",
        )

        if publish_snapshot:
            self._writer.write_snapshot_cache_from_daily(daily_rows)

        return count

    def bootstrap_catch_up(self, batch_days: int | None = None, window_days: int | None = None) -> dict[str, int | str]:
        batch_size = batch_days or settings.bootstrap_batch_days
        window = window_days or settings.bootstrap_window_days

        checkpoint = self.get_daily_checkpoint_date()
        if checkpoint is None:
            start = datetime.strptime(settings.history_start_date, "%Y%m%d").date()
        else:
            start = checkpoint + timedelta(days=1)

        today = datetime.now(self._tz).date()
        if start > today:
            return {"processed_days": 0, "processed_rows": 0, "status": "up_to_date"}

        end = min(today, start + timedelta(days=window))
        trade_dates = self.get_open_trade_dates(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))
        if not trade_dates:
            return {"processed_days": 0, "processed_rows": 0, "status": "no_open_day"}

        processed_days = 0
        processed_rows = 0
        for trade_date in trade_dates[:batch_size]:
            processed_rows += self.sync_daily_by_trade_date(trade_date, publish_snapshot=False)
            processed_days += 1

        return {
            "processed_days": processed_days,
            "processed_rows": processed_rows,
            "last_trade_date": trade_dates[min(processed_days, len(trade_dates)) - 1],
            "status": "running",
        }

    def refresh_recent_daily(self, lookback_days: int | None = None) -> dict[str, int | str]:
        lookback = lookback_days or settings.refresh_lookback_days
        today = datetime.now(self._tz).date()
        start = (today - timedelta(days=max(lookback * 2, 15))).strftime("%Y%m%d")
        end = today.strftime("%Y%m%d")

        trade_dates = self.get_open_trade_dates(start, end)
        if not trade_dates:
            return {"processed_days": 0, "processed_rows": 0, "status": "no_open_day"}

        latest_trade_date = trade_dates[-1]
        processed_rows = 0
        for trade_date in trade_dates:
            processed_rows += self.sync_daily_by_trade_date(
                trade_date,
                publish_snapshot=(trade_date == latest_trade_date),
            )

        return {
            "processed_days": len(trade_dates),
            "processed_rows": processed_rows,
            "latest_trade_date": latest_trade_date,
            "status": "ok",
        }

    def sync_daily_for_symbol(self, symbol: str, start_date: str, end_date: str) -> int:
        rows = self._client.query(
            "daily",
            params={"ts_code": symbol, "start_date": start_date, "end_date": end_date},
            fields="ts_code,trade_date,open,high,low,close,pre_close,change,pct_chg,vol,amount",
        )
        count = self._writer.write_daily(rows, source="tushare")
        self._writer.update_checkpoint(
            source="tushare",
            dataset="daily_symbol",
            symbol=symbol,
            freq="1d",
            watermark_ts=datetime.now(self._tz),
        )
        return count

    def _trade_date_eod(self, trade_date: str) -> datetime:
        day = datetime.strptime(trade_date, "%Y%m%d").date()
        return datetime.combine(day, time(15, 0), tzinfo=self._tz)


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    return datetime.strptime(raw, "%Y%m%d").date()
