from backend.routes.advice import advice_bp
from backend.routes.alerts import alerts_bp
from backend.routes.auth import auth_bp
from backend.routes.forecast import forecast_bp
from backend.routes.health import health_bp
from backend.routes.transactions import transactions_bp

__all__ = [
    "advice_bp",
    "alerts_bp",
    "auth_bp",
    "forecast_bp",
    "health_bp",
    "transactions_bp",
]
