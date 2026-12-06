from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from backend.ml.models import detect_anomalies


def run_anomaly_detection(db: sqlite3.Connection, user_id: int) -> list[dict]:
    """Score user transactions for anomalies, update transactions, and create open alerts."""
    rows = db.execute(
        """
        SELECT id, ts, amount, direction, balance_after, counterparty_hash, category
        FROM transactions
        WHERE user_id = ?
        ORDER BY ts ASC, id ASC
        """,
        (user_id,),
    ).fetchall()
    txs = [dict(r) for r in rows]
    if not txs:
        return []

    scored = detect_anomalies(txs)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.executemany(
        "UPDATE transactions SET anomaly_score = ?, flagged = ? WHERE id = ? AND user_id = ?",
        [(s["anomaly_score"], 1 if s["flagged"] else 0, s["tx_id"], user_id) for s in scored],
    )

    # Clear previous open alerts before inserting fresh scan results
    db.execute("DELETE FROM alerts WHERE user_id = ? AND status = 'open'", (user_id,))
    new_alerts = [
        (user_id, s["tx_id"], s["type"], s["reason"], "open", now)
        for s in scored
        if s["flagged"]
    ]
    if new_alerts:
        db.executemany(
            """
            INSERT INTO alerts (user_id, tx_id, type, message, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            new_alerts,
        )
    db.commit()
    return [s for s in scored if s["flagged"]]
