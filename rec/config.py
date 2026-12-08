import os

BLOCK_MIN = 5
KALSHI_API = "https://api.elections.kalshi.com/trade-api/v2"
KALSHI_ABOVE = "KXINXU"
KALSHI_RANGE = "KXINX"
KALSHI_RATE = 4.0
KALSHI_FEE_MULT_DEFAULT = 1.0
POLY_GAMMA = "https://gamma-api.polymarket.com"
POLY_CLOB = "https://clob.polymarket.com"
POLY_DATA = "https://data-api.polymarket.com"
POLY_SLUG = "spx-up-or-down-on-{month}-{day}-{year}"
POLY_SHIFT_INTERVALS = 1
POLY_FEE_RATE = 0.05

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")

HOLIDAYS = {"2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25",
            "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25"}
HALF_DAYS = {"2026-11-27", "2026-12-24"}
