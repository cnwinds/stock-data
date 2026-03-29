from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlparse

import clickhouse_connect

from services.api.app.store import RedisCacheWriter
from services.stream.app.qmt_adapter import QmtQuoteEvent
from shared.models import Bar1m, Snapshot


@dataclass
class BarState:
    minute: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    amount: float


class StreamWriter:
    def __init__(self, redis_url: str, clickhouse_dsn: str) -> None:
        self._cache_writer = RedisCacheWriter(redis_url)
        parsed = urlparse(clickhouse_dsn)
        self._ch = clickhouse_connect.get_client(
            host=parsed.hostname or "localhost",
            port=parsed.port or 8123,
            username=parsed.username or "default",
            password=parsed.password or "",
            database=parsed.path.lstrip("/") or "default",
        )
        self._bar_state: dict[str, BarState] = {}

    def ingest_quote(self, event: QmtQuoteEvent) -> None:
        snapshot = Snapshot(
            symbol=event.symbol,
            price=event.price,
            volume=event.volume,
            amount=event.amount,
            bid1=event.bid1,
            ask1=event.ask1,
            asof_time=event.exch_ts,
            source="qmt",
            is_final=False,
            version=1,
        )
        self._cache_writer.write_snapshot(snapshot)
        self._write_snapshot_history(snapshot)
        self._aggregate_1m(event)

    def _write_snapshot_history(self, snapshot: Snapshot) -> None:
        self._ch.insert(
            "market_snapshot_rt",
            [[
                snapshot.symbol,
                snapshot.asof_time,
                datetime.now().astimezone(),
                snapshot.price,
                snapshot.bid1,
                snapshot.ask1,
                snapshot.volume,
                snapshot.amount,
                snapshot.source,
                int(snapshot.is_final),
                0,
                snapshot.version,
                snapshot.asof_time,
            ]],
            column_names=[
                "symbol",
                "exch_ts",
                "recv_ts",
                "price",
                "bid1",
                "ask1",
                "volume",
                "amount",
                "source",
                "is_final",
                "is_stale",
                "version",
                "asof_time",
            ],
        )

    def _aggregate_1m(self, event: QmtQuoteEvent) -> None:
        minute = event.exch_ts.replace(second=0, microsecond=0)
        state = self._bar_state.get(event.symbol)

        if state is None or state.minute != minute:
            if state is not None:
                self._flush_bar(event.symbol, state)
            self._bar_state[event.symbol] = BarState(
                minute=minute,
                open=event.price,
                high=event.price,
                low=event.price,
                close=event.price,
                volume=event.volume,
                amount=event.amount,
            )
            return

        state.high = max(state.high, event.price)
        state.low = min(state.low, event.price)
        state.close = event.price
        state.volume += event.volume
        state.amount += event.amount

    def _flush_bar(self, symbol: str, state: BarState) -> None:
        bar = Bar1m(
            symbol=symbol,
            bar_time=state.minute,
            open=state.open,
            high=state.high,
            low=state.low,
            close=state.close,
            volume=state.volume,
            amount=state.amount,
            source="qmt",
            is_final=False,
            version=1,
        )

        self._cache_writer.write_hot_bar(bar)
        self._ch.insert(
            "market_bar_1m",
            [[
                bar.symbol,
                bar.bar_time,
                bar.open,
                bar.high,
                bar.low,
                bar.close,
                bar.volume,
                bar.amount,
                bar.amount / bar.volume if bar.volume else 0,
                bar.source,
                int(bar.is_final),
                bar.version,
                datetime.now().astimezone(),
            ]],
            column_names=[
                "symbol",
                "bar_time",
                "open",
                "high",
                "low",
                "close",
                "volume",
                "amount",
                "vwap",
                "source",
                "is_final",
                "version",
                "asof_time",
            ],
        )
