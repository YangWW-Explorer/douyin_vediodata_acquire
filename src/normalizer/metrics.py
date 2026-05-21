from __future__ import annotations

from datetime import datetime
from typing import Any


RATE_FIELDS = [
    "cover_click_rate",
    "fan_view_ratio",
    "completion_rate",
    "two_sec_bounce_rate",
    "avg_play_ratio",
    "five_sec_completion_rate",
    "skip_rate",
    "rewatch_rate",
]


def round_rate(value: float | int | None) -> float | None:
    if value is None:
        return None
    return round(float(value), 4)


def parse_datetime(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value)
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def normalize_post(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "douyin",
        "account_id": raw["account_id"],
        "post_id": str(raw.get("post_id") or raw.get("item_id") or ""),
        "title": raw.get("title") or raw.get("video_title") or "",
        "post_url": raw.get("post_url") or raw.get("share_url") or "",
        "publish_time": parse_datetime(raw.get("publish_time") or raw.get("create_time")),
        "duration": int(raw.get("duration") or 0) or None,
        "cover_url": raw.get("cover_url") or raw.get("cover") or "",
        "content_type": raw.get("content_type"),
        "topic": raw.get("topic"),
        "hook": raw.get("hook"),
    }


def normalize_metrics(raw: dict[str, Any]) -> dict[str, Any]:
    normalized: dict[str, Any] = {
        "platform": raw.get("platform", "douyin"),
        "account_id": raw["account_id"],
        "post_id": str(raw.get("post_id") or raw.get("item_id") or ""),
        "data_date": raw["data_date"],
        "views": int(raw.get("views") or raw.get("play_count") or 0),
        "avg_play_duration": raw.get("avg_play_duration"),
        "cover_click_rate": raw.get("cover_click_rate"),
        "likes": int(raw.get("likes") or raw.get("digg_count") or 0),
        "comments": int(raw.get("comments") or raw.get("comment_count") or 0),
        "shares": int(raw.get("shares") or raw.get("share_count") or 0),
        "collects": int(raw.get("collects") or raw.get("collect_count") or 0),
        "new_followers": int(raw.get("new_followers") or 0),
        "unfollowers": int(raw.get("unfollowers") or 0),
        "fan_view_ratio": raw.get("fan_view_ratio"),
        "completion_rate": raw.get("completion_rate"),
        "two_sec_bounce_rate": raw.get("two_sec_bounce_rate"),
        "avg_play_ratio": raw.get("avg_play_ratio"),
        "five_sec_completion_rate": raw.get("five_sec_completion_rate"),
        "skip_rate": raw.get("skip_rate"),
        "rewatch_rate": raw.get("rewatch_rate"),
    }
    for field in RATE_FIELDS:
        normalized[field] = round_rate(normalized.get(field))
    if normalized["avg_play_duration"] is not None:
        normalized["avg_play_duration"] = round(float(normalized["avg_play_duration"]), 2)
    return calculate_rates(normalized)


def calculate_rates(metrics: dict[str, Any]) -> dict[str, Any]:
    views = int(metrics.get("views") or 0)
    likes = int(metrics.get("likes") or 0)
    comments = int(metrics.get("comments") or 0)
    shares = int(metrics.get("shares") or 0)
    collects = int(metrics.get("collects") or 0)
    new_followers = int(metrics.get("new_followers") or 0)

    interaction_count = likes + comments + shares + collects
    metrics["interaction_count"] = interaction_count

    if views == 0:
        for field in [
            "interaction_rate",
            "like_rate",
            "comment_rate",
            "share_rate",
            "collect_rate",
            "follow_rate",
        ]:
            metrics[field] = 0.0
        return metrics

    metrics["interaction_rate"] = round(interaction_count / views, 4)
    metrics["like_rate"] = round(likes / views, 4)
    metrics["comment_rate"] = round(comments / views, 4)
    metrics["share_rate"] = round(shares / views, 4)
    metrics["collect_rate"] = round(collects / views, 4)
    metrics["follow_rate"] = round(new_followers / views, 4)
    return metrics
