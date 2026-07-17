"use client";

import { useState } from "react";
import { journalReview, TradeEntry, ApiError } from "@/lib/api";

// Project 10 — AI Trading Journal.
// Log trades, then get feedback on execution, psychology, risk, and recurring
// mistakes. Calls /journal/review; shows the "connect a key" state until the
// backend has an Anthropic API key.

export default function JournalPage() {
  const [trades, setTrades] = useState<TradeEntry[]>([
    { ticker: "", side: "buy", quantity: 0, price: 0, thesis: "", emotion: "" },
  ]);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const update = (i: number, patch: Partial<TradeEntry>) => {
    const next = [...trades];
    next[i] = { ...next[i], ...patch };
    setTrades(next);
  };

  const review = async () => {
    const valid = trades.filter((t) => t.ticker.trim() && t.quantity > 0 && t.price > 0);
    if (!valid.length) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const out = await journalReview(valid);
      setResult(out.content);
    } catch (e) {
      setError(
        e instanceof ApiError
          ? e.status === 503
            ? "The journal review needs an Anthropic API key and database connection. Add them to your .env (see docs/SETUP.md), then restart the analytics service."
            : e.message
          : "Could not reach the analytics service."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1>AI trading journal</h1>
      <p className="muted">
        Log your trades and get specific feedback on execution, psychology, risk
        management, and the mistakes that keep recurring.
      </p>

      {trades.map((t, i) => (
        <div key={i} className="trade-row">
          <input
            placeholder="Ticker"
            value={t.ticker}
            onChange={(e) => update(i, { ticker: e.target.value.toUpperCase() })}
            style={{ width: 90 }}
          />
          <select
            value={t.side}
            onChange={(e) => update(i, { side: e.target.value as "buy" | "sell" })}
          >
            <option value="buy">buy</option>
            <option value="sell">sell</option>
          </select>
          <input
            type="number"
            placeholder="Qty"
            value={t.quantity || ""}
            onChange={(e) => update(i, { quantity: +e.target.value })}
            style={{ width: 80 }}
          />
          <input
            type="number"
            placeholder="Price"
            value={t.price || ""}
            onChange={(e) => update(i, { price: +e.target.value })}
            style={{ width: 90 }}
          />
          <input
            placeholder="Thesis (optional)"
            value={t.thesis}
            onChange={(e) => update(i, { thesis: e.target.value })}
            style={{ flex: 1, minWidth: 120 }}
          />
        </div>
      ))}

      <div className="journal-actions">
        <button
          className="ghost"
          onClick={() =>
            setTrades([...trades, { ticker: "", side: "buy", quantity: 0, price: 0, thesis: "", emotion: "" }])
          }
        >
          + Add trade
        </button>
        <button onClick={review} disabled={loading}>
          {loading ? "Reviewing…" : "Get feedback"}
        </button>
      </div>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <div className="research-output">
          {Object.entries(result).map(([key, value]) => (
            <div key={key} className="research-section">
              <div className="research-key">{key.replace(/_/g, " ")}</div>
              <div className="research-value">
                {Array.isArray(value) ? (
                  <ul>
                    {value.map((item, idx) => (
                      <li key={idx}>{typeof item === "object" ? JSON.stringify(item) : String(item)}</li>
                    ))}
                  </ul>
                ) : (
                  String(value)
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
