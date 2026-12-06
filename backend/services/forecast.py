from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from backend.ml.models import forecast_cashflow


def _fetch_user_transactions(db: sqlite3.Connection, user_id: int) -> list[dict]:
    rows = db.execute(
        """
        SELECT id, ts, amount, direction, balance_after, counterparty_hash, category
        FROM transactions
        WHERE user_id = ?
        ORDER BY ts ASC, id ASC
        """,
        (user_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def generate_and_store_forecast(
    db: sqlite3.Connection,
    user_id: int,
    horizon_days: int = 14,
    safety_threshold: float = 50.0,
) -> dict:
    """Compute 14-day cashflow forecast, persist to forecasts table, and return payload."""
    txs = _fetch_user_transactions(db, user_id)
    result = forecast_cashflow(txs, horizon_days=horizon_days, safety_threshold=safety_threshold)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.execute(
        """
        INSERT INTO forecasts (user_id, generated_at, horizon_days, payload_json, backtest_mae)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, generated_at, horizon_days, json.dumps(result), result.get("backtest_mae", 0.0)),
    )
    db.commit()
    result["generated_at"] = generated_at
    return result


def get_latest_or_compute_forecast(db: sqlite3.Connection, user_id: int) -> dict:
    """Return latest stored forecast or compute a fresh one if missing."""
    row = db.execute(
        """
        SELECT generated_at, payload_json
        FROM forecasts
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id,),
    ).fetchone()
    if row is not None:
        payload = json.loads(row["payload_json"])
        payload["generated_at"] = row["generated_at"]
        return payload
    return generate_and_store_forecast(db, user_id)
