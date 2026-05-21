from __future__ import annotations

import time
from datetime import date
from typing import Any

import httpx

from src.utils.config_loader import get_env, get_settings


class DouyinAPIError(RuntimeError):
    pass


def _base_url() -> str:
    return get_env("DOUYIN_OPEN_API_BASE", "https://open.douyin.com").rstrip("/")


def fetch_user_videos(access_token: str, open_id: str) -> list[dict[str, Any]]:
    payload = _request_with_retry(
        "GET",
        "/video/list/",
        params={"open_id": open_id, "access_token": access_token},
    )
    return payload.get("list") or payload.get("videos") or payload.get("data", {}).get("list") or []


def fetch_video_metrics(access_token: str, open_id: str, item_ids: list[str], data_date: date) -> list[dict[str, Any]]:
    if not item_ids:
        return []
    payload = _request_with_retry(
        "POST",
        "/video/data/",
        json={"open_id": open_id, "item_ids": item_ids, "date": data_date.isoformat()},
        headers={"access-token": access_token},
    )
    rows = payload.get("list") or payload.get("data", {}).get("list") or payload.get("metrics") or []
    return [{**row, "data_date": data_date} for row in rows]


def _request_with_retry(method: str, path: str, **kwargs: Any) -> dict[str, Any]:
    settings = get_settings().get("sync", {})
    retries = int(settings.get("retry_times", 3))
    interval = int(settings.get("retry_interval_seconds", 3))
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            with httpx.Client(timeout=30) as client:
                response = client.request(method, f"{_base_url()}{path}", **kwargs)
                response.raise_for_status()
            payload = response.json()
            if payload.get("error_code") or payload.get("code") not in (None, 0):
                raise DouyinAPIError(str(payload))
            return payload.get("data") or payload
        except Exception as exc:
            last_error = exc
            if attempt == retries:
                break
            time.sleep(interval * attempt)
    raise DouyinAPIError(f"抖音 API 请求失败: {last_error}")
