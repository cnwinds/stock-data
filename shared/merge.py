from __future__ import annotations

from dataclasses import replace
from datetime import date

from shared.models import DailyBar


class MergeEngine:
    """Apply source precedence for market data fusion.

    Rules:
    - For historical dates (< today), Tushare is authoritative final value.
    - For today, QMT can be served as provisional until Tushare arrives.
    """

    @staticmethod
    def merge_daily(today: date, existing: DailyBar | None, incoming: DailyBar) -> DailyBar:
        if incoming.trade_date.date() < today:
            if incoming.source == "tushare":
                return replace(incoming, is_final=True)
            if existing is not None:
                return existing
            return incoming

        if incoming.source == "tushare":
            if existing is None:
                return replace(incoming, is_final=True)
            return replace(incoming, is_final=True, version=max(existing.version + 1, incoming.version))

        # today + qmt
        if existing is None:
            return replace(incoming, is_final=False)
        if existing.source == "tushare" and existing.is_final:
            return existing
        return replace(incoming, is_final=False, version=max(existing.version + 1, incoming.version))
