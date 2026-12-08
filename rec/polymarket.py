import json
from datetime import date
import pandas as pd
from . import config, timegrid
from .net import get_json

def slug(d: date) -> str:
    return config.POLY_SLUG.format(month=d.strftime('%B').lower(), day=d.day, year=d.year)

def find_market(d: date) -> dict | None:
    evs = get_json('polymarket', config.POLY_GAMMA + '/events', {'slug': slug(d)}, rate=4) or []
    if not evs:
        return None
    ev = evs[0]
    for m in ev.get('markets') or []:
        rules = m.get('description') or ev.get('description') or ''
        text = rules.lower()
        if not ('s&p 500' in text or 'spx' in text) or 'close' not in text:
            continue
        outcomes = json.loads(m.get('outcomes') or '[]')
        tokens = json.loads(m.get('clobTokenIds') or '[]')
        if 'Up' not in outcomes or len(tokens) != len(outcomes):
            continue
        prices = json.loads(m.get('outcomePrices') or '[]')
        up = outcomes.index('Up')
        fs = m.get('feeSchedule') or {}
        try:
            fee_rate = float(fs['rate']) if m.get('feesEnabled', True) else 0.0
        except (KeyError, TypeError, ValueError):
            fee_rate = config.POLY_FEE_RATE
        return {'slug': slug(d), 'question': m.get('question'), 'rules': rules, 'fee_rate': fee_rate, 'up_token': tokens[up], 'condition_id': m.get('conditionId'), 'closed': m.get('closed'), 'final_up_price': float(prices[up]) if prices else None, 'official_close_source': 'wsj' if 'wsj' in text else 'unspecified in rules'}
    return None

def price_history(token: str, d: date, fidelity: int=config.BLOCK_MIN) -> pd.DataFrame:
    t0, t1 = timegrid.session_utc(d)
    j = get_json('polymarket', config.POLY_CLOB + '/prices-history', {'market': token, 'startTs': int(t0.timestamp()) - 3600, 'endTs': int(t1.timestamp()), 'fidelity': fidelity}, rate=4) or {}
    rows = [{'ts': pd.Timestamp(int(h['t']), unit='s', tz='UTC'), 'price': float(h['p'])} for h in j.get('history') or []]
    return pd.DataFrame(rows, columns=['ts', 'price'])

def to_blocks(df: pd.DataFrame, block_ends, shift_min: int=0) -> pd.DataFrame:
    out = pd.DataFrame({'block_end': timegrid.ns(pd.DatetimeIndex(block_ends))})
    if df.empty:
        out['price'] = None
        return out
    ts = timegrid.ns(df['ts']) - pd.Timedelta(minutes=shift_min)
    q = pd.merge_asof(out, df.assign(ts=ts).sort_values('ts'), left_on='block_end', right_on='ts', direction='backward')
    return q.drop(columns='ts')
