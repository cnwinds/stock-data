from __future__ import annotations

from typing import Any

import httpx


class TushareClient:
    def __init__(self, token: str, timeout: float = 20.0) -> None:
        self._token = token
        self._timeout = timeout
        self._endpoint = "https://api.tushare.pro"

    def query(self, api_name: str, params: dict[str, Any] | None = None, fields: str | None = None) -> list[dict[str, Any]]:
        payload = {
            "api_name": api_name,
            "token": self._token,
            "params": params or {},
            "fields": fields or "",
        }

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
