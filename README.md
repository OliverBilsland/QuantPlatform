# QuantHub

All ten finance projects from the brief, unified into one platform. They
collapse into five modules because they share data and infrastructure — one
database, one analytics service, one frontend.

## The 10 projects → 5 modules

| # | Original project | Module |
|---|---|---|
| 1 | AI Stock Research Assistant | Research Hub |
| 3 | SEC Filing Analyzer | Research Hub |
| 7 | AI Financial News Summarizer | Research Hub |
| 4 | Insider Trading Tracker | Screener & Discovery |
| 9 | Hedge Fund Stock Screener | Screener & Discovery |
| 2 | Options Strategy Builder | Valuation & Strategy |
| 8 | DCF Valuation Calculator | Valuation & Strategy |
| 5 | Portfolio Risk Dashboard | Portfolio Analytics |
| 6 | Earnings Move Predictor | Portfolio Analytics |
| 10 | AI Trading Journal | Trading Journal |

## Layout

```
quanthub/
  db/schema.sql                 shared Postgres schema (all modules)
  services/analytics/           Python / FastAPI — all math + adapters + LLM
    app/
      main.py                   API routes
      modules/                  dcf, options, portfolio, screener, earnings, research
      adapters/                 edgar (+ price/news adapter interfaces)
      core/                     db pool + summary cache
    tests/                      verified against hand-calcs, numpy, textbook values
  apps/web/                     Next.js frontend (dashboards)
  docs/SETUP.md                 what you need to provide (keys, db, run steps)
```

## What's proven

Every deterministic calculation is tested against an independent reference:
- DCF → hand calculation
- Options payoffs + Black-Scholes → textbook values + put-call parity
- Portfolio risk (vol, beta, concentration) → numpy
- Screener ratios → hand calculation
- Earnings backtester → proven to find real signal and to report *no* edge on
  noise (the honest result), with walk-forward validation (no lookahead)
- EDGAR parsing → real SEC response shape
- Research caching → cache hit/miss + content-hash separation

Run them: see `docs/SETUP.md` §3.

## Honesty notes

Two modules can't be made "accurate" purely by writing correct code, and the
code is honest about it:

1. **Earnings predictor (6).** The math is correct; the *predictions* won't beat
   a naive baseline on public fundamentals, and the backtest says so. Not
   investment advice.
2. **DCF & options (8, 2).** Exact given assumptions, but a valuation is only as
   good as its inputs. Every assumption is editable and visible so "garbage in"
   is never disguised as precision.

Everything else (research summarization, screening, insider tracking, portfolio
analytics, journal) is "correct if the code and the API calls are correct," and
the code and calls are tested.

## Status

Backend: complete and tested (9 test modules, all passing). All five module
UIs are built and wired to the analytics service: DCF Valuation, Options
Builder, Screener, Portfolio Analytics, Research Hub, and Trading Journal. The
deterministic modules (Valuation, Options, Screener, Portfolio) run with sample
data and no keys; the AI modules (Research, Journal) show a clear "connect a
key" state until an Anthropic key is configured, then return live output.

Adapters built and parser-tested against documented schemas: SEC EDGAR
(filings), Tiingo (prices + news), and the Form 4 insider-transaction parser.
A seed script (`scripts/seed.py`) loads demo data with no API keys required.

What needs your keys: see `docs/SETUP.md`. The short version is an Anthropic key
plus a Postgres URL for the AI features, a free Tiingo token for prices/news,
a `SEC_USER_AGENT` string for EDGAR (no key), and Supabase keys for auth.
