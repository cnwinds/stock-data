from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
from typing import Any, Protocol
from urllib.parse import urlparse

import clickhouse_connect
import psycopg
import redis

from services.api.app.config import Settings
from shared.models import Bar1m, DailyBar, DataStatus, Snapshot


class MarketStore(Protocol):
    def get_snapshot(self, symbol: str) -> Snapshot | None:
        ...

    def get_bars_1m(
        self,
        symbol: str,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 240,
    ) -> list[Bar1m]:
        ...

    def get_daily(
        self,
        symbol: str,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 500,
    ) -> list[DailyBar]:
        ...

    def get_status(self, symbol: str) -> DataStatus | None:
        ...

    def pro_query(self, api_name: str, params: dict[str, Any], fields: str | None) -> tuple[list[str], list[list[Any]]]:
        ...


class InMemoryStore:
    def __init__(self) -> None:
        now = datetime.now().astimezone()
        self._snapshots: dict[str, Snapshot] = {
            "000001.SZ": Snapshot(
                symbol="000001.SZ",
                price=12.34,
                volume=1_234_567,
                amount=15_246_000,
                bid1=12.33,
                ask1=12.34,
                asof_time=now,
                source="tushare",
                is_final=True,
                version=1,
            )
        }
        self._bars: dict[str, list[Bar1m]] = defaultdict(list)
        self._daily: dict[str, list[DailyBar]] = defaultdict(list)

        for idx in range(240):
            bar_time = now.replace(second=0, microsecond=0) - timedelta(minutes=239 - idx)
            self._bars["000001.SZ"].append(
                Bar1m(
                    symbol="000001.SZ",
                    bar_time=bar_time,
                    open=12.0 + idx * 0.001,
                    high=12.1 + idx * 0.001,
                    low=11.9 + idx * 0.001,
                    close=12.0 + idx * 0.001,
                    volume=10_000 + idx,
                    amount=120_000 + idx * 10,
                    source="tushare",
                    is_final=True,
                    version=1,
                )
            )

        for idx in range(120):
            day = (now - timedelta(days=120 - idx)).date()
            self._daily["000001.SZ"].append(
                DailyBar(
                    symbol="000001.SZ",
                    trade_date=datetime.combine(day, datetime.min.time(), tzinfo=now.tzinfo),
                    open=10.0 + idx * 0.02,
                    high=10.2 + idx * 0.02,
                    low=9.8 + idx * 0.02,
                    close=10.1 + idx * 0.02,
                    volume=100_000 + idx * 100,
                    amount=1_000_000 + idx * 1000,
                    adj_factor=1.0,
                    source="tushare",
                    is_final=True,
                    version=1,
                )
            )

        self._status: dict[str, DataStatus] = {
            "000001.SZ": DataStatus(
                symbol="000001.SZ",
                qmt_connected=False,
                tushare_last_sync=now - timedelta(hours=1),
                latest_snapshot_time=now,
                lag_ms=15,
                daily_finalized=True,
            )
        }

    def get_snapshot(self, symbol: str) -> Snapshot | None:
        return self._snapshots.get(symbol)

    def get_bars_1m(
        self,
        symbol: str,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 240,
    ) -> list[Bar1m]:
        bars = self._bars.get(symbol, [])
        if start is not None:
            bars = [item for item in bars if item.bar_time >= start]
        if end is not None:
            bars = [item for item in bars if item.bar_time <= end]
        return bars[-limit:]

    def get_daily(
        self,
        symbol: str,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 500,
    ) -> list[DailyBar]:
        rows = self._daily.get(symbol, [])
        if start_date is not None:
            rows = [item for item in rows if item.trade_date.date() >= start_date]
        if end_date is not None:
            rows = [item for item in rows if item.trade_date.date() <= end_date]
        return rows[-limit:]

    def get_status(self, symbol: str) -> DataStatus | None:
        return self._status.get(symbol)

    def pro_query(self, api_name: str, params: dict[str, Any], fields: str | None) -> tuple[list[str], list[list[Any]]]:
        if api_name == "daily":
            symbol = str(params.get("ts_code", "000001.SZ"))
            start_date = _parse_ymd(params.get("start_date"))
            end_date = _parse_ymd(params.get("end_date"))
            rows = self.get_daily(symbol, start_date=start_date, end_date=end_date, limit=500)

            use_fields = ["ts_code", "trade_date", "open", "high", "low", "close", "vol", "amount"]
            if fields:
                requested = [item.strip() for item in fields.split(",") if item.strip()]
                use_fields = requested or use_fields

            items = []
            for row in rows:
                row_map = {
                    "ts_code": row.symbol,
                    "trade_date": row.trade_date.strftime("%Y%m%d"),
                    "open": row.open,
                    "high": row.high,
                    "low": row.low,
                    "close": row.close,
                    "vol": row.volume,
                    "amount": row.amount,
                }
                items.append([row_map.get(field) for field in use_fields])
            return use_fields, items

        if api_name == "stock_basic":
            use_fields = ["ts_code", "symbol", "name", "exchange", "list_status"]
            rows = [["000001.SZ", "000001", "平安银行", "SZSE", "L"]]
            return use_fields, rows

        if api_name == "trade_cal":
            use_fields = ["exchange", "cal_date", "is_open"]
            today = datetime.now().strftime("%Y%m%d")
            return use_fields, [["SSE", today, "1"]]

        return ["message"], [[f"api_name={api_name} not implemented yet"]]


