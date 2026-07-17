"""QuantHub analytics service.

FastAPI app exposing the deterministic finance modules and the LLM-backed
research endpoints. The Next.js frontend calls these routes; this service owns
all the math and all the external-data adapters.

Run:  uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.modules import dcf, options, portfolio, screener
from app.modules.research import (
    ResearchService, SummaryKind, AnthropicJSONClient,
)
from app.core.db_cache import PostgresSummaryCache, get_pool

app = FastAPI(title="QuantHub Analytics", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _research_service() -> ResearchService:
    """Build the research service. Raises clearly if credentials/DB are absent."""
    llm = AnthropicJSONClient(model="claude-sonnet-4-6")
    cache = PostgresSummaryCache(get_pool())
    return ResearchService(llm=llm, cache=cache, model_name=llm.model)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


# --- DCF (project #8) ------------------------------------------------------

class DCFRequest(BaseModel):
    base_fcf: float
    growth_rates: list[float] = Field(min_length=1)
    terminal_growth: float
    discount_rate: float
    net_debt: float
    shares_outstanding: float = Field(gt=0)


@app.post("/dcf")
def run_dcf(req: DCFRequest) -> dict:
    try:
        a = dcf.DCFAssumptions(**req.model_dump())
        r = dcf.value(a)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {
        "projected_fcf": r.projected_fcf,
        "discounted_fcf": r.discounted_fcf,
        "terminal_value": r.terminal_value,
        "pv_terminal_value": r.pv_terminal_value,
        "enterprise_value": r.enterprise_value,
        "equity_value": r.equity_value,
        "fair_value_per_share": r.fair_value_per_share,
    }


class DCFSensitivityRequest(DCFRequest):
    discount_rates: list[float]
    terminal_growths: list[float]


@app.post("/dcf/sensitivity")
def run_dcf_sensitivity(req: DCFSensitivityRequest) -> dict:
    base = req.model_dump()
    drs = base.pop("discount_rates")
    tgs = base.pop("terminal_growths")
    try:
        a = dcf.DCFAssumptions(**base)
        grid = dcf.sensitivity(a, drs, tgs)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"discount_rates": drs, "terminal_growths": tgs, "grid": grid}


# --- Options (project #2) --------------------------------------------------

class LegModel(BaseModel):
    kind: str
    direction: str
    strike: float
    premium: float
    quantity: int = 1


class OptionsPayoffRequest(BaseModel):
    legs: list[LegModel] = Field(min_length=1)
    spot_min: float
    spot_max: float
    steps: int = Field(default=100, gt=1, le=2000)


@app.post("/options/payoff")
def options_payoff(req: OptionsPayoffRequest) -> dict:
    legs = [options.Leg(**l.model_dump()) for l in req.legs]
    step = (req.spot_max - req.spot_min) / req.steps
    spots = [req.spot_min + i * step for i in range(req.steps + 1)]
    try:
        payoff = options.strategy_payoff(legs, spots)
        bes = options.breakevens(legs, req.spot_min, req.spot_max, max(step, 0.01))
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"spots": spots, "payoff": payoff, "breakevens": bes}


# --- Screener (project #9) -------------------------------------------------

class ScreenMetrics(BaseModel):
    ticker: str
    roic: float | None = None
    fcf_growth: float | None = None
    ev_to_ebit: float | None = None
    price_to_fcf: float | None = None


class CriterionModel(BaseModel):
    metric: str
    op: str
    value: float


class ScreenRequest(BaseModel):
    universe: list[ScreenMetrics]
    criteria: list[CriterionModel]


@app.post("/screen")
def run_screen(req: ScreenRequest) -> dict:
    crits = [screener.ScreenCriterion(**c.model_dump()) for c in req.criteria]
    rows = []
    for company in req.universe:
        metrics = company.model_dump()
        # Per-criterion pass/fail so the UI can show WHY a name passed or failed.
        checks = {
            c.metric: screener.passes(metrics.get(c.metric), c) for c in crits
        }
        rows.append({
            "ticker": company.ticker,
            "metrics": {k: v for k, v in metrics.items() if k != "ticker"},
            "checks": checks,
            "passes": all(checks.values()),
        })
    passing = [r["ticker"] for r in rows if r["passes"]]
    return {
        "rows": rows,
        "passing_tickers": passing,
        "count": len(passing),
        "total": len(rows),
    }


# --- Research (projects #1, #3, #7, #10) -----------------------------------

class SummarizeRequest(BaseModel):
    kind: str  # 'filing' | 'news_digest' | 'bull_bear' | 'trade_review'
    text: str = Field(min_length=1)
    company_id: int | None = None


@app.post("/research/summarize")
def summarize(req: SummarizeRequest) -> dict:
    try:
        kind = SummaryKind(req.kind)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"unknown kind: {req.kind}")
    try:
        svc = _research_service()
    except Exception as e:
        # Missing API key or DB — fail with a clear, non-fabricated error.
        raise HTTPException(status_code=503, detail=f"research unavailable: {e}")
    try:
        return svc.summarize(kind, req.text, req.company_id)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"model output error: {e}")


# --- Portfolio analytics (project #5) --------------------------------------

class Holding(BaseModel):
    ticker: str
    shares: float = Field(gt=0)
    price: float = Field(gt=0)          # current price per share
    sector: str
    price_history: list[float] = Field(min_length=2)  # adj closes, oldest->newest


class PortfolioRequest(BaseModel):
    holdings: list[Holding] = Field(min_length=1)
    benchmark_history: list[float] = Field(min_length=2)  # e.g. SPY adj closes


@app.post("/portfolio/analyze")
def analyze_portfolio(req: PortfolioRequest) -> dict:
    # Market value and weights.
    values = [h.shares * h.price for h in req.holdings]
    total = sum(values)
    if total <= 0:
        raise HTTPException(status_code=422, detail="portfolio has no value")
    weights = [v / total for v in values]

    bench_returns = portfolio.daily_returns(req.benchmark_history)

    positions = []
    betas = []
    for h, w, mv in zip(req.holdings, weights, values):
        rets = portfolio.daily_returns(h.price_history)
        b = portfolio.beta(rets, bench_returns)
        vol = portfolio.annualized_volatility(rets)
        betas.append(b)
        positions.append({
            "ticker": h.ticker,
            "sector": h.sector,
            "market_value": mv,
            "weight": w,
            "beta": b,
            "annualized_volatility": vol,
        })

    port_beta = portfolio.portfolio_beta(weights, betas)
    hhi = portfolio.herfindahl(weights)
    sectors = portfolio.sector_exposure(weights, [h.sector for h in req.holdings])

    # Effective number of positions = 1/HHI: an honest "how diversified" readout.
    effective_n = 1.0 / hhi if hhi > 0 else 0.0

    return {
        "total_value": total,
        "portfolio_beta": port_beta,
        "concentration_hhi": hhi,
        "effective_positions": effective_n,
        "position_count": len(req.holdings),
        "sector_exposure": sectors,
        "positions": positions,
    }


# --- Trading journal (project #10) -----------------------------------------

class TradeEntry(BaseModel):
    ticker: str
    side: str               # 'buy' | 'sell'
    quantity: float
    price: float
    thesis: str | None = None
    emotion: str | None = None


class JournalReviewRequest(BaseModel):
    trades: list[TradeEntry] = Field(min_length=1)


@app.post("/journal/review")
def journal_review(req: JournalReviewRequest) -> dict:
    # Build a single text block describing the trades for the model to review.
    lines = []
    for t in req.trades:
        line = f"{t.ticker} {t.side} {t.quantity} @ {t.price}"
        if t.thesis:
            line += f" | thesis: {t.thesis}"
        if t.emotion:
            line += f" | felt: {t.emotion}"
        lines.append(line)
    text = "\n".join(lines)

    try:
        svc = _research_service()
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"journal review unavailable: {e}")
    try:
        return svc.summarize(SummaryKind.TRADE_REVIEW, text)
    except ValueError as e:
        raise HTTPException(status_code=502, detail=f"model output error: {e}")

