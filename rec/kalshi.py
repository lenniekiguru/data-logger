import math
from datetime import date
import pandas as pd
from . import config, timegrid
from .net import get_json

def api(path, params=None):
    return get_json('kalshi', config.KALSHI_API + path, params, rate=config.KALSHI_RATE)

def fee_multiplier(series: str) -> float:
    s = (api(f'/series/{series}') or {}).get('series') or {}
    try:
        return float(s.get('fee_multiplier', config.KALSHI_FEE_MULT_DEFAULT))
    except (TypeError, ValueError):
        return config.KALSHI_FEE_MULT_DEFAULT

def event_ticker(series: str, d: date) -> str:
    hour = 'H1300' if d.isoformat() in config.HALF_DAYS else 'H1600'
    return f'{series}-{d:%y%b%d}'.upper() + hour

def event_markets(series: str, d: date) -> list[dict]:
    ev = event_ticker(series, d)
    for path, live in (('/markets', True), ('/historical/markets', False)):
        j = api(path, {'event_ticker': ev, 'limit': 1000}) or {}
        ms = j.get('markets') or []
        if ms:
            for m in ms:
                m['_live'] = live
            return ms
    return []

def threshold(m: dict) -> float | None:
    kind, lo = (m.get('strike_type'), m.get('floor_strike'))
    if lo is None:
        return None
    lo = float(lo)
    if kind == 'greater_or_equal':
        return round(lo, 2)
    if kind == 'greater':
        return round(math.floor(lo * 100 + 1e-06) / 100 + 0.01, 2)
    return None

def _cents_up(x):
    return math.ceil(round(float(x) * 100, 6)) / 100

def _cents_down(x):
    return math.floor(round(float(x) * 100, 6)) / 100

def bracket(m: dict) -> tuple[float, float] | None:
    kind = m.get('strike_type')
    lo, hi = (m.get('floor_strike'), m.get('cap_strike'))
    if kind == 'between' and lo is not None and (hi is not None):
        return (_cents_up(lo), _cents_down(hi))
    if kind == 'greater' and lo is not None:
        return (round(_cents_down(lo) + 0.01, 2), math.inf)
    if kind == 'greater_or_equal' and lo is not None:
        return (_cents_up(lo), math.inf)
    if kind == 'less' and hi is not None:
        return (-math.inf, round(_cents_up(hi) - 0.01, 2))
    if kind == 'less_or_equal' and hi is not None:
        return (-math.inf, _cents_down(hi))
    return None

def settled_value(m: dict) -> float | None:
    v = m.get('expiration_value')
    try:
        return float(str(v).replace(',', ''))
    except (TypeError, ValueError):
        return None

def dollars(d: dict, name: str):
    v = d.get(f'{name}_dollars')
    if v not in (None, ''):
        return float(v)
    v = d.get(name)
    if v not in (None, ''):
        return float(v) / 100
    return None

def size(d: dict, name: str):
    v = d.get(f'{name}_size_fp', d.get(f'{name}_size'))
    return None if v in (None, '') else float(v)

def _px(c, block):
    return dollars(c.get(block) or {}, 'close')

def candles(series: str, m: dict, d: date) -> pd.DataFrame:
    t0, t1 = timegrid.session_utc(d)
    params = {'start_ts': int(t0.timestamp()) - 3600, 'end_ts': int(t1.timestamp()), 'period_interval': 1, 'include_latest_before_start': 'true'}
    path = f"/series/{series}/markets/{m['ticker']}/candlesticks" if m.get('_live') else f"/historical/markets/{m['ticker']}/candlesticks"
    cs = (api(path, params) or {}).get('candlesticks') or []
    rows = []
    for c in cs:
        bid, ask = (_px(c, 'yes_bid'), _px(c, 'yes_ask'))
        if bid is not None and bid <= 0:
            bid = None
        if ask is not None and ask >= 1:
            ask = None
        vol = c.get('volume_fp', c.get('volume'))
        rows.append({'ts': pd.Timestamp(int(c['end_period_ts']), unit='s', tz='UTC'), 'bid': bid, 'ask': ask, 'volume': float(vol) if vol not in (None, '') else 0.0})
    return pd.DataFrame(rows, columns=['ts', 'bid', 'ask', 'volume'])

def to_blocks(df: pd.DataFrame, block_ends) -> pd.DataFrame:
    out = pd.DataFrame({'block_end': timegrid.ns(pd.DatetimeIndex(block_ends))})
    if df.empty:
        out['bid'] = out['ask'] = None
        out['volume'] = 0.0
        return out
    df = df.assign(ts=timegrid.ns(df['ts'])).sort_values('ts')
    q = pd.merge_asof(out, df[['ts', 'bid', 'ask']], left_on='block_end', right_on='ts', direction='backward')
    vol = df.set_index('ts')['volume']
    edges = [pd.Timestamp.min.tz_localize('UTC')] + list(out['block_end'])
    q['volume'] = [float(vol[(vol.index > a) & (vol.index <= b)].sum()) for a, b in zip(edges[:-1], edges[1:])]
    return q.drop(columns='ts')
