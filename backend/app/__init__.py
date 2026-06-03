import logging, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from flask import Flask, jsonify
from flask_cors import CORS
from app.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.ensure_ascii = False
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

    from app.api.order import bp as order_bp
    from app.api.market import bp as market_bp
    from app.api.defense import bp as defense_bp

    app.register_blueprint(order_bp, url_prefix="/api/order")
    app.register_blueprint(market_bp, url_prefix="/api/market")
    app.register_blueprint(defense_bp, url_prefix="/api/defense")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "gateperps"})

    logger.info("Gateperps gateway initialized")
    return app
