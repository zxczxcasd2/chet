from __future__ import annotations

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def now_tz(tz_name: str) -> datetime:
    return now_utc().astimezone(ZoneInfo(tz_name))


def add_days(dt: datetime, days: int) -> datetime:
    return dt + timedelta(days=days)


def bytes_to_gb(value: int) -> float:
    return round(value / (1024**3), 2)
