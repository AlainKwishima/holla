from datetime import datetime, timedelta

import pytz
from django.conf import settings


def local_day_bounds(current=None):
    """Return naive datetime bounds for the current day in the configured local timezone."""
    zone = pytz.timezone(settings.TIME_ZONE)
    current = current or datetime.now(zone)
    if current.tzinfo is not None:
        current = current.astimezone(zone)
    start = datetime(current.year, current.month, current.day)
    end = datetime(current.year, current.month, current.day, 23, 59, 59, 999999)
    return start, end


def local_month_bounds(current=None):
    """Return naive datetime bounds for the current month in the configured local timezone."""
    zone = pytz.timezone(settings.TIME_ZONE)
    current = current or datetime.now(zone)
    if current.tzinfo is not None:
        current = current.astimezone(zone)
    start = datetime(current.year, current.month, 1)
    next_month = current.month % 12 + 1
    next_year = current.year + (1 if current.month == 12 else 0)
    end = datetime(next_year, next_month, 1) - timedelta(microseconds=1)
    return start, end
