"""SQLite log of every /chat call.

One small table. Used by /metrics/summary to surface aggregate stats —
total queries, mean confidence, top-cited projects, weak-retrieval count.
This is what makes the portfolio piece say "I instrumented my pipeline,
not just shipped the happy path."
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from config import get_settings


_SCHEMA = """
CREATE TABLE IF NOT EXISTS queries (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           TEXT    NOT NULL DEFAULT (datetime('now')),
    question     TEXT    NOT NULL,
    answer       TEXT    NOT NULL,
    sources_json TEXT    NOT NULL,
    eval_json    TEXT    NOT NULL,
    confidence   REAL    NOT NULL,
    latency_ms   INTEGER NOT NULL,
    detected_project TEXT
);
CREATE INDEX IF NOT EXISTS ix_queries_ts ON queries(ts);
CREATE INDEX IF NOT EXISTS ix_queries_confidence ON queries(confidence);
"""


def _db_path() -> Path:
    return get_settings().sqlite_db_path.resolve()


@contextmanager
def _conn() -> Iterator[sqlite3.Connection]:
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()


def init_db() -> None:
    with _conn() as con:
        con.executescript(_SCHEMA)


def log_query(
    question: str,
    answer: str,
    sources: list[dict[str, Any]],
    eval_metrics: dict[str, Any],
    detected_project: str | None,
) -> None:
    try:
        with _conn() as con:
            con.execute(
                """
                INSERT INTO queries
                    (question, answer, sources_json, eval_json, confidence, latency_ms, detected_project)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    question,
                    answer,
                    json.dumps(sources),
                    json.dumps(eval_metrics),
                    float(eval_metrics.get("confidence", 0.0)),
                    int(eval_metrics.get("latency_ms", 0)),
                    detected_project,
                ),
            )
    except Exception:
        # Logging must never break the user-facing /chat path.
        pass


def summary() -> dict[str, Any]:
    """Aggregate stats across all logged queries."""
    init_db()
    with _conn() as con:
        totals = con.execute(
            """
            SELECT
                COUNT(*)                                  AS total_queries,
                COALESCE(AVG(confidence), 0)              AS avg_confidence,
                COALESCE(AVG(latency_ms), 0)              AS avg_latency_ms,
                SUM(CASE WHEN confidence < 0.5 THEN 1 ELSE 0 END) AS low_confidence_count,
                MAX(ts)                                   AS last_query_at
            FROM queries
            """
        ).fetchone()

        top_projects = con.execute(
            """
            SELECT detected_project AS project, COUNT(*) AS count
            FROM queries
            WHERE detected_project IS NOT NULL AND detected_project != ''
            GROUP BY detected_project
            ORDER BY count DESC
            LIMIT 10
            """
        ).fetchall()

        recent = con.execute(
            """
            SELECT ts, question, confidence, latency_ms, detected_project
            FROM queries
            ORDER BY id DESC
            LIMIT 10
            """
        ).fetchall()

    return {
        "total_queries": int(totals["total_queries"] or 0),
        "avg_confidence": round(float(totals["avg_confidence"] or 0.0), 3),
        "avg_latency_ms": int(totals["avg_latency_ms"] or 0),
        "low_confidence_count": int(totals["low_confidence_count"] or 0),
        "last_query_at": totals["last_query_at"],
        "top_projects": [dict(r) for r in top_projects],
        "recent_queries": [dict(r) for r in recent],
    }
