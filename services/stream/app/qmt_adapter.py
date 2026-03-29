from __future__ import annotations

import random
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Iterator


@dataclass(slots=True)
class QmtQuoteEvent:
    symbol: str
    exch_ts: datetime
    price: float
    volume: float
    amount: float
    bid1: float
    ask1: float


class MockQmtAdapter:
    """Mock QMT event source for local development.

    Replace this with actual QMT SDK integration in production.
    """

    def __init__(self, symbol: str = "000001.SZ") -> None:
        self._symbol = symbol
        self._price = 12.34

    def stream(self) -> Iterator[QmtQuoteEvent]:
        while True:
            delta = random.uniform(-0.02, 0.02)
            self._price = max(self._price + delta, 0.01)
            volume = random.uniform(1000, 5000)
            amount = self._price * volume
            ts = datetime.now().astimezone()
            yield QmtQuoteEvent(
                symbol=self._symbol,
                exch_ts=ts,
                price=round(self._price, 3),
                volume=round(volume, 3),
                amount=round(amount, 3),
                bid1=round(self._price - 0.01, 3),
                ask1=round(self._price + 0.01, 3),
            )
            time.sleep(0.2)
