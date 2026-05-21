from __future__ import annotations

import time
from typing import Any

import httpx

from src.utils.config_loader import get_feishu_config, get_env, get_settings


class FeishuAPIError(RuntimeError):
    pass


class FeishuClient:
    def __init__(self) -> None:
        self.config = get_feishu_config()
        self.base_url = get_env("FEISHU_BASE_URL", "https://open.feishu.cn").rstrip("/")
        self.app_token = self.config.get("app_token", "")
        self._tenant_access_token: str | None = None

    def get_tenant_access_token(self) -> str:
        if self._tenant_access_token:
            return self._tenant_access_token
        payload = self._request(
            "POST",
            "/open-apis/auth/v3/tenant_access_token/internal",
            json={
                "app_id": self.config.get("app_id"),
                "app_secret": self.config.get("app_secret"),
            },
            include_auth=False,
        )
        token = payload.get("tenant_access_token")
        if not token:
            raise FeishuAPIError(f"获取 tenant_access_token 失败: {payload}")
        self._tenant_access_token = token
        return token

    def list_records(self, table_id: str, page_size: int = 500) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        page_token: str | None = None
        while True:
            params = {"page_size": page_size}
            if page_token:
                params["page_token"] = page_token
            payload = self._request("GET", self._table_path(table_id, "/records"), params=params)
            data = payload.get("data", payload)
            items = data.get("items") or []
            records.extend(items)
            if not data.get("has_more"):
                break
            page_token = data.get("page_token")
        return records

    def batch_create_records(self, table_id: str, records: list[dict[str, Any]]) -> dict[str, Any]:
        self._validate_batch_size(records)
        return self._request("POST", self._table_path(table_id, "/records/batch_create"), json={"records": records})

    def update_record(self, table_id: str, record_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", self._table_path(table_id, f"/records/{record_id}"), json={"fields": fields})

    def batch_upsert(self, table_id: str, records: list[dict[str, Any]], key_fn) -> tuple[int, int]:
        existing = {key_fn(item.get("fields", {})): item for item in self.list_records(table_id)}
        create_payload: list[dict[str, Any]] = []
        updated = 0

        for record in records:
            fields = record["fields"]
            key = key_fn(fields)
            existing_record = existing.get(key)
            if existing_record is None:
                create_payload.append(record)
                continue
            self.update_record(table_id, existing_record["record_id"], fields)
            updated += 1

        created = 0
        for index in range(0, len(create_payload), 500):
            batch = create_payload[index : index + 500]
            self.batch_create_records(table_id, batch)
            created += len(batch)
        return created, updated

    def _table_path(self, table_id: str, suffix: str) -> str:
        if not self.app_token:
            raise FeishuAPIError("缺少 FEISHU_APP_TOKEN 或 config/feishu.yaml 中的 app_token。")
        return f"/open-apis/bitable/v1/apps/{self.app_token}/tables/{table_id}{suffix}"

    def _validate_batch_size(self, records: list[dict[str, Any]]) -> None:
        if len(records) > 500:
            raise FeishuAPIError("单次 batch_create 最多 500 条。")

    def _request(self, method: str, path: str, *, include_auth: bool = True, **kwargs: Any) -> dict[str, Any]:
        headers = kwargs.pop("headers", {})
        if include_auth:
            headers["Authorization"] = f"Bearer {self.get_tenant_access_token()}"
        settings = get_settings().get("sync", {})
        retries = int(settings.get("retry_times", 3))
        interval = int(settings.get("retry_interval_seconds", 3))
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                with httpx.Client(timeout=30) as client:
                    response = client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
                    response.raise_for_status()
                payload = response.json()
                if payload.get("code") not in (0, None):
                    raise FeishuAPIError(str(payload))
                return payload
            except Exception as exc:
                last_error = exc
                if attempt == retries:
                    break
                time.sleep(min(3, interval * attempt))
        raise FeishuAPIError(f"飞书 API 请求失败: {last_error}")
