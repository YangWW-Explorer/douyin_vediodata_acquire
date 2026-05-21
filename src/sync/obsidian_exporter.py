from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from statistics import mean
from typing import Any

from jinja2 import Environment, FileSystemLoader

from src.database.db import SessionLocal
from src.database.repository import Repository
from src.utils.config_loader import ROOT_DIR, get_obsidian_config


def export_daily_review(target_date: date) -> str:
    with SessionLocal() as session:
        repo = Repository(session)
        metrics = repo.list_metrics_by_date(target_date)
        posts = repo.list_posts()
        review = repo.get_ai_review(target_date)

    post_map = {post.post_id: post for post in posts}
    best_metrics = sorted(metrics, key=lambda item: (item.views, item.interaction_rate), reverse=True)[:5]
    worst_metrics = sorted(metrics, key=lambda item: (item.views, item.interaction_rate))[:5]

    env = Environment(loader=FileSystemLoader(str(ROOT_DIR / "templates")))
    template = env.get_template("daily_review.md.j2")

    content = template.render(
        date=target_date.isoformat(),
        total_views=sum(item.views for item in metrics),
        avg_play_duration=_format_number(_mean(metrics, "avg_play_duration")),
        avg_completion_rate=_format_percent(_mean(metrics, "completion_rate")),
        avg_interaction_rate=_format_percent(_mean(metrics, "interaction_rate")),
        avg_collect_rate=_format_percent(_mean(metrics, "collect_rate")),
        avg_follow_rate=_format_percent(_mean(metrics, "follow_rate")),
        best_posts=[_review_post_row(metric, post_map.get(metric.post_id)) for metric in best_metrics],
        worst_posts=[_review_post_row(metric, post_map.get(metric.post_id)) for metric in worst_metrics],
        ai_summary=review.summary if review else "暂无 AI 复盘结果",
        insights=_humanize_json(review.insights if review else None),
        next_topics=_humanize_json(review.next_topics if review else None),
        next_actions=_humanize_json(review.next_actions if review else None),
    )

    config = get_obsidian_config()
    output_dir = Path(config.get("vault_path", "./ObsidianVault")) / config.get(
        "review_dir", "200_Content/内容复盘/抖音数据复盘"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{target_date.isoformat()}_抖音数据复盘.md"
    output_path.write_text(content, encoding="utf-8")
    return str(output_path)


def _mean(rows: list[Any], field: str) -> float:
    values = [getattr(row, field) for row in rows if getattr(row, field) is not None]
    return mean(values) if values else 0.0


def _format_percent(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value * 100:.2f}%"


def _format_number(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:.2f}"


def _review_post_row(metric: Any, post: Any | None) -> dict[str, str]:
    return {
        "title": post.title if post else metric.post_id,
        "post_url": post.post_url if post else "",
        "content_type": post.content_type if post and post.content_type else "-",
        "topic": post.topic if post and post.topic else "-",
        "hook": post.hook if post and post.hook else "-",
        "views": str(metric.views),
        "cover_click_rate": _format_percent(metric.cover_click_rate),
        "avg_play_duration": _format_number(metric.avg_play_duration),
        "two_sec_bounce_rate": _format_percent(metric.two_sec_bounce_rate),
        "five_sec_completion_rate": _format_percent(metric.five_sec_completion_rate),
        "completion_rate": _format_percent(metric.completion_rate),
        "avg_play_ratio": _format_percent(metric.avg_play_ratio),
        "rewatch_rate": _format_percent(metric.rewatch_rate),
        "collect_rate": _format_percent(metric.collect_rate),
        "follow_rate": _format_percent(metric.follow_rate),
    }


def _humanize_json(value: str | None) -> str:
    if not value:
        return "-"
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return value
    if isinstance(data, list):
        lines = []
        for item in data:
            if isinstance(item, dict):
                lines.append("- " + "；".join(f"{key}: {val}" for key, val in item.items()))
            else:
                lines.append(f"- {item}")
        return "\n".join(lines)
    return json.dumps(data, ensure_ascii=False, indent=2)
