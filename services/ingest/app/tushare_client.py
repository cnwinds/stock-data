from __future__ import annotations

import time
from typing import Any

import httpx


class TushareClient:
    def __init__(self, token: str, timeout: float = 20.0, retries: int = 3) -> None:
        self._token = token
        self._timeout = timeout
        self._retries = retries
        self._endpoint = "https://api.tushare.pro"

    def query(self, api_name: str, params: dict[str, Any] | None = None, fields: str | None = None) -> list[dict[str, Any]]:
        payload = {
            "api_name": api_name,
            "token": self._token,
            "params": params or {},
            "fields": fields or "",
        }

        last_error: Exception | None = None
        for attempt in range(1, self._retries + 1):
            try:
                with httpx.Client(timeout=self._timeout) as client:
                    resp = client.post(self._endpoint, json=payload)
                    resp.raise_for_status()
                    body = resp.json()

                if body.get("code", -1) != 0:
                    raise RuntimeError(f"tushare api error: code={body.get('code')} msg={body.get('msg')}")

                data = body.get("data") or {}
                fields_list: list[str] = data.get("fields") or []
                items: list[list[Any]] = data.get("items") or []
                return [dict(zip(fields_list, row)) for row in items]
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt < self._retries:
                    time.sleep(min(2**attempt, 5))

        raise RuntimeError(f"tushare query failed after retries: api={api_name} err={last_error}")
