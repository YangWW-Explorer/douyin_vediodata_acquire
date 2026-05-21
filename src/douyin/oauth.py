from __future__ import annotations

from datetime import timedelta
from typing import Any
from urllib.parse import urlencode

import httpx

from src.utils.config_loader import get_env
from src.utils.time_utils import now_local


class DouyinOAuthError(RuntimeError):
    pass


def _base_url() -> str:
    return get_env("DOUYIN_OPEN_API_BASE", "https://open.douyin.com").rstrip("/")


def build_auth_url(state: str = "douyin-review-assistant") -> str:
    client_key = get_env("DOUYIN_CLIENT_KEY")
    redirect_uri = get_env("DOUYIN_REDIRECT_URI", "http://localhost:8000/douyin/callback")
    if not client_key:
        raise DouyinOAuthError("缺少 DOUYIN_CLIENT_KEY 配置。")
    query = urlencode(
        {
            "client_key": client_key,
            "response_type": "code",
            "scope": "user_info,video.list,video.data",
            "redirect_uri": redirect_uri,
            "state": state,
        }
    )
    return f"{_base_url()}/platform/oauth/connect/?{query}"


def exchange_code_for_token(code: str) -> dict[str, Any]:
    payload = _post_token("/oauth/access_token/", {"code": code, "grant_type": "authorization_code"})
    return _normalize_token_payload(payload)


def refresh_access_token(refresh_token: str) -> dict[str, Any]:
    payload = _post_token("/oauth/refresh_token/", {"refresh_token": refresh_token, "grant_type": "refresh_token"})
    return _normalize_token_payload(payload)


def _post_token(path: str, data: dict[str, Any]) -> dict[str, Any]:
    client_key = get_env("DOUYIN_CLIENT_KEY")
    client_secret = get_env("DOUYIN_CLIENT_SECRET")
    if not client_key or not client_secret:
        raise DouyinOAuthError("缺少抖音 OAuth 配置，请检查 .env。")

    data = {**data, "client_key": client_key, "client_secret": client_secret}
    with httpx.Client(timeout=30) as client:
        response = client.post(f"{_base_url()}{path}", data=data)
        response.raise_for_status()
    payload = response.json()
    if payload.get("message") not in (None, "success") and payload.get("data") is None:
        raise DouyinOAuthError(f"抖音 OAuth 请求失败: {payload}")
    return payload.get("data") or payload


def _normalize_token_payload(payload: dict[str, Any]) -> dict[str, Any]:
    current = now_local()
    access_expires_in = int(payload.get("expires_in") or payload.get("access_token_expires_in") or 0)
    refresh_expires_in = int(payload.get("refresh_expires_in") or payload.get("refresh_token_expires_in") or 0)
    return {
        "platform": "douyin",
        "open_id": payload.get("open_id") or payload.get("openid") or "",
        "scope": payload.get("scope"),
        "access_token": payload.get("access_token"),
        "refresh_token": payload.get("refresh_token"),
        "access_token_expire_at": current + timedelta(seconds=access_expires_in) if access_expires_in else None,
        "refresh_token_expire_at": current + timedelta(seconds=refresh_expires_in) if refresh_expires_in else None,
    }
