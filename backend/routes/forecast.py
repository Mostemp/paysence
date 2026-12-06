from flask import Blueprint, g, jsonify

from backend.db import get_db
from backend.security import require_auth
from backend.services.forecast import get_latest_or_compute_forecast

forecast_bp = Blueprint("forecast", __name__, url_prefix="/api/forecast")


@forecast_bp.get("")
@require_auth
def get_forecast():
    """Return the user's 14-day cashflow forecast and low-balance warning."""
    payload = get_latest_or_compute_forecast(get_db(), g.current_user_id)
    return jsonify(payload), 200
