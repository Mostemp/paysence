from flask import Blueprint, g, jsonify, request

from backend.db import get_db
from backend.security import error_response, require_auth

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alerts_bp.get("")
@require_auth
def list_alerts():
    """List anomaly and fraud alerts for the authenticated user."""
    status_filter = (request.args.get("status") or "").strip().lower()
    query = """
        SELECT a.id, a.tx_id, a.type, a.message, a.status, a.created_at,
               t.ts AS tx_ts, t.description AS tx_description, t.amount AS tx_amount,
               t.direction AS tx_direction, t.category AS tx_category
        FROM alerts a
        LEFT JOIN transactions t ON a.tx_id = t.id
        WHERE a.user_id = ?
    """
    params: list[object] = [g.current_user_id]
    if status_filter in ("open", "resolved"):
        query += " AND a.status = ?"
        params.append(status_filter)

    query += " ORDER BY a.status ASC, a.created_at DESC, a.id DESC"
    rows = get_db().execute(query, params).fetchall()
    items = [dict(r) for r in rows]
    return jsonify({"alerts": items, "count": len(items)}), 200


@alerts_bp.post("/<int:alert_id>/resolve")
@require_auth
def resolve_alert(alert_id: int):
    """Mark an alert as resolved."""
    db = get_db()
    cursor = db.execute(
        "UPDATE alerts SET status = 'resolved' WHERE id = ? AND user_id = ?",
        (alert_id, g.current_user_id),
    )
    db.commit()
    if cursor.rowcount == 0:
        return error_response("Alert not found", "NOT_FOUND", 404)
    return jsonify({"id": alert_id, "status": "resolved"}), 200
