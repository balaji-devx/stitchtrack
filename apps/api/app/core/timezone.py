from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def utc_now() -> datetime:
    """Return the current UTC timezone-aware datetime."""
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime) -> datetime:
    """Ensure a datetime object is timezone-aware and normalized to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_business_tz(tz_name: str | None = None) -> ZoneInfo:
    """Return ZoneInfo for the configured business timezone (default Asia/Kolkata)."""
    name = tz_name or get_settings().app_timezone
    return ZoneInfo(name)


def to_business_time(dt: datetime, tz_name: str | None = None) -> datetime:
    """Convert a UTC datetime to the configured business timezone."""
    return ensure_utc(dt).astimezone(get_business_tz(tz_name))
