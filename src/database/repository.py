from __future__ import annotations

import json
from datetime import date, datetime
from typing import Any

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from src.utils.time_utils import now_local

from .models import AIReview, Account, Post, PostMetricsDaily, Token


class Repository:
    def __init__(self, session: Session):
        self.session = session

    def upsert_account(self, *, platform: str, open_id: str, account_name: str | None = None) -> Account:
        stmt = select(Account).where(and_(Account.platform == platform, Account.open_id == open_id))
        account = self.session.execute(stmt).scalar_one_or_none()
        current = now_local()
        if account is None:
            account = Account(
                platform=platform,
                open_id=open_id,
                account_name=account_name,
                created_at=current,
                updated_at=current,
            )
            self.session.add(account)
            self.session.flush()
            return account
        account.account_name = account_name or account.account_name
        account.updated_at = current
        self.session.flush()
        return account

    def get_account(self, account_id: int) -> Account | None:
        return self.session.get(Account, account_id)

    def list_accounts(self, platform: str = "douyin") -> list[Account]:
        stmt = select(Account).where(Account.platform == platform)
        return list(self.session.execute(stmt).scalars())

    def mark_account_reauth(self, account_id: int) -> None:
        account = self.get_account(account_id)
        if account:
            account.status = "reauthorization_required"
            account.updated_at = now_local()
            self.session.flush()

    def upsert_token(self, account_id: int, payload: dict[str, Any]) -> Token:
        stmt = select(Token).where(Token.account_id == account_id)
        token = self.session.execute(stmt).scalar_one_or_none()
        current = now_local()
        if token is None:
            token = Token(
                account_id=account_id,
                platform=payload.get("platform", "douyin"),
                created_at=current,
            )
            self.session.add(token)
        token.access_token = payload["access_token"]
        token.refresh_token = payload.get("refresh_token")
        token.access_token_expire_at = payload.get("access_token_expire_at")
        token.refresh_token_expire_at = payload.get("refresh_token_expire_at")
        token.scope = payload.get("scope")
        token.updated_at = current
        self.session.flush()
        return token

    def get_latest_token_for_account(self, account_id: int) -> Token | None:
        stmt = select(Token).where(Token.account_id == account_id).order_by(Token.id.desc())
        return self.session.execute(stmt).scalars().first()

    def upsert_post(self, payload: dict[str, Any]) -> Post:
        stmt = select(Post).where(
            and_(
                Post.platform == payload["platform"],
                Post.account_id == payload["account_id"],
                Post.post_id == payload["post_id"],
            )
        )
        post = self.session.execute(stmt).scalar_one_or_none()
        current = now_local()
        if post is None:
            post = Post(
                platform=payload["platform"],
                account_id=payload["account_id"],
                post_id=payload["post_id"],
                created_at=current,
            )
            self.session.add(post)

        for field in ["title", "post_url", "publish_time", "duration", "cover_url"]:
            setattr(post, field, payload.get(field))

        for field in ["content_type", "topic", "hook"]:
            value = payload.get(field)
            if value not in (None, ""):
                setattr(post, field, value)

        post.updated_at = current
        self.session.flush()
        return post

    def update_post_manual_fields(self, *, platform: str, account_id: int, post_id: str, content_type: str | None, topic: str | None, hook: str | None) -> bool:
        stmt = select(Post).where(
            and_(Post.platform == platform, Post.account_id == account_id, Post.post_id == post_id)
        )
        post = self.session.execute(stmt).scalar_one_or_none()
        if post is None:
            return False
        changed = False
        for field, value in {"content_type": content_type, "topic": topic, "hook": hook}.items():
            if value not in (None, "") and getattr(post, field) != value:
                setattr(post, field, value)
                changed = True
        if changed:
            post.updated_at = now_local()
            self.session.flush()
        return changed

    def list_posts(self, account_id: int | None = None) -> list[Post]:
        stmt = select(Post)
        if account_id is not None:
            stmt = stmt.where(Post.account_id == account_id)
        return list(self.session.execute(stmt.order_by(Post.publish_time.desc())).scalars())

    def get_post(self, platform: str, account_id: int, post_id: str) -> Post | None:
        stmt = select(Post).where(and_(Post.platform == platform, Post.account_id == account_id, Post.post_id == post_id))
        return self.session.execute(stmt).scalar_one_or_none()

    def upsert_post_metrics(self, payload: dict[str, Any]) -> PostMetricsDaily:
        stmt = select(PostMetricsDaily).where(
            and_(
                PostMetricsDaily.platform == payload["platform"],
                PostMetricsDaily.account_id == payload["account_id"],
                PostMetricsDaily.post_id == payload["post_id"],
                PostMetricsDaily.data_date == payload["data_date"],
            )
        )
        metrics = self.session.execute(stmt).scalar_one_or_none()
        current = now_local()
        if metrics is None:
            metrics = PostMetricsDaily(
                platform=payload["platform"],
                account_id=payload["account_id"],
                post_id=payload["post_id"],
                data_date=payload["data_date"],
                created_at=current,
            )
            self.session.add(metrics)

        for field, value in payload.items():
            if hasattr(metrics, field) and field not in {"id", "created_at"}:
                setattr(metrics, field, value)
        metrics.updated_at = current
        self.session.flush()
        return metrics

    def list_metrics_by_date(self, data_date: date) -> list[PostMetricsDaily]:
        stmt = select(PostMetricsDaily).where(PostMetricsDaily.data_date == data_date)
        return list(self.session.execute(stmt).scalars())

    def list_recent_metrics(self, end_date: date, days: int = 7) -> list[PostMetricsDaily]:
        start_date = end_date.fromordinal(end_date.toordinal() - days + 1)
        stmt = select(PostMetricsDaily).where(
            and_(PostMetricsDaily.data_date >= start_date, PostMetricsDaily.data_date <= end_date)
        )
        return list(self.session.execute(stmt).scalars())

    def upsert_ai_review(self, *, review_date: date, platform: str, payload: dict[str, Any]) -> AIReview:
        stmt = select(AIReview).where(and_(AIReview.review_date == review_date, AIReview.platform == platform))
        review = self.session.execute(stmt).scalar_one_or_none()
        current = now_local()
        if review is None:
            review = AIReview(review_date=review_date, platform=platform, created_at=current)
            self.session.add(review)
        review.summary = payload.get("summary")
        review.best_posts = self._to_json(payload.get("best_posts_analysis"))
        review.worst_posts = self._to_json(payload.get("worst_posts_analysis"))
        review.insights = self._to_json(payload.get("insights"))
        review.next_topics = self._to_json(payload.get("next_topics"))
        review.next_actions = self._to_json(payload.get("next_actions"))
        review.updated_at = current
        self.session.flush()
        return review

    def get_ai_review(self, review_date: date, platform: str = "douyin") -> AIReview | None:
        stmt = select(AIReview).where(and_(AIReview.review_date == review_date, AIReview.platform == platform))
        return self.session.execute(stmt).scalar_one_or_none()

    @staticmethod
    def _to_json(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return json.dumps(value, ensure_ascii=False, indent=2)
