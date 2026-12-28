from collections import defaultdict
from datetime import datetime


def parse_cdr_datetime(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=None) if value.tzinfo else value
    if not value or str(value).strip().lower() in {'false', 'none', 'null'}:
        return None
    text = str(value).strip()
    try:
        parsed = datetime.fromisoformat(text.replace('Z', '+00:00'))
        return parsed.replace(tzinfo=None) if parsed.tzinfo else parsed
    except ValueError:
        for fmt in ('%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M:%S'):
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                pass
    return None


def seconds_between(end, start, subtract=0):
    end_dt = parse_cdr_datetime(end)
    start_dt = parse_cdr_datetime(start)
    if not end_dt or not start_dt:
        return 0
    return (end_dt - start_dt).total_seconds() - (subtract or 0)


def disposition_totals(records, threshold=None):
    """Return the shape consumed by the calls statistics template."""
    grouped = defaultdict(lambda: {'ans': 0, 'abd': 0, 'total': 0, 'missed': 0, 'ooo': 0})
    for call in records:
        if threshold == 'less' and call.deviationtime >= 31:
            continue
        if threshold == 'more' and call.deviationtime <= 30:
            continue
        day = call.calldate.date().isoformat()
        disposition = (call.disposition or '').upper()
        bucket = grouped[day]
        if disposition == 'ANSWERED':
            bucket['ans'] += 1
        elif disposition in {'NO ANSWER', 'BUSY', 'ABANDONED'}:
            bucket['abd'] += 1
        elif disposition == 'OOO':
            bucket['ooo'] += 1
        else:
            bucket[disposition.lower()] = bucket.get(disposition.lower(), 0) + 1
        if disposition != 'OOO':
            bucket['total'] += 1
    return dict(grouped)


def bucket_datetime(value, minutes):
    stamp = value.replace(second=0, microsecond=0)
    return stamp.replace(minute=(stamp.minute // minutes) * minutes)


def aggregate_call_metrics(records, bucket_minutes=None):
    """Build the report statistics columns from CDR values without backend SQL casts."""
    groups = defaultdict(list)
    for call in records:
        key = call.calldate
        if bucket_minutes:
            key = bucket_datetime(key, bucket_minutes)
        groups[key].append(call)

    result = []
    for key in sorted(groups, reverse=True):
        calls = groups[key]
        wait = [int(call.waittime or 0) for call in calls]
        talk = []
        queue = []
        for call in calls:
            if call.disposition == 'ANSWERED' and call.lastapp == 'HANGUP':
                talk.append(seconds_between(call.end, call.receivetime))
            else:
                talk.append(0)
            if call.receivetime:
                queue.append(seconds_between(call.receivetime, call.queuetime))
            elif call.disposition == 'ANSWERED' and call.lastapp == 'HANGUP':
                queue.append(seconds_between(call.end, call.queuetime))
            else:
                queue.append(0)
        deviation = [int(call.deviationtime or 0) for call in calls]
        wrap = [int(call.wrapuptime or 0) for call in calls]
        result.append({
            'thehour': key,
            'avwt': sum(wait) / len(wait),
            'maxwait': max(wait),
            'minwait': min(wait),
            'ttt': sum(talk),
            'att': sum(talk) / len(talk),
            'mt': max(talk),
            'mnt': min(talk),
            'tqt': sum(queue),
            'aqt': sum(queue) / len(queue),
            'mqt': max(queue),
            'mnqt': min(queue),
            'adt': sum(deviation) / len(deviation),
            'mdt': min(deviation),
            'md': max(deviation),
            'awt': sum(wrap) / len(wrap),
            'mwt': min(wrap),
            'mw': max(wrap),
        })
    return result