class HybridStore:
    """Read path backed by Redis + ClickHouse + PostgreSQL with memory fallback."""

    def __init__(self, settings: Settings) -> None:
        self._fallback = InMemoryStore()
        self._settings = settings
        self._redis: redis.Redis | None = None
        self._ch = None
        self._pg: psycopg.Connection | None = None

        self._init_redis()
        self._init_clickhouse()
        self._init_postgres()

    def _init_redis(self) -> None:
        try:
            client = redis.Redis.from_url(
                self._settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
            client.ping()
            self._redis = client
        except Exception:
            self._redis = None

    def _init_clickhouse(self) -> None:
        try:
            parsed = urlparse(self._settings.clickhouse_dsn)
            host = parsed.hostname or "localhost"
            port = parsed.port or 8123
            username = parsed.username or "default"
            password = parsed.password or ""
            database = parsed.path.lstrip("/") or "default"
            self._ch = clickhouse_connect.get_client(
                host=host,
                port=port,
                username=username,
                password=password,
                database=database,
                connect_timeout=1,
                send_receive_timeout=2,
            )
            _ = self._ch.query("select 1").result_rows
        except Exception:
            self._ch = None

    def _init_postgres(self) -> None:
        try:
            pg_dsn = self._settings.postgres_dsn.replace("postgresql+psycopg://", "postgresql://")
            self._pg = psycopg.connect(pg_dsn, autocommit=True, connect_timeout=2)
        except Exception:
            self._pg = None

    def get_snapshot(self, symbol: str) -> Snapshot | None:
        if self._redis is None:
            from_daily = self._snapshot_from_daily(symbol)
            if from_daily is not None:
                return from_daily
            return self._fallback.get_snapshot(symbol)

        data = self._redis.hgetall(f"snap:{symbol}")
        if not data:
            from_daily = self._snapshot_from_daily(symbol)
            if from_daily is not None:
                return from_daily
            return self._fallback.get_snapshot(symbol)

        asof_time = _parse_iso_ts(data.get("asof_time")) or datetime.now().astimezone()
        return Snapshot(
            symbol=symbol,
            price=float(data.get("price", 0.0)),
            volume=float(data.get("volume", 0.0)),
            amount=float(data.get("amount", 0.0)),
            bid1=_to_float_or_none(data.get("bid1")),
            ask1=_to_float_or_none(data.get("ask1")),
            asof_time=asof_time,
            source=data.get("source", "qmt"),
            is_final=data.get("is_final", "0") in {"1", "true", "True", True},
            version=int(data.get("version", 1)),
        )

    def _snapshot_from_daily(self, symbol: str) -> Snapshot | None:
        if self._ch is None:
            return None
        sql = """
        select symbol, trade_date, close, volume, amount, source, is_final, version
        from market_daily_merged
        where symbol = %(symbol)s
        order by trade_date desc
        limit 1
        """
        try:
            rows = self._ch.query(sql, parameters={"symbol": symbol}).result_rows
        except Exception:
            return None
        if not rows:
            return None

        row = rows[0]
        asof_time = datetime.combine(row[1], time(15, 0)).astimezone()
        close_price = float(row[2])
        return Snapshot(
            symbol=str(row[0]),
            price=close_price,
            volume=float(row[3]),
            amount=float(row[4]),
            bid1=close_price,
            ask1=close_price,
            asof_time=asof_time,
            source=str(row[5]),
            is_final=bool(row[6]),
            version=int(row[7]),
        )

    def get_bars_1m(
        self,
        symbol: str,
        start: datetime | None = None,
        end: datetime | None = None,
        limit: int = 240,
    ) -> list[Bar1m]:
        if self._ch is None:
            return self._fallback.get_bars_1m(symbol, start=start, end=end, limit=limit)

        sql = """
        select symbol, bar_time, open, high, low, close, volume, amount, source, is_final, version
        from market_bar_1m
        where symbol = %(symbol)s
        """
        params: dict[str, Any] = {"symbol": symbol}
        if start is not None:
            sql += " and bar_time >= %(start)s"
            params["start"] = start
        if end is not None:
            sql += " and bar_time <= %(end)s"
            params["end"] = end
        sql += " order by bar_time desc limit %(limit)s"
        params["limit"] = limit

        try:
            rows = self._ch.query(sql, parameters=params).result_rows
        except Exception:
            return self._fallback.get_bars_1m(symbol, start=start, end=end, limit=limit)

        bars: list[Bar1m] = []
        for row in rows:
            bars.append(
                Bar1m(
                    symbol=row[0],
                    bar_time=row[1],
                    open=float(row[2]),
                    high=float(row[3]),
                    low=float(row[4]),
                    close=float(row[5]),
                    volume=float(row[6]),
                    amount=float(row[7]),
                    source=str(row[8]),
                    is_final=bool(row[9]),
                    version=int(row[10]),
                )
            )
        bars.reverse()
        return bars

    def get_daily(
        self,
        symbol: str,
        start_date: date | None = None,
        end_date: date | None = None,
        limit: int = 500,
    ) -> list[DailyBar]:
        if self._ch is None:
            return self._fallback.get_daily(symbol, start_date=start_date, end_date=end_date, limit=limit)

        sql = """
        select symbol, trade_date, open, high, low, close, volume, amount, adj_factor, source, is_final, version
        from market_daily_merged
        where symbol = %(symbol)s
        """
        params: dict[str, Any] = {"symbol": symbol}
        if start_date is not None:
            sql += " and trade_date >= %(start_date)s"
            params["start_date"] = start_date
        if end_date is not None:
            sql += " and trade_date <= %(end_date)s"
            params["end_date"] = end_date
        sql += " order by trade_date desc limit %(limit)s"
        params["limit"] = limit

        try:
            rows = self._ch.query(sql, parameters=params).result_rows
        except Exception:
            return self._fallback.get_daily(symbol, start_date=start_date, end_date=end_date, limit=limit)

        items: list[DailyBar] = []
        for row in rows:
            trade_dt = datetime.combine(row[1], datetime.min.time()).astimezone()
            items.append(
                DailyBar(
                    symbol=row[0],
                    trade_date=trade_dt,
                    open=float(row[2]),
                    high=float(row[3]),
                    low=float(row[4]),
                    close=float(row[5]),
                    volume=float(row[6]),
                    amount=float(row[7]),
                    adj_factor=float(row[8]),
                    source=str(row[9]),
                    is_final=bool(row[10]),
                    version=int(row[11]),
                )
            )
        items.reverse()
        return items

    def get_status(self, symbol: str) -> DataStatus | None:
        snapshot = self.get_snapshot(symbol)
        latest_snapshot_time = snapshot.asof_time if snapshot is not None else None
        qmt_connected = False

        if self._redis is not None:
            qmt_value = self._redis.get("health:qmt_connected")
            if qmt_value is not None:
                qmt_connected = qmt_value in {"1", "true", "True"}

        tushare_last_sync: datetime | None = None
        if self._pg is not None:
            try:
                with self._pg.cursor() as cur:
                    cur.execute(
                        """
                        select watermark_ts
                        from source_checkpoint
                        where source = 'tushare' and dataset = 'daily' and symbol = %s and freq = '1d'
                        """,
                        (symbol,),
                    )
                    row = cur.fetchone()
                    if row:
                        tushare_last_sync = row[0]
            except Exception:
                tushare_last_sync = None

        daily_finalized = False
        items = self.get_daily(symbol, limit=1)
        if items:
            daily_finalized = bool(items[-1].is_final)

        lag_ms = 0
        if latest_snapshot_time is not None:
            lag_ms = max(int((datetime.now().astimezone() - latest_snapshot_time).total_seconds() * 1000), 0)

        return DataStatus(
            symbol=symbol,
            qmt_connected=qmt_connected,
            tushare_last_sync=tushare_last_sync,
            latest_snapshot_time=latest_snapshot_time,
            lag_ms=lag_ms,
            daily_finalized=daily_finalized,
        )

    def pro_query(self, api_name: str, params: dict[str, Any], fields: str | None) -> tuple[list[str], list[list[Any]]]:
        if api_name == "daily":
            symbol = str(params.get("ts_code", "000001.SZ"))
            start_date = _parse_ymd(params.get("start_date"))
            end_date = _parse_ymd(params.get("end_date"))
            rows = self.get_daily(symbol, start_date=start_date, end_date=end_date, limit=500)

            use_fields = ["ts_code", "trade_date", "open", "high", "low", "close", "vol", "amount"]
            if fields:
                requested = [item.strip() for item in fields.split(",") if item.strip()]
                use_fields = requested or use_fields

            items = []
            for row in rows:
                row_map = {
                    "ts_code": row.symbol,
                    "trade_date": row.trade_date.strftime("%Y%m%d"),
                    "open": row.open,
                    "high": row.high,
                    "low": row.low,
                    "close": row.close,
                    "vol": row.volume,
                    "amount": row.amount,
                }
                items.append([row_map.get(field) for field in use_fields])
            return use_fields, items

        if api_name == "stock_basic" and self._pg is not None:
            use_fields = ["ts_code", "symbol", "name", "exchange", "list_status"]
            try:
                with self._pg.cursor() as cur:
                    cur.execute(
                        """
                        select ts_code, split_part(ts_code, '.', 1), sec_name, exchange,
                               case when status = 'listed' then 'L' else 'D' end as list_status
                        from symbol_mapping
                        order by ts_code
                        limit 1000
                        """
                    )
                    rows = [list(item) for item in cur.fetchall()]
                return use_fields, rows
            except Exception:
                pass

        return self._fallback.pro_query(api_name, params, fields)


class RedisCacheWriter:
    """Shared helper for stream/ingest services to write redis hot keys."""

    def __init__(self, redis_url: str) -> None:
        self._client = redis.Redis.from_url(redis_url, decode_responses=True)

    def write_snapshot(self, snapshot: Snapshot) -> None:
        key = f"snap:{snapshot.symbol}"
        payload = asdict(snapshot)
        payload["asof_time"] = snapshot.asof_time.isoformat()
        payload["is_final"] = int(snapshot.is_final)
        self._client.hset(key, mapping=payload)

    def write_hot_bar(self, bar: Bar1m, max_bars: int = 240) -> None:
        key = f"bar1m:hot:{bar.symbol}"
        score = int(bar.bar_time.timestamp())
        payload = {
            "bar_time": bar.bar_time.isoformat(),
            "open": bar.open,
            "high": bar.high,
            "low": bar.low,
            "close": bar.close,
            "volume": bar.volume,
            "amount": bar.amount,
            "source": bar.source,
            "is_final": bar.is_final,
            "version": bar.version,
        }
        pipe = self._client.pipeline()
        pipe.zadd(key, {json.dumps(payload, ensure_ascii=False): score})
        pipe.zremrangebyrank(key, 0, -(max_bars + 1))
        pipe.execute()


def _parse_ymd(raw: Any) -> date | None:
    if raw in (None, ""):
        return None
    text = str(raw)
    if len(text) != 8:
        return None
    try:
        return datetime.strptime(text, "%Y%m%d").date()
    except ValueError:
        return None


def _parse_iso_ts(raw: Any) -> datetime | None:
    if raw in (None, ""):
        return None
    try:
        return datetime.fromisoformat(str(raw))
    except ValueError:
        return None


def _to_float_or_none(raw: Any) -> float | None:
    if raw in (None, "", "None"):
        return None
    return float(raw)
