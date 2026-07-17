"use client";

import { useState } from "react";
import { summarize, ApiError } from "@/lib/api";

// Projects 1, 3, 7 — AI Research Hub.
// Three analysis types share one endpoint (/research/summarize). Until an
// Anthropic API key + database are configured on the backend, the endpoint
// returns a clean 503; this page surfaces that as a "connect a key" state
// rather than inventing output.

type Mode = "bull_bear" | "filing" | "news_digest";

const MODES: { id: Mode; label: string; hint: string }[] = [
  { id: "bull_bear", label: "Stock research", hint: "Bull and bear case from financials, filings, and news" },
  { id: "filing", label: "SEC filing", hint: "Risks, opportunities, and insights from a 10-K or 10-Q" },
  { id: "news_digest", label: "News digest", hint: "Market-moving events with sentiment" },
];

export default function ResearchPage() {
  const [mode, setMode] = useState<Mode>("bull_bear");
  const [text, setText] = useState("");
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const run = async () => {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const out = await summarize(mode, text);
      setResult(out.content);
    } catch (e) {
      setError(
        e instanceof ApiError
          ? e.status === 503
            ? "The research service needs an Anthropic API key and database connection. Add them to your .env (see docs/SETUP.md), then restart the analytics service."
            : e.message
          : "Could not reach the analytics service."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1>AI research hub</h1>
      <p className="muted">
        Analyze a stock, a filing, or the news. Output is generated once and
        cached, and every point is grounded in the text you provide.
      </p>

      <div className="mode-tabs">
        {MODES.map((m) => (
          <button
            key={m.id}
            className={m.id === mode ? "mode-tab active" : "mode-tab"}
            onClick={() => { setMode(m.id); setResult(null); setError(null); }}
          >
            {m.label}
          </button>
        ))}
      </div>
      <p className="muted small">{MODES.find((m) => m.id === mode)?.hint}</p>

      <textarea
        className="research-input"
        placeholder={
          mode === "filing"
            ? "Paste 10-K / 10-Q text here…"
            : mode === "news_digest"
            ? "Paste recent headlines and articles…"
            : "Paste financials, filing excerpts, and news for the company…"
        }
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={8}
      />

      <button onClick={run} disabled={loading || !text.trim()}>
        {loading ? "Analyzing…" : "Analyze"}
      </button>

      {error && <div className="error-box">{error}</div>}

      {result && (
        <div className="research-output">
          {Object.entries(result).map(([key, value]) => (
            <div key={key} className="research-section">
              <div className="research-key">{key.replace(/_/g, " ")}</div>
              <div className="research-value">
                {Array.isArray(value) ? (
                  <ul>
                    {value.map((item, i) => (
                      <li key={i}>
                        {typeof item === "object" ? JSON.stringify(item) : String(item)}
                      </li>
                    ))}
                  </ul>
                ) : typeof value === "object" && value !== null ? (
                  <pre>{JSON.stringify(value, null, 2)}</pre>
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
