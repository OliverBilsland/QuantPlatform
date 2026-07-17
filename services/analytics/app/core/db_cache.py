"""Postgres connection pool and the DB-backed summary cache.

Uses psycopg (v3) with a connection pool. Reads DATABASE_URL from the
environment. The cache implements the SummaryCache protocol the research layer
expects, with an UPSERT on the UNIQUE (kind, source_hash) constraint so repeated
writes are idempotent.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

from psycopg_pool import ConnectionPool

from app.adapters.base import require_env


@lru_cache(maxsize=1)
def get_pool() -> ConnectionPool:
    """One shared pool per process. DATABASE_URL must be set."""
    dsn = require_env("DATABASE_URL")
    pool = ConnectionPool(conninfo=dsn, min_size=1, max_size=10, open=True)
    return pool


class PostgresSummaryCache:
    def __init__(self, pool: ConnectionPool) -> None:
        self.pool = pool

    def get(self, kind: str, source_hash: str) -> dict | None:
        with self.pool.connection() as conn:
            row = conn.execute(
                "SELECT content FROM ai_summaries "
                "WHERE kind = %s AND source_hash = %s",
                (kind, source_hash),
            ).fetchone()
        if row is None:
            return None
        content = row[0]
        # psycopg returns JSONB as a dict already; guard for text fallback.
        return content if isinstance(content, dict) else json.loads(content)

    def put(
        self,
        kind: str,
        source_hash: str,
        model: str,
        company_id: int | None,
        content: dict,
    ) -> None:
        with self.pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO ai_summaries (kind, company_id, source_hash, model, content)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (kind, source_hash) DO UPDATE
                  SET content = EXCLUDED.content,
                      model = EXCLUDED.model,
                      created_at = now()
                """,
                (kind, company_id, source_hash, model, json.dumps(content)),
            )
            conn.commit()
