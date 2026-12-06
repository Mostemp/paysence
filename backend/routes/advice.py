from flask import Blueprint, g, jsonify

from backend.db import get_db
from backend.security import require_auth
from backend.services.advice import generate_weekly_advice

advice_bp = Blueprint("advice", __name__, url_prefix="/api/advice")


@advice_bp.get("/latest")
@require_auth
def get_latest_advice():
    """Return weekly plain-language cashflow advice generated from computed stats."""
    result = generate_weekly_advice(get_db(), g.current_user_id)
    return jsonify(result), 200
