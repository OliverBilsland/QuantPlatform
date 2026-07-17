// Typed client for the QuantHub analytics service.
// Every module's frontend talks to the backend through this one file, so the
// API surface is defined in exactly one place.

const BASE = process.env.NEXT_PUBLIC_ANALYTICS_URL ?? "http://localhost:8000";

async function post<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    // Surface the backend's real error (e.g. "research unavailable: ...")
    // rather than swallowing it. The UI shows this to the user.
    const detail = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, detail.detail ?? "request failed");
  }
  return res.json() as Promise<T>;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
    this.name = "ApiError";
  }
}

// --- DCF (project 8) -------------------------------------------------------

export interface DCFInput {
  base_fcf: number;
  growth_rates: number[];
  terminal_growth: number;
  discount_rate: number;
  net_debt: number;
  shares_outstanding: number;
}

export interface DCFOutput {
  projected_fcf: number[];
  discounted_fcf: number[];
  terminal_value: number;
  pv_terminal_value: number;
  enterprise_value: number;
  equity_value: number;
  fair_value_per_share: number;
}

export const runDCF = (input: DCFInput) => post<DCFOutput>("/dcf", input);

// --- Options (project 2) ---------------------------------------------------

export interface OptionLeg {
  kind: "call" | "put";
  direction: "long" | "short";
  strike: number;
  premium: number;
  quantity?: number;
}

export interface PayoffOutput {
  spots: number[];
  payoff: number[];
  breakevens: number[];
}

export const optionsPayoff = (
  legs: OptionLeg[],
  spot_min: number,
  spot_max: number,
  steps = 100
) => post<PayoffOutput>("/options/payoff", { legs, spot_min, spot_max, steps });

// --- Screener (project 9) --------------------------------------------------

export interface ScreenMetrics {
  ticker: string;
  roic?: number | null;
  fcf_growth?: number | null;
  ev_to_ebit?: number | null;
  price_to_fcf?: number | null;
}

export interface Criterion {
  metric: string;
  op: ">=" | "<=" | ">" | "<" | "==";
  value: number;
}

export interface ScreenRow {
  ticker: string;
  metrics: Record<string, number | null>;
  checks: Record<string, boolean>;
  passes: boolean;
}

export interface ScreenResult {
  rows: ScreenRow[];
  passing_tickers: string[];
  count: number;
  total: number;
}

export const runScreen = (universe: ScreenMetrics[], criteria: Criterion[]) =>
  post<ScreenResult>("/screen", {
    universe,
    criteria,
  });

// --- Portfolio analytics (project 5) --------------------------------------

export interface Holding {
  ticker: string;
  shares: number;
  price: number;
  sector: string;
  price_history: number[];
}

export interface Position {
  ticker: string;
  sector: string;
  market_value: number;
  weight: number;
  beta: number;
  annualized_volatility: number;
}

export interface PortfolioResult {
  total_value: number;
  portfolio_beta: number;
  concentration_hhi: number;
  effective_positions: number;
  position_count: number;
  sector_exposure: Record<string, number>;
  positions: Position[];
}

export const analyzePortfolio = (
  holdings: Holding[],
  benchmark_history: number[]
) =>
  post<PortfolioResult>("/portfolio/analyze", { holdings, benchmark_history });

// --- Research (projects 1, 3, 7, 10) --------------------------------------

export type SummaryKind = "filing" | "news_digest" | "bull_bear" | "trade_review";

export const summarize = (kind: SummaryKind, text: string, company_id?: number) =>
  post<{ cached: boolean; content: Record<string, unknown> }>(
    "/research/summarize",
    { kind, text, company_id }
  );

// --- Trading journal (project 10) -----------------------------------------

export interface TradeEntry {
  ticker: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  thesis?: string;
  emotion?: string;
}

export const journalReview = (trades: TradeEntry[]) =>
  post<{ cached: boolean; content: Record<string, unknown> }>(
    "/journal/review",
    { trades }
  );
