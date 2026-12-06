from flask import Flask
from flask_cors import CORS

from backend.config import Config
from backend.db import close_db, init_db
from backend.routes import (
    advice_bp,
    alerts_bp,
    auth_bp,
    forecast_bp,
    health_bp,
    transactions_bp,
)


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Paysence Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    CORS(app)
    app.teardown_appcontext(close_db)

    with app.app_context():
        init_db(app.config["DATABASE_PATH"])

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(forecast_bp)
    app.register_blueprint(alerts_bp)
    app.register_blueprint(advice_bp)

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="0.0.0.0", port=5000, debug=True)
