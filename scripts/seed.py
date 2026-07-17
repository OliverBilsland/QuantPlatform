"""Seed the database with a small set of companies and synthetic price history.

Run after loading db/schema.sql:
    python scripts/seed.py

This gives the app something to render on first run WITHOUT requiring any
external API keys — synthetic but internally consistent data. Replace it with
real adapter pulls once your PRICE_API_KEY and SEC_USER_AGENT are configured.

Reads DATABASE_URL from the environment. Idempotent: re-running upserts.
"""
from __future__ import annotations

import math
import os
import random
import sys
from datetime import date, timedelta

import psycopg


COMPANIES = [
    # ticker, name, sector, cik
    ("AAPL", "Apple Inc.",            "Tech",        "0000320193"),
    ("MSFT", "Microsoft Corp.",       "Tech",        "0000789019"),
    ("JPM",  "JPMorgan Chase & Co.",  "Financials",  "0000019617"),
    ("XOM",  "Exxon Mobil Corp.",     "Energy",      "0000034088"),
    ("UNH",  "UnitedHealth Group",    "Healthcare",  "0000731766"),
    ("NVDA", "NVIDIA Corp.",          "Tech",        "0001045810"),
]


def synth_prices(seed: int, days: int = 400, start_price: float = 100.0):
    """Generate a deterministic synthetic adjusted-close path."""
    rng = random.Random(seed)
    today = date.today()
    out = []
    price = start_price
    for i in range(days):
        d = today - timedelta(days=days - i)
        # skip weekends to look like trading days
        if d.weekday() >= 5:
            continue
        ret = rng.gauss(0.0004, 0.018)
        price *= (1 + ret)
        o = price * (1 + rng.uniform(-0.005, 0.005))
        hi = max(o, price) * (1 + rng.uniform(0, 0.01))
        lo = min(o, price) * (1 - rng.uniform(0, 0.01))
        vol = rng.randint(1_000_000, 50_000_000)
        out.append((d, o, hi, lo, price, price, vol))
    return out


def main() -> None:
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        print("DATABASE_URL not set. See docs/SETUP.md.", file=sys.stderr)
        sys.exit(1)

    with psycopg.connect(dsn) as conn:
        for seed, (ticker, name, sector, cik) in enumerate(COMPANIES):
            row = conn.execute(
                """
                INSERT INTO companies (ticker, exchange, name, sector, cik)
                VALUES (%s, 'XNAS', %s, %s, %s)
                ON CONFLICT (ticker, exchange) DO UPDATE
                  SET name = EXCLUDED.name, sector = EXCLUDED.sector, cik = EXCLUDED.cik
                RETURNING id
                """,
                (ticker, name, sector, cik),
            ).fetchone()
            company_id = row[0]

            bars = synth_prices(seed=seed, start_price=80 + seed * 40)
            with conn.cursor() as cur:
                cur.executemany(
                    """
                    INSERT INTO price_history
                      (company_id, d, open, high, low, close, adj_close, volume)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (company_id, d) DO NOTHING
                    """,
                    [(company_id, *bar) for bar in bars],
                )
            print(f"  seeded {ticker}: {len(bars)} price bars")
        conn.commit()
    print("Seed complete.")


if __name__ == "__main__":
    main()
