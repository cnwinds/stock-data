from __future__ import annotations

import json

from services.api.app.routes.health import healthz
from services.api.app.routes.market import get_bars_1m, get_daily, get_snapshot
from services.api.app.routes.meta import data_status
from services.api.app.routes.pro import pro_query
from services.api.app.schemas import ProRequest
from services.api.app.store import InMemoryStore


store = InMemoryStore()

print("=== healthz ===")
print(json.dumps(healthz(), ensure_ascii=False))

print("=== snapshot ===")
print(get_snapshot(symbol="000001.SZ", store=store).model_dump_json())

print("=== bars_1m(limit=3) ===")
print(get_bars_1m(symbol="000001.SZ", start=None, end=None, limit=3, store=store).model_dump_json())

print("=== daily(limit=2) ===")
print(get_daily(symbol="000001.SZ", start_date=None, end_date=None, limit=2, store=store).model_dump_json())

print("=== data_status ===")
print(data_status(symbol="000001.SZ", store=store).model_dump_json())

print("=== pro(daily) ===")
req = ProRequest(
    api_name="daily",
    token="demo",
    params={"ts_code": "000001.SZ", "start_date": "20260101", "end_date": "20260329"},
    fields="ts_code,trade_date,open,high,low,close,vol,amount",
)
print(pro_query(request=req, store=store).model_dump_json())
