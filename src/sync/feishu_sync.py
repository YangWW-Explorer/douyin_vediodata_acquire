from __future__ import annotations

from datetime import date
from typing import Any

from src.database.db import SessionLocal
from src.database.repository import Repository
from src.sync.feishu_client import FeishuClient


def sync_to_feishu(data_date: date) -> dict[str, int]:
    client = FeishuClient()
    with SessionLocal() as session:
        repo = Repository(session)
        posts = repo.list_posts()
        metrics = repo.list_metrics_by_date(data_date)
        review = repo.get_ai_review(data_date)

    config = client.config.get("tables", {})
    posts_table = config.get("posts", {}).get("table_id")
    metrics_table = config.get("metrics", {}).get("table_id")
    reviews_table = config.get("ai_reviews", {}).get("table_id")
    if not posts_table or not metrics_table or not reviews_table:
        raise RuntimeError("飞书 table_id 未配置完整。")

    posts_created, posts_updated = client.batch_upsert(
        posts_table,
        [{"fields": _post_fields(post)} for post in posts],
        key_fn=lambda fields: "|".join(
            [
                str(fields.get("平台", "")),
                str(fields.get("账号ID", "")),
                str(fields.get("作品ID", "")),
            ]
        ),
    )
    metrics_created, metrics_updated = client.batch_upsert(
        metrics_table,
        [{"fields": _metric_fields(metric, posts)} for metric in metrics],
        key_fn=lambda fields: "|".join(
            [
                str(fields.get("日期", "")),
                str(fields.get("平台", "")),
                str(fields.get("账号ID", "")),
                str(fields.get("作品ID", "")),
            ]
        ),
    )
    reviews_created = 0
    reviews_updated = 0
    if review is not None:
        reviews_created, reviews_updated = client.batch_upsert(
            reviews_table,
            [{"fields": _review_fields(review)}],
            key_fn=lambda fields: f"{fields.get('日期', '')}|{fields.get('平台', '')}",
        )

    return {
        "posts_created": posts_created,
        "posts_updated": posts_updated,
        "metrics_created": metrics_created,
        "metrics_updated": metrics_updated,
        "reviews_created": reviews_created,
        "reviews_updated": reviews_updated,
    }


def _post_fields(post: Any) -> dict[str, Any]:
    return {
        "平台": post.platform,
        "账号ID": post.account_id,
        "作品ID": post.post_id,
        "标题": post.title,
        "作品链接": post.post_url,
        "发布时间": post.publish_time.isoformat() if post.publish_time else None,
        "视频时长": post.duration,
        "封面图": post.cover_url,
        "内容类型": post.content_type,
        "选题": post.topic,
        "开头钩子": post.hook,
    }


def _metric_fields(metric: Any, posts: list[Any]) -> dict[str, Any]:
    post_map = {post.post_id: post for post in posts}
    post = post_map.get(metric.post_id)
    return {
        "日期": metric.data_date.isoformat(),
        "平台": metric.platform,
        "账号ID": metric.account_id,
        "作品ID": metric.post_id,
        "标题": post.title if post else "",
        "播放量": metric.views,
        "平均播放时长": metric.avg_play_duration,
        "封面点击率": metric.cover_click_rate,
        "点赞量": metric.likes,
        "评论量": metric.comments,
        "分享量": metric.shares,
        "收藏量": metric.collects,
        "涨粉量": metric.new_followers,
        "脱粉量": metric.unfollowers,
        "粉丝播放占比": metric.fan_view_ratio,
        "完播率": metric.completion_rate,
        "2s跳出率": metric.two_sec_bounce_rate,
        "平均播放占比": metric.avg_play_ratio,
        "5s完播率": metric.five_sec_completion_rate,
        "跳过率": metric.skip_rate,
        "回看率": metric.rewatch_rate,
        "互动数": metric.interaction_count,
        "互动率": metric.interaction_rate,
        "点赞率": metric.like_rate,
        "评论率": metric.comment_rate,
        "分享率": metric.share_rate,
        "收藏率": metric.collect_rate,
        "转粉率": metric.follow_rate,
    }


def _review_fields(review: Any) -> dict[str, Any]:
    return {
        "日期": review.review_date.isoformat(),
        "平台": review.platform,
        "整体总结": review.summary,
        "表现最好作品": review.best_posts,
        "表现最差作品": review.worst_posts,
        "关键洞察": review.insights,
        "推荐选题": review.next_topics,
        "明日动作": review.next_actions,
    }
