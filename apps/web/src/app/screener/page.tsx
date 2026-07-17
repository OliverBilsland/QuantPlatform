"use client";

import { useState, useEffect, useCallback } from "react";
import {
  runScreen, ScreenMetrics, Criterion, ScreenResult, ApiError,
} from "@/lib/api";

// Project 9 — Hedge Fund Stock Screener.
// Ships with a sample universe so it demos without any data feed. In
// production, replace SAMPLE_UNIVERSE with a fetch of computed metrics from the
// analytics service (which derives them from the financials table).

const SAMPLE_UNIVERSE: (ScreenMetrics & { sector: string })[] = [
  { ticker: "NVCT", sector: "Tech",        roic: 0.31, fcf_growth: 0.28, ev_to_ebit: 22.0 },
  { ticker: "MDRX", sector: "Healthcare",  roic: 0.19, fcf_growth: 0.11, ev_to_ebit: 14.5 },
  { ticker: "CYBL", sector: "Tech",        roic: 0.24, fcf_growth: 0.18, ev_to_ebit: 19.0 },
  { ticker: "RTLG", sector: "Retail",      roic: 0.08, fcf_growth: 0.04, ev_to_ebit: 9.0 },
  { ticker: "ENRG", sector: "Energy",      roic: 0.15, fcf_growth: null, ev_to_ebit: 6.5 },
  { ticker: "FINX", sector: "Financials",  roic: 0.21, fcf_growth: 0.09, ev_to_ebit: 11.0 },
  { ticker: "BIOH", sector: "Healthcare",  roic: 0.27, fcf_growth: 0.22, ev_to_ebit: 31.0 },
  { ticker: "INDM", sector: "Industrials", roic: 0.13, fcf_growth: 0.07, ev_to_ebit: 12.5 },
];

const METRIC_META: Record<string, { label: string; pct: boolean }> = {
  roic:       { label: "ROIC",       pct: true },
  fcf_growth: { label: "FCF growth", pct: true },
  ev_to_ebit: { label: "EV/EBIT",    pct: false },
};
const OPS: Criterion["op"][] = [">=", "<=", ">", "<"];

function fmtMetric(key: string, v: number | null | undefined): string {
  if (v === null || v === undefined) return "—";
  return METRIC_META[key]?.pct ? `${Math.round(v * 100)}%` : `${v.toFixed(1)}x`;
}

export default function ScreenerPage() {
  const [criteria, setCriteria] = useState<Criterion[]>([
    { metric: "roic", op: ">=", value: 0.15 },
    { metric: "fcf_growth", op: ">=", value: 0.1 },
  ]);
  const [result, setResult] = useState<ScreenResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const screen = useCallback(async () => {
    setError(null);
    try {
      // Strip the display-only `sector` before sending to the API.
      const universe: ScreenMetrics[] = SAMPLE_UNIVERSE.map(
        ({ sector, ...m }) => m
      );
      setResult(await runScreen(universe, criteria));
    } catch (e) {
      setResult(null);
      setError(
        e instanceof ApiError ? e.message : "Could not reach the analytics service."
      );
    }
  }, [criteria]);

  // Re-screen whenever criteria change.
  useEffect(() => {
    screen();
  }, [screen]);

  const sectorOf = (ticker: string) =>
    SAMPLE_UNIVERSE.find((c) => c.ticker === ticker)?.sector ?? "";

  const failedMetric = (ticker: string, metric: string): boolean => {
    const row = result?.rows.find((r) => r.ticker === ticker);
    return row ? row.checks[metric] === false : false;
  };

  return (
    <div>
      <h1>Hedge fund stock screener</h1>
      <p className="muted">
        Filter on ROIC, FCF growth, and valuation multiples. Undefined metrics
        never pass — the screen never guesses.
      </p>

      <div className="filter-stack">
        {criteria.map((c, i) => (
          <div key={i} className="filter-row">
            <select
              value={c.metric}
              onChange={(e) => {
                const next = [...criteria];
                next[i] = { ...c, metric: e.target.value };
                setCriteria(next);
              }}
            >
              {Object.entries(METRIC_META).map(([k, m]) => (
                <option key={k} value={k}>{m.label}</option>
              ))}
            </select>
            <select
              value={c.op}
              onChange={(e) => {
                const next = [...criteria];
                next[i] = { ...c, op: e.target.value as Criterion["op"] };
                setCriteria(next);
              }}
            >
              {OPS.map((op) => <option key={op} value={op}>{op}</option>)}
            </select>
            <input
              type="number"
              step={METRIC_META[c.metric]?.pct ? 0.01 : 0.5}
              value={c.value}
              onChange={(e) => {
                const next = [...criteria];
                next[i] = { ...c, value: +e.target.value };
                setCriteria(next);
              }}
            />
            <span className="filter-hint">
              {METRIC_META[c.metric]?.pct ? "decimal, e.g. 0.15 = 15%" : "multiple"}
            </span>
            <button
              className="icon-btn"
              aria-label="Remove filter"
              onClick={() => setCriteria(criteria.filter((_, j) => j !== i))}
            >
              ✕
            </button>
          </div>
        ))}
      </div>

      <button
        className="ghost"
        onClick={() =>
          setCriteria([...criteria, { metric: "ev_to_ebit", op: "<=", value: 20 }])
        }
      >
        + Add filter
      </button>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <>
          <p className="screen-summary">
            {result.count} of {result.total} pass
          </p>
          <table className="screen-table">
            <thead>
              <tr>
                <th className="left">Ticker</th>
                <th className="left">Sector</th>
                <th>ROIC</th>
                <th>FCF growth</th>
                <th>EV/EBIT</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {result.rows.map((r) => (
                <tr key={r.ticker} className={r.passes ? "pass-row" : ""}>
                  <td className="left mono bold">{r.ticker}</td>
                  <td className="left dim">{sectorOf(r.ticker)}</td>
                  {(["roic", "fcf_growth", "ev_to_ebit"] as const).map((k) => (
                    <td
                      key={k}
                      className={failedMetric(r.ticker, k) ? "mono fail" : "mono"}
                    >
                      {fmtMetric(k, r.metrics[k])}
                    </td>
                  ))}
                  <td>{r.passes ? <span className="pass-tag">✓ pass</span> : <span className="dim">—</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </div>
  );
}
