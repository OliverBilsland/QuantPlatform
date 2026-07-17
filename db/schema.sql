-- QuantHub shared schema
-- One database backs all modules. Tables are grouped by the data they hold,
-- not by the feature that reads them, so multiple modules reuse the same rows.
--
-- Conventions:
--   * money stored as NUMERIC (never float) to avoid rounding drift
--   * all timestamps are timestamptz, stored in UTC
--   * ticker is the natural key for a company within one exchange/region

BEGIN;

-- ---------------------------------------------------------------------------
-- Reference / market data  (read by: Research, Screener, Valuation, Portfolio)
-- ---------------------------------------------------------------------------

CREATE TABLE companies (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ticker        TEXT NOT NULL,
    exchange      TEXT NOT NULL DEFAULT 'XNAS',
    name          TEXT NOT NULL,
    sector        TEXT,
    industry      TEXT,
    cik           TEXT,                       -- SEC Central Index Key, zero-padded 10 digits
    currency      TEXT NOT NULL DEFAULT 'USD',
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (ticker, exchange)
);
CREATE INDEX idx_companies_cik ON companies (cik);
CREATE INDEX idx_companies_sector ON companies (sector);

CREATE TABLE price_history (
    company_id    BIGINT NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    d             DATE NOT NULL,
    open          NUMERIC(18,4) NOT NULL,
    high          NUMERIC(18,4) NOT NULL,
    low           NUMERIC(18,4) NOT NULL,
    close         NUMERIC(18,4) NOT NULL,
    adj_close     NUMERIC(18,4) NOT NULL,     -- split/dividend adjusted; use this for returns
    volume        BIGINT NOT NULL,
    PRIMARY KEY (company_id, d)
);

-- One row per company per fiscal period. Values are as-reported.
CREATE TABLE financials (
    company_id        BIGINT NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    fiscal_period     TEXT NOT NULL,          -- e.g. '2024-Q3' or '2024-FY'
    period_end        DATE NOT NULL,
    revenue           NUMERIC(20,2),
    net_income        NUMERIC(20,2),
    ebit              NUMERIC(20,2),
    free_cash_flow    NUMERIC(20,2),
    total_debt        NUMERIC(20,2),
    cash              NUMERIC(20,2),
    shares_diluted    NUMERIC(20,2),
    invested_capital  NUMERIC(20,2),          -- for ROIC
    eps_actual        NUMERIC(12,4),
    eps_estimate      NUMERIC(12,4),          -- consensus going into the print
    source            TEXT,                   -- which adapter wrote this row
    PRIMARY KEY (company_id, fiscal_period)
);

-- ---------------------------------------------------------------------------
-- Text corpora  (read by: Research Hub)
-- ---------------------------------------------------------------------------

CREATE TABLE filings (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id    BIGINT NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    form_type     TEXT NOT NULL,              -- '10-K', '10-Q', '8-K'
    filed_at      DATE NOT NULL,
    accession_no  TEXT NOT NULL UNIQUE,       -- SEC accession number
    source_url    TEXT NOT NULL,
    raw_text      TEXT,                        -- extracted plain text (nullable until fetched)
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_filings_company ON filings (company_id, filed_at DESC);

CREATE TABLE news (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id    BIGINT REFERENCES companies (id) ON DELETE CASCADE,  -- nullable: macro news
    headline      TEXT NOT NULL,
    url           TEXT NOT NULL UNIQUE,
    source        TEXT,
    published_at  TIMESTAMPTZ NOT NULL,
    body          TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_news_company ON news (company_id, published_at DESC);

-- LLM output cache. Regenerating summaries costs money and tokens, so every
-- summary is keyed by (kind, source_hash) and reused until the source changes.
CREATE TABLE ai_summaries (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind          TEXT NOT NULL,              -- 'filing', 'news_digest', 'bull_bear', 'trade_review'
    company_id    BIGINT REFERENCES companies (id) ON DELETE CASCADE,
    source_hash   TEXT NOT NULL,              -- sha256 of the exact input text
    model         TEXT NOT NULL,
    content       JSONB NOT NULL,             -- structured output, shape depends on kind
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (kind, source_hash)
);

-- ---------------------------------------------------------------------------
-- Corporate activity  (read by: Screener, Insider Tracker)
-- ---------------------------------------------------------------------------

CREATE TABLE insider_transactions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    company_id      BIGINT NOT NULL REFERENCES companies (id) ON DELETE CASCADE,
    insider_name    TEXT NOT NULL,
    insider_title   TEXT,
    transaction_date DATE NOT NULL,
    code            TEXT NOT NULL,            -- Form 4 transaction code: 'P' buy, 'S' sell, etc.
    shares          NUMERIC(20,2) NOT NULL,
    price           NUMERIC(18,4),
    accession_no    TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (accession_no, insider_name, transaction_date, code, shares)
);
CREATE INDEX idx_insider_company ON insider_transactions (company_id, transaction_date DESC);

-- ---------------------------------------------------------------------------
-- User-owned data  (read by: Portfolio, Journal; gated by Supabase auth uid)
-- ---------------------------------------------------------------------------

CREATE TABLE portfolios (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       UUID NOT NULL,             -- Supabase auth.users.id
    name          TEXT NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_portfolios_user ON portfolios (user_id);

CREATE TABLE holdings (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    portfolio_id  BIGINT NOT NULL REFERENCES portfolios (id) ON DELETE CASCADE,
    company_id    BIGINT NOT NULL REFERENCES companies (id),
    quantity      NUMERIC(20,6) NOT NULL,
    cost_basis    NUMERIC(18,4) NOT NULL,    -- per share
    opened_at     DATE NOT NULL
);
CREATE INDEX idx_holdings_portfolio ON holdings (portfolio_id);

CREATE TABLE trades (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       UUID NOT NULL,
    company_id    BIGINT NOT NULL REFERENCES companies (id),
    side          TEXT NOT NULL CHECK (side IN ('buy','sell')),
    quantity      NUMERIC(20,6) NOT NULL,
    price         NUMERIC(18,4) NOT NULL,
    executed_at   TIMESTAMPTZ NOT NULL,
    -- journal fields
    thesis        TEXT,
    emotion       TEXT,
    mistakes      TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_trades_user ON trades (user_id, executed_at DESC);

COMMIT;
