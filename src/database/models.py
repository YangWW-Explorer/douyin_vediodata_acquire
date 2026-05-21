from __future__ import annotations

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (UniqueConstraint("platform", "open_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    account_name: Mapped[str | None] = mapped_column(String(255))
    open_id: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(50), default="active")
    created_at: Mapped[str | None] = mapped_column(DateTime)
    updated_at: Mapped[str | None] = mapped_column(DateTime)


class Token(Base):
    __tablename__ = "tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[str | None] = mapped_column(Text)
    access_token_expire_at: Mapped[str | None] = mapped_column(DateTime)
    refresh_token_expire_at: Mapped[str | None] = mapped_column(DateTime)
    scope: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str | None] = mapped_column(DateTime)
    updated_at: Mapped[str | None] = mapped_column(DateTime)


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (UniqueConstraint("platform", "account_id", "post_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    post_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str | None] = mapped_column(Text)
    post_url: Mapped[str | None] = mapped_column(Text)
    publish_time: Mapped[str | None] = mapped_column(DateTime)
    duration: Mapped[int | None] = mapped_column(Integer)
    cover_url: Mapped[str | None] = mapped_column(Text)
    content_type: Mapped[str | None] = mapped_column(String(255))
    topic: Mapped[str | None] = mapped_column(String(255))
    hook: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[str | None] = mapped_column(DateTime)
    updated_at: Mapped[str | None] = mapped_column(DateTime)


class PostMetricsDaily(Base):
    __tablename__ = "post_metrics_daily"
    __table_args__ = (UniqueConstraint("platform", "account_id", "post_id", "data_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    post_id: Mapped[str] = mapped_column(String(255), nullable=False)
    data_date: Mapped[str] = mapped_column(Date, nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0)
    avg_play_duration: Mapped[float | None] = mapped_column(Float)
    cover_click_rate: Mapped[float | None] = mapped_column(Float)
    likes: Mapped[int] = mapped_column(Integer, default=0)
    comments: Mapped[int] = mapped_column(Integer, default=0)
    shares: Mapped[int] = mapped_column(Integer, default=0)
    collects: Mapped[int] = mapped_column(Integer, default=0)
    new_followers: Mapped[int] = mapped_column(Integer, default=0)
    unfollowers: Mapped[int] = mapped_column(Integer, default=0)
    fan_view_ratio: Mapped[float | None] = mapped_column(Float)
    completion_rate: Mapped[float | None] = mapped_column(Float)
    two_sec_bounce_rate: Mapped[float | None] = mapped_column(Float)
    avg_play_ratio: Mapped[float | None] = mapped_column(Float)
    five_sec_completion_rate: Mapped[float | None] = mapped_column(Float)
    skip_rate: Mapped[float | None] = mapped_column(Float)
    rewatch_rate: Mapped[float | None] = mapped_column(Float)
    interaction_count: Mapped[int] = mapped_column(Integer, default=0)
    interaction_rate: Mapped[float] = mapped_column(Float, default=0)
    like_rate: Mapped[float] = mapped_column(Float, default=0)
    comment_rate: Mapped[float] = mapped_column(Float, default=0)
    share_rate: Mapped[float] = mapped_column(Float, default=0)
    collect_rate: Mapped[float] = mapped_column(Float, default=0)
    follow_rate: Mapped[float] = mapped_column(Float, default=0)
    created_at: Mapped[str | None] = mapped_column(DateTime)
    updated_at: Mapped[str | None] = mapped_column(DateTime)


class AIReview(Base):
    __tablename__ = "ai_reviews"
    __table_args__ = (UniqueConstraint("review_date", "platform"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    review_date: Mapped[str] = mapped_column(Date, nullable=False)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)
    best_posts: Mapped[str | None] = mapped_column(Text)
    worst_posts: Mapped[str | None] = mapped_column(Text)
    insights: Mapped[str | None] = mapped_column(Text)
    next_topics: Mapped[str | None] = mapped_column(Text)
    next_actions: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[str | None] = mapped_column(DateTime)
    updated_at: Mapped[str | None] = mapped_column(DateTime)
