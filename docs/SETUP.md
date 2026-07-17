# QuantHub — Setup

This is the one document that tells you what *you* need to provide. Nothing in
the codebase ever falls back to fake data; if a key is missing, the relevant
endpoint returns a clear error instead of a made-up number.

## 1. What you need to provide

### Required for the research/AI features (projects 1, 3, 7, 10)
| Env var | What it is | Where to get it |
|---|---|---|
| `ANTHROPIC_API_KEY` | LLM for summaries, bull/bear, trade review | console.anthropic.com |
| `DATABASE_URL` | Postgres connection string | Supabase project settings, or local Postgres |

### Required for SEC data (projects 3, 4, 9)
| Env var | What it is | Notes |
|---|---|---|
| `SEC_USER_AGENT` | Contact string SEC requires | Format: `"QuantHub your-email@domain.com"`. **No API key needed** — EDGAR is free, but the User-Agent is mandatory and requests without it get blocked. |

### Required for prices & news (projects 5, 6, 7)
The platform uses Tiingo for both prices and news, so you need only ONE
market-data key. Tiingo has a free tier (50 symbols/hour) that's plenty for
getting started.
| Env var | What it is | Where to get it |
|---|---|---|
| `PRICE_API_KEY` | Tiingo API token (prices + news) | tiingo.com — free signup, token at tiingo.com/account/api/token |

(The adapters are written against Tiingo's documented schema. If you prefer
another provider, the adapter interface in `app/adapters/base.py` makes swapping
straightforward.)

### Required for auth & frontend (all user-facing modules)
| Env var | What it is |
|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Supabase anon/public key |
| `NEXT_PUBLIC_ANALYTICS_URL` | URL of the FastAPI service, e.g. http://localhost:8000 |

Copy `.env.example` to `.env` and fill these in.

## 2. Database

```bash
# Point psql at your DATABASE_URL and load the schema
psql "$DATABASE_URL" -f db/schema.sql
```

If you use Supabase, run `db/schema.sql` in the SQL editor. The schema is plain
Postgres and uses no Supabase-specific features except that `portfolios.user_id`
and `trades.user_id` are meant to match `auth.users.id`.

### Seed demo data (optional, no API keys needed)

To get something on screen before wiring up real data feeds:
```bash
DATABASE_URL=... python scripts/seed.py
```
This loads 6 companies with synthetic-but-consistent price history. Replace it
with real Tiingo pulls once `PRICE_API_KEY` is set.

## 3. Analytics service (Python / FastAPI)

```bash
cd services/analytics
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Verify it's up: `curl localhost:8000/health` → `{"status":"ok"}`

Run the test suite (no keys or network needed — pure math + parsing):
```bash
python tests/test_dcf.py
python tests/test_options.py
python tests/test_portfolio.py
python tests/test_screener.py
python tests/test_earnings.py
python tests/test_research.py
python tests/test_edgar_parse.py
```

## 4. Frontend (Next.js)

```bash
cd apps/web
npm install
npm run dev    # http://localhost:3000
```

## What's verified vs. what needs your environment

**Verified here, no setup needed to trust:** all the finance math (DCF, options
payoffs + Black-Scholes, portfolio risk, screener ratios), the earnings
backtester's honesty (finds signal when present, reports none on noise), the
EDGAR response parsing, and the research-layer caching logic. Tests prove these.

**Needs your environment to run:** anything touching the network or a real key —
live EDGAR fetches, price/news pulls, actual LLM calls, the database. These are
written against documented schemas; first run in your environment confirms the
live wiring. If a provider changed its response format, the adapter raises
loudly rather than returning wrong data.

## A note on the earnings predictor (project 6)

It is built honestly. On public fundamentals alone it will likely land close to
the naive baseline (always-guess-the-majority-class), and the backtest report
says so out loud. That is the correct real-world result, not a bug — markets
price consensus efficiently. The project's value is demonstrating you measured
it without lookahead bias and compared against a baseline. Don't trade on it.
