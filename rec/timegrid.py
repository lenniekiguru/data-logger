from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
import pandas as pd
from . import config
NY = ZoneInfo('America/New_York')

def is_trading_day(d: date) -> bool:
    return d.weekday() < 5 and d.isoformat() not in config.HOLIDAYS

def close_time(d: date) -> time:
    return time(13, 0) if d.isoformat() in config.HALF_DAYS else time(16, 0)

def last_trading_days(n: int, now: datetime | None=None) -> list[date]:
    now = (now or datetime.now(timezone.utc)).astimezone(NY)
    d = now.date()
    days = []
    while len(days) < n:
        if is_trading_day(d):
            closed = datetime.combine(d, close_time(d), NY) + timedelta(minutes=15)
            if now >= closed:
                days.append(d)
        d -= timedelta(days=1)
    return sorted(days)

def previous_trading_day(d: date) -> date:
    d -= timedelta(days=1)
    while not is_trading_day(d):
        d -= timedelta(days=1)
    return d

def blocks(d: date) -> list[datetime]:
    start = datetime.combine(d, time(9, 30), NY)
    end = datetime.combine(d, close_time(d), NY)
    out, t = ([], start + timedelta(minutes=config.BLOCK_MIN))
    while t <= end:
        out.append(t.astimezone(timezone.utc))
        t += timedelta(minutes=config.BLOCK_MIN)
    return out

def session_utc(d: date) -> tuple[datetime, datetime]:
    return (datetime.combine(d, time(9, 30), NY).astimezone(timezone.utc), datetime.combine(d, close_time(d), NY).astimezone(timezone.utc))

def ns(x):
    return pd.to_datetime(x, utc=True).astype('datetime64[ns, UTC]')
