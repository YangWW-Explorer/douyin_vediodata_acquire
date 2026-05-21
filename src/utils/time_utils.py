from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from .config_loader import get_settings


def get_timezone() -> ZoneInfo:
    timezone_name = get_settings().get("app", {}).get("timezone", "Asia/Shanghai")
    return ZoneInfo(timezone_name)


def now_local() -> datetime:
    return datetime.now(get_timezone())


def today_str() -> str:
    return now_local().date().isoformat()


def parse_date(value: str | None) -> date:
    if not value:
        return now_local().date()
    return date.fromisoformat(value)


def iso_datetime(value: datetime | None = None) -> str:
    return (value or now_local()).isoformat()


def days_ago(base: date, days: int) -> date:
    return base - timedelta(days=days)
