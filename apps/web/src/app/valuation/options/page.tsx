"use client";

import { useState, useCallback, useEffect } from "react";
import { optionsPayoff, OptionLeg, PayoffOutput, ApiError } from "@/lib/api";

// Project 2 — Options Strategy Builder.
// Build a multi-leg strategy and see its payoff at expiry, computed by the
// verified backend (/options/payoff). Ships with a bull call spread preset.

const PRESETS: Record<string, OptionLeg[]> = {
  "Bull call spread": [
    { kind: "call", direction: "long", strike: 100, premium: 5 },
    { kind: "call", direction: "short", strike: 110, premium: 2 },
  ],
  "Long straddle": [
    { kind: "call", direction: "long", strike: 100, premium: 5 },
    { kind: "put", direction: "long", strike: 100, premium: 5 },
  ],
  "Covered call": [
    { kind: "call", direction: "short", strike: 110, premium: 3 },
  ],
};

export default function OptionsPage() {
  const [legs, setLegs] = useState<OptionLeg[]>(PRESETS["Bull call spread"]);
  const [result, setResult] = useState<PayoffOutput | null>(null);
  const [error, setError] = useState<string | null>(null);

  const compute = useCallback(async () => {
    setError(null);
    try {
      setResult(await optionsPayoff(legs, 80, 130, 100));
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Could not reach the analytics service.");
    }
  }, [legs]);

  useEffect(() => { compute(); }, [compute]);

  const update = (i: number, patch: Partial<OptionLeg>) => {
    const next = [...legs];
    next[i] = { ...next[i], ...patch };
    setLegs(next);
  };

  return (
    <div>
      <h1>Options strategy builder</h1>
      <p className="muted">
        Build a multi-leg position and see its profit and loss at expiry.
        Breakevens and the payoff curve come from the verified backend.
      </p>

      <div className="preset-row">
        {Object.keys(PRESETS).map((name) => (
          <button key={name} className="ghost" onClick={() => setLegs(PRESETS[name])}>
            {name}
          </button>
        ))}
      </div>

      {legs.map((leg, i) => (
        <div key={i} className="trade-row">
          <select value={leg.direction} onChange={(e) => update(i, { direction: e.target.value as "long" | "short" })}>
            <option value="long">long</option>
            <option value="short">short</option>
          </select>
          <select value={leg.kind} onChange={(e) => update(i, { kind: e.target.value as "call" | "put" })}>
            <option value="call">call</option>
            <option value="put">put</option>
          </select>
          <label className="inline-field">strike
            <input type="number" value={leg.strike} onChange={(e) => update(i, { strike: +e.target.value })} style={{ width: 80 }} />
          </label>
          <label className="inline-field">premium
            <input type="number" value={leg.premium} onChange={(e) => update(i, { premium: +e.target.value })} style={{ width: 80 }} />
          </label>
          <button className="icon-btn" aria-label="Remove leg" onClick={() => setLegs(legs.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}

      <div className="journal-actions">
        <button className="ghost" onClick={() => setLegs([...legs, { kind: "call", direction: "long", strike: 100, premium: 5 }])}>
          + Add leg
        </button>
      </div>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <>
          <div className="result-grid" style={{ gridTemplateColumns: "1fr" }}>
            <div className="metric">
              <div className="metric-label">Breakeven price(s)</div>
              <div className="metric-value" style={{ fontSize: 18 }}>
                {result.breakevens.length
                  ? result.breakevens.map((b) => `$${b.toFixed(2)}`).join(", ")
                  : "none in range"}
              </div>
            </div>
          </div>
          <PayoffChart spots={result.spots} payoff={result.payoff} />
        </>
      )}
    </div>
  );
}

function PayoffChart({ spots, payoff }: { spots: number[]; payoff: number[] }) {
  const w = 600, h = 220, pad = 30;
  const minP = Math.min(...payoff), maxP = Math.max(...payoff);
  const x = (i: number) => pad + (i / (spots.length - 1)) * (w - 2 * pad);
  const y = (p: number) => h - pad - ((p - minP) / (maxP - minP || 1)) * (h - 2 * pad);
  const zeroY = y(0);
  const path = payoff.map((p, i) => `${i === 0 ? "M" : "L"} ${x(i).toFixed(1)} ${y(p).toFixed(1)}`).join(" ");

  return (
    <svg viewBox={`0 0 ${w} ${h}`} width="100%" role="img" aria-label="Option strategy payoff at expiry" style={{ marginTop: 20 }}>
      <line x1={pad} y1={zeroY} x2={w - pad} y2={zeroY} stroke="var(--line)" strokeDasharray="4 4" />
      <path d={path} fill="none" stroke="var(--accent)" strokeWidth="2" />
      <text x={pad} y={h - 6} fontSize="11" fill="var(--muted)">${spots[0].toFixed(0)}</text>
      <text x={w - pad - 24} y={h - 6} fontSize="11" fill="var(--muted)">${spots[spots.length - 1].toFixed(0)}</text>
    </svg>
  );
}
