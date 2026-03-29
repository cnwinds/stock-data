from __future__ import annotations

from services.stream.app.config import settings
from services.stream.app.qmt_adapter import MockQmtAdapter
from services.stream.app.writer import StreamWriter


class StreamRunner:
    def __init__(self) -> None:
        self._adapter = MockQmtAdapter()
        self._writer = StreamWriter(settings.redis_url, settings.clickhouse_dsn)

    def run(self) -> None:
        for event in self._adapter.stream():
            self._writer.ingest_quote(event)
