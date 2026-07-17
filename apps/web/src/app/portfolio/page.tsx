"use client";

import { useState, useEffect, useCallback } from "react";
import {
  analyzePortfolio, Holding, PortfolioResult, ApiError,
} from "@/lib/api";

// Project 5 — Portfolio Risk Dashboard.
// Ships with a sample portfolio + synthetic benchmark so it demos without a
// price feed. In production, replace the sample data with price histories
// fetched from the analytics service (sourced via the price adapter).

const SECTOR_COLOR: Record<string, string> = {
  Tech: "#185FA5",
  Financials: "#0F6E56",
  Energy: "#854F0B",
  Healthcare: "#993556",
  Retail: "#5F5E5A",
  Industrials: "#3B6D11",
};

// Deterministic synthetic price paths so the demo is reproducible. Each asset
// moves at `mult` times the benchmark plus idiosyncratic noise.
function buildSampleData(): { holdings: Holding[]; benchmark: number[] } {
  let seed = 7;
  const rnd = () => ((seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff);
  const gauss = () =>
    Math.sqrt(-2 * Math.log(rnd() || 1e-9)) * Math.cos(2 * Math.PI * (rnd() || 1e-9));

  const N = 60;
  const benchRets = Array.from({ length: N }, () => 0.0003 + 0.01 * gauss());
  const path = (mult: number, idio: number) => {
    const p = [100];
    for (let i = 0; i < N; i++)
      p.push(p[p.length - 1] * (1 + benchRets[i] * mult + idio * gauss()));
    return p;
  };
  const benchmark = [100];
  for (let i = 0; i < N; i++) benchmark.push(benchmark[benchmark.length - 1] * (1 + benchRets[i]));

  const specs = [
    { ticker: "NVCT", sector: "Tech",       shares: 120, price: 240, mult: 1.6, idio: 0.012 },
    { ticker: "MSFT", sector: "Tech",       shares: 60,  price: 430, mult: 1.05, idio: 0.006 },
    { ticker: "JPM",  sector: "Financials", shares: 80,  price: 205, mult: 1.1, idio: 0.008 },
    { ticker: "XOM",  sector: "Energy",     shares: 150, price: 115, mult: 0.7, idio: 0.010 },
    { ticker: "UNH",  sector: "Healthcare", shares: 30,  price: 520, mult: 0.6, idio: 0.009 },
  ];
  const holdings: Holding[] = specs.map((s) => ({
    ticker: s.ticker,
    sector: s.sector,
    shares: s.shares,
    price: s.price,
    price_history: path(s.mult, s.idio),
  }));
  return { holdings, benchmark };
}

const money = (x: number) =>
  "$" + new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Math.round(x));

export default function PortfolioPage() {
  const [result, setResult] = useState<PortfolioResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const analyze = useCallback(async () => {
    setError(null);
    try {
      const { holdings, benchmark } = buildSampleData();
      setResult(await analyzePortfolio(holdings, benchmark));
    } catch (e) {
      setResult(null);
      setError(
        e instanceof ApiError ? e.message : "Could not reach the analytics service."
      );
    }
  }, []);

  useEffect(() => {
    analyze();
  }, [analyze]);

  return (
    <div>
      <h1>Portfolio risk dashboard</h1>
      <p className="muted">
        Beta, volatility, and concentration measured against a market benchmark.
        Effective positions (1 / HHI) reports true diversification, not just a
        position count.
      </p>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <>
          <div className="result-grid">
            <Metric label="Total value" value={money(result.total_value)} />
            <Metric
              label="Portfolio beta"
              value={result.portfolio_beta.toFixed(2)}
              note={result.portfolio_beta > 1 ? "more volatile than market" : "less volatile than market"}
            />
            <Metric
              label="Effective positions"
              value={result.effective_positions.toFixed(1)}
              note={`${result.position_count} names · HHI ${result.concentration_hhi.toFixed(2)}`}
            />
          </div>

          <div className="section-label">Sector exposure</div>
          <div className="sector-bars">
            {Object.entries(result.sector_exposure)
              .sort((a, b) => b[1] - a[1])
              .map(([sector, w]) => (
                <div key={sector} className="sector-row">
                  <span className="sector-name">{sector}</span>
                  <div className="sector-track">
                    <div
                      className="sector-fill"
                      style={{
                        width: `${(w * 100).toFixed(1)}%`,
                        background: SECTOR_COLOR[sector] ?? "#5F5E5A",
                      }}
                    />
                  </div>
                  <span className="sector-pct">{Math.round(w * 100)}%</span>
                </div>
              ))}
          </div>

          <div className="section-label">Positions</div>
          <table className="screen-table">
            <thead>
              <tr>
                <th className="left">Ticker</th>
                <th className="left">Sector</th>
                <th>Value</th>
                <th>Weight</th>
                <th>Beta</th>
                <th>Volatility</th>
              </tr>
            </thead>
            <tbody>
              {result.positions.map((p) => (
                <tr key={p.ticker}>
                  <td className="left mono bold">{p.ticker}</td>
                  <td className="left dim">{p.sector}</td>
                  <td className="mono">{money(p.market_value)}</td>
                  <td className="mono">{(p.weight * 100).toFixed(1)}%</td>
                  <td className="mono">{p.beta.toFixed(2)}</td>
                  <td className="mono">{Math.round(p.annualized_volatility * 100)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}

function Metric({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="metric">
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      {note && <div className="metric-note">{note}</div>}
    </div>
  );
}
