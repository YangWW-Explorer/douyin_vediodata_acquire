from __future__ import annotations

import json
from datetime import date
from typing import Any

from jinja2 import Environment, FileSystemLoader

from src.ai.ai_client import AIClient
from src.database.db import SessionLocal
from src.database.repository import Repository
from src.utils.config_loader import ROOT_DIR, get_settings


def generate_daily_review(target_date: date) -> dict[str, Any]:
    with SessionLocal() as session:
        repo = Repository(session)
        metrics = repo.list_recent_metrics(target_date, days=7)
        today_metrics = repo.list_metrics_by_date(target_date)
        posts = repo.list_posts()

        prompt = _build_prompt(metrics, today_metrics, posts)
        ai_result = AIClient().generate_json(prompt)
        repo.upsert_ai_review(review_date=target_date, platform="douyin", payload=ai_result)
        session.commit()
        return ai_result


def _build_prompt(metrics: list[Any], today_metrics: list[Any], posts: list[Any]) -> str:
    settings = get_settings()
    env = Environment(loader=FileSystemLoader(str(ROOT_DIR / "templates")))
    template = env.get_template("ai_review_prompt.md.j2")
    post_map = {post.post_id: post for post in posts}

    rows: list[dict[str, Any]] = []
    for metric in metrics:
        post = post_map.get(metric.post_id)
        rows.append(
            {
                "date": metric.data_date.isoformat(),
                "post_id": metric.post_id,
                "title": post.title if post else metric.post_id,
                "content_type": post.content_type if post else None,
                "topic": post.topic if post else None,
                "hook": post.hook if post else None,
                "views": metric.views,
                "cover_click_rate": metric.cover_click_rate,
                "avg_play_duration": metric.avg_play_duration,
                "completion_rate": metric.completion_rate,
                "two_sec_bounce_rate": metric.two_sec_bounce_rate,
                "five_sec_completion_rate": metric.five_sec_completion_rate,
                "rewatch_rate": metric.rewatch_rate,
                "collect_rate": metric.collect_rate,
                "follow_rate": metric.follow_rate,
                "interaction_rate": metric.interaction_rate,
            }
        )

    top_views = sorted(today_metrics, key=lambda row: row.views, reverse=True)[:5]
    top_interaction = sorted(today_metrics, key=lambda row: row.interaction_rate, reverse=True)[:5]
    low_views = sorted(today_metrics, key=lambda row: row.views)[:5]
    summary_block = {
        "recent_7_days": rows,
        "top_views": [item.post_id for item in top_views],
        "top_interaction": [item.post_id for item in top_interaction],
        "low_views": [item.post_id for item in low_views],
    }
    return template.render(
        account_positioning=settings.get("account", {}).get("positioning", ""),
        target_audience=settings.get("account", {}).get("target_audience", ""),
        recent_posts_data=json.dumps(summary_block, ensure_ascii=False, indent=2),
    )
