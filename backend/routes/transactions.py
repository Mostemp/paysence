from flask import Blueprint, g, jsonify, request

from backend.connectors import (
    CSVConnector,
    ConnectorValidationError,
    EcoCashMockConnector,
)
from backend.db import get_db
from backend.security import error_response, require_auth
from backend.services.categorise import CATEGORIES
from backend.services.import_service import import_transactions_for_user

transactions_bp = Blueprint("transactions", __name__, url_prefix="/api/transactions")


@transactions_bp.post("/import")
@require_auth
def import_transactions():
    """Import transactions from an uploaded CSV file or built-in sample data."""
    replace_existing = False
    connector = None

    if "file" in request.files:
        uploaded = request.files["file"]
        if not uploaded or not uploaded.filename:
            return error_response("No CSV file provided", "VALIDATION_ERROR", 400)
        try:
            content = uploaded.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            return error_response("CSV file must be UTF-8 encoded", "INVALID_ENCODING", 400)
        replace_existing = (request.form.get("replace_existing", "false").lower() == "true")
        connector = CSVConnector(content)
    else:
        data = request.get_json(silent=True) or {}
        if data.get("sample_data") is True:
            replace_existing = bool(data.get("replace_existing", True))
            connector = EcoCashMockConnector()
        elif isinstance(data.get("csv_text"), str):
            replace_existing = bool(data.get("replace_existing", False))
            connector = CSVConnector(data["csv_text"])
        else:
            return error_response(
                "Provide a CSV file upload ('file') or JSON {'sample_data': true}",
                "VALIDATION_ERROR",
                400,
            )

    db = get_db()
    try:
        summary = import_transactions_for_user(
            db=db,
            user_id=g.current_user_id,
            connector=connector,
            replace_existing=replace_existing,
        )
    except ConnectorValidationError as exc:
        return error_response(str(exc), "INVALID_CSV", 400)

    return jsonify(summary), 201


@transactions_bp.get("")
@require_auth
def list_transactions():
    """List user transactions with optional from, to, and category filters."""
    date_from = (request.args.get("from") or "").strip()
    date_to = (request.args.get("to") or "").strip()
    category = (request.args.get("category") or "").strip()

    query = """
        SELECT id, ts, description, amount, direction, balance_after,
               counterparty_hash, category, category_source, anomaly_score, flagged
        FROM transactions
        WHERE user_id = ?
    """
    params: list[object] = [g.current_user_id]

    if date_from:
        query += " AND ts >= ?"
        params.append(date_from)
    if date_to:
        # Include the full end day if only YYYY-MM-DD is supplied
        end_bound = f"{date_to}T23:59:59" if len(date_to) == 10 else date_to
        query += " AND ts <= ?"
        params.append(end_bound)
    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY ts DESC, id DESC"

    rows = get_db().execute(query, params).fetchall()
    items = [
        {
            "id": r["id"],
            "ts": r["ts"],
            "description": r["description"],
            "amount": r["amount"],
            "direction": r["direction"],
            "balance_after": r["balance_after"],
            "counterparty_hash": r["counterparty_hash"],
            "category": r["category"],
            "category_source": r["category_source"],
            "anomaly_score": r["anomaly_score"],
            "flagged": bool(r["flagged"]),
        }
        for r in rows
    ]
    return jsonify({"transactions": items, "count": len(items)}), 200


@transactions_bp.patch("/<int:tx_id>/category")
@require_auth
def update_transaction_category(tx_id: int):
    """Allow the trader to correct a transaction's category."""
    data = request.get_json(silent=True) or {}
    category = (data.get("category") or "").strip().lower()

    if category not in CATEGORIES:
        return error_response(
            f"Invalid category. Must be one of: {', '.join(CATEGORIES)}",
            "INVALID_CATEGORY",
            400,
        )

    db = get_db()
    cursor = db.execute(
        """
        UPDATE transactions
        SET category = ?, category_source = 'user'
        WHERE id = ? AND user_id = ?
        """,
        (category, tx_id, g.current_user_id),
    )
    db.commit()

    if cursor.rowcount == 0:
        return error_response("Transaction not found", "NOT_FOUND", 404)

    return jsonify({"id": tx_id, "category": category, "category_source": "user"}), 200
