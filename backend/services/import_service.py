from __future__ import annotations

import sqlite3

from backend.connectors.base import TransactionConnector
from backend.security import hash_identifier
from backend.services.anomaly import run_anomaly_detection
from backend.services.categorise import rule_categorise
from backend.services.forecast import generate_and_store_forecast


def import_transactions_for_user(
    db: sqlite3.Connection,
    user_id: int,
    connector: TransactionConnector,
    replace_existing: bool = False,
) -> dict[str, int | float | str]:
    """Fetch transactions from a connector, hash counterparties, categorise, and persist."""
    records = connector.fetch_transactions()

    if replace_existing:
        db.execute("DELETE FROM alerts WHERE user_id = ?", (user_id,))
        db.execute("DELETE FROM transactions WHERE user_id = ?", (user_id,))

    rows_to_insert = []
    for tx in records:
        counterparty_hash = hash_identifier(tx.counterparty_raw)
        category, category_source = rule_categorise(tx.description, tx.direction)
        rows_to_insert.append(
            (
                user_id,
                tx.ts,
                tx.description,
                tx.amount,
                tx.direction,
                tx.balance_after,
                counterparty_hash,
                category,
                category_source,
            )
        )

    db.executemany(
        """
        INSERT INTO transactions (
            user_id, ts, description, amount, direction,
            balance_after, counterparty_hash, category, category_source
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows_to_insert,
    )
    db.commit()

    flagged = run_anomaly_detection(db, user_id)
    generate_and_store_forecast(db, user_id)

    latest_balance = records[-1].balance_after
    return {
        "imported_count": len(rows_to_insert),
        "latest_balance": latest_balance,
        "flagged_count": len(flagged),
        "from_date": records[0].ts,
        "to_date": records[-1].ts,
    }
