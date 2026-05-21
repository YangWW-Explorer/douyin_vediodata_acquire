from __future__ import annotations

from datetime import timedelta

from src.database.repository import Repository
from src.douyin.oauth import refresh_access_token
from src.utils.time_utils import now_local


def ensure_valid_access_token(repo: Repository, account_id: int) -> str:
    token = repo.get_latest_token_for_account(account_id)
    if token is None:
        raise RuntimeError(f"账号 {account_id} 尚未完成授权。")

    if token.access_token_expire_at and token.access_token_expire_at > now_local() + timedelta(minutes=5):
        return token.access_token

    if not token.refresh_token:
        repo.mark_account_reauth(account_id)
        raise RuntimeError(f"账号 {account_id} refresh_token 缺失，需要重新授权。")

    try:
        refreshed = refresh_access_token(token.refresh_token)
    except Exception as exc:
        repo.mark_account_reauth(account_id)
        raise RuntimeError(f"刷新抖音 access_token 失败，需要重新授权。{exc}") from exc

    repo.upsert_token(account_id, refreshed)
    return refreshed["access_token"]
