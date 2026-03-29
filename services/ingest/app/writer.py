from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import clickhouse_connect
import psycopg
import redis


class IngestWriter:
    def __init__(self, postgres_dsn: str, clickhouse_dsn: str, redis_url: str) -> None:
        pg_dsn = postgres_dsn.replace("postgresql+psycopg://", "postgresql://")
        self._pg = psycopg.connect(pg_dsn, autocommit=True)
        self._redis = redis.Redis.from_url(redis_url, decode_responses=True)

        parsed = urlparse(clickhouse_dsn)
        self._ch = clickhouse_connect.get_client(
            host=parsed.hostname or "localhost",
            port=parsed.port or 8123,
            username=parsed.username or "default",
            password=parsed.password or "",
            database=parsed.path.lstrip("/") or "default",
        )

    def upsert_symbol_mapping(self, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0

        sql = """
        insert into symbol_mapping(ts_code, qmt_code, exchange, sec_name, list_date, delist_date, status, updated_at)
        values (%(ts_code)s, %(qmt_code)s, %(exchange)s, %(sec_name)s, %(list_date)s, %(delist_date)s, %(status)s, now())
        on conflict (ts_code) do update set
          qmt_code = excluded.qmt_code,
          exchange = excluded.exchange,
          sec_name = excluded.sec_name,
          list_date = excluded.list_date,
          delist_date = excluded.delist_date,
          status = excluded.status,
          updated_at = now();
        """

        with self._pg.cursor() as cur:
            cur.executemany(sql, rows)

        return len(rows)

    def write_daily(self, rows: list[dict[str, Any]], source: str = "tushare") -> int:
        if not rows:
            return 0

        payload = []
        for item in rows:
            payload.append(
                [
                    item["ts_code"],
                    datetime.strptime(str(item["trade_date"]), "%Y%m%d").date(),
                    float(item.get("open") or 0),
                    float(item.get("high") or 0),
                    float(item.get("low") or 0),
                    float(item.get("close") or 0),
                    float(item.get("pre_close") or 0),
                    float(item.get("change") or 0),
                    float(item.get("pct_chg") or 0),
                    float(item.get("vol") or 0),
                    float(item.get("amount") or 0),
                    float(item.get("adj_factor") or 1.0),
                    source,
                    1,
                    1,
                    datetime.now(),
                ]
            )

        self._ch.insert(
            "market_daily_merged",
            payload,
            column_names=[
                "symbol",
                "trade_date",
                "open",
                "high",
                "low",
                "close",
                "pre_close",
                "change",
                "pct_chg",
                "volume",
                "amount",
                "adj_factor",
                "source",
                "is_final",
                "version",
                "asof_time",
            ],
        )
        return len(payload)

    def update_checkpoint(
        self,
        source: str,
        dataset: str,
        symbol: str,
        freq: str,
        watermark_ts: datetime,
        status: str = "ok",
        last_error: str | None = None,
    ) -> None:
        sql = """
        insert into source_checkpoint(source, dataset, symbol, freq, watermark_ts, status, last_error, updated_at)
        values (%s, %s, %s, %s, %s, %s, %s, now())
        on conflict (source, dataset, symbol, freq) do update set
          watermark_ts = excluded.watermark_ts,
          status = excluded.status,
          last_error = excluded.last_error,
          updated_at = now();
        """
        with self._pg.cursor() as cur:
            cur.execute(sql, (source, dataset, symbol, freq, watermark_ts, status, last_error))

    def write_snapshot_cache(self, symbol: str, payload: dict[str, Any]) -> None:
        self._redis.hset(f"snap:{symbol}", mapping=payload)
