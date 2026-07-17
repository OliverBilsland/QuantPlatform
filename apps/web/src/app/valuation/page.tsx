"use client";

import { useState, useCallback } from "react";
import { runDCF, DCFOutput, ApiError } from "@/lib/api";

// Project 8 — DCF Valuation Calculator.
// Editable assumptions, live fair value, and explicit error surfacing when the
// backend rejects bad inputs (r <= g). Mirrors the verified backend logic; the
// backend is the source of truth for the numbers.

export default function ValuationPage() {
  const [baseFcf, setBaseFcf] = useState(1000);
  const [netDebt, setNetDebt] = useState(500);
  const [shares, setShares] = useState(100);
  const [wacc, setWacc] = useState(0.1);
  const [tg, setTg] = useState(0.025);
  const [g1, setG1] = useState(0.12);

  const [result, setResult] = useState<DCFOutput | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const calculate = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const out = await runDCF({
        base_fcf: baseFcf,
        growth_rates: [g1, g1, g1, g1, g1],
        terminal_growth: tg,
        discount_rate: wacc,
        net_debt: netDebt,
        shares_outstanding: shares,
      });
      setResult(out);
    } catch (e) {
      setResult(null);
      setError(
        e instanceof ApiError ? e.message : "Could not reach the analytics service."
      );
    } finally {
      setLoading(false);
    }
  }, [baseFcf, netDebt, shares, wacc, tg, g1]);

  return (
    <div>
      <h1>Discounted cash flow valuation</h1>
      <p className="muted">
        A valuation is only as good as its assumptions. Every input here is yours
        to set; the fair value updates from them.
      </p>

      <div className="grid-3">
        <Field label="Base FCF ($M)">
          <input type="number" value={baseFcf} onChange={(e) => setBaseFcf(+e.target.value)} />
        </Field>
        <Field label="Net debt ($M)">
          <input type="number" value={netDebt} onChange={(e) => setNetDebt(+e.target.value)} />
        </Field>
        <Field label="Shares (M)">
          <input type="number" value={shares} onChange={(e) => setShares(+e.target.value)} />
        </Field>
      </div>

      <Slider label="Discount rate (WACC)" value={wacc} min={0.04} max={0.2} step={0.005}
        onChange={setWacc} format={(v) => `${(v * 100).toFixed(1)}%`} />
      <Slider label="Terminal growth" value={tg} min={0} max={0.05} step={0.001}
        onChange={setTg} format={(v) => `${(v * 100).toFixed(1)}%`} />
      <Slider label="Stage-1 growth (5yr)" value={g1} min={0} max={0.3} step={0.01}
        onChange={setG1} format={(v) => `${Math.round(v * 100)}%`} />

      <button onClick={calculate} disabled={loading}>
        {loading ? "Calculating…" : "Calculate fair value"}
      </button>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <div className="result-grid">
          <Metric label="Enterprise value" value={`$${fmt(result.enterprise_value)}M`} />
          <Metric label="Equity value" value={`$${fmt(result.equity_value)}M`} />
          <Metric label="Fair value / share"
            value={`$${result.fair_value_per_share.toFixed(2)}`} highlight />
        </div>
      )}
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}

function Slider(props: {
  label: string; value: number; min: number; max: number; step: number;
  onChange: (v: number) => void; format: (v: number) => string;
}) {
  return (
    <div className="slider-row">
      <span className="slider-label">{props.label}</span>
      <input type="range" min={props.min} max={props.max} step={props.step}
        value={props.value} onChange={(e) => props.onChange(+e.target.value)} />
      <span className="slider-value">{props.format(props.value)}</span>
    </div>
  );
}

function Metric({ label, value, highlight }: { label: string; value: string; highlight?: boolean }) {
  return (
    <div className={highlight ? "metric metric-highlight" : "metric"}>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
    </div>
  );
}

function fmt(x: number) {
  return new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 }).format(Math.round(x));
}
