from datetime import datetime, timedelta

import pytz
from django.conf import settings


def parse_datetime_range(value, *, allow_seconds=False):
    """Parse the legacy report range syntax or raise ValueError for invalid input."""
    if not isinstance(value, str):
        raise ValueError('Date range must be text.')
    parts = value.split(' - ', 1) if ' - ' in value else value.split('-', 1)
    if len(parts) != 2:
        raise ValueError('Date range must include a start and end.')
    formats = ('%d/%m/%Y %H:%M:%S', '%d/%m/%Y %H:%M') if allow_seconds else ('%d/%m/%Y %H:%M',)
    for date_format in formats:
        try:
            start, end = (datetime.strptime(part.strip(), date_format) for part in parts)
            if end < start:
                raise ValueError('Date range end must not be before its start.')
            return start, end
        except ValueError:
            continue
    raise ValueError('Date range must use DD/MM/YYYY HH:MM format.')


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
