from __future__ import annotations

from src.database.db import SessionLocal
from src.database.repository import Repository
from src.sync.feishu_client import FeishuClient


def sync_manual_fields_from_feishu() -> int:
    client = FeishuClient()
    posts_table = client.config.get("tables", {}).get("posts", {}).get("table_id")
    if not posts_table:
        raise RuntimeError("飞书 posts table_id 未配置。")

    records = client.list_records(posts_table)
    updated_count = 0
    with SessionLocal() as session:
        repo = Repository(session)
        for record in records:
            fields = record.get("fields", {})
            changed = repo.update_post_manual_fields(
                platform=str(fields.get("平台") or "douyin"),
                account_id=int(fields.get("账号ID")),
                post_id=str(fields.get("作品ID")),
                content_type=fields.get("内容类型"),
                topic=fields.get("选题"),
                hook=fields.get("开头钩子"),
            )
            if changed:
                updated_count += 1
        session.commit()
    return updated_count
