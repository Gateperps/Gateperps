from flask import Blueprint, jsonify, request
from app.services.registry import market, router
from app.config import Config

bp = Blueprint("market", __name__)


@bp.get("/")
def list_markets():
    states = market.get_all_states()
    return jsonify({"markets": [s.to_dict() for s in states.values()], "total": len(states)})


@bp.get("/<symbol>")
def get_market(symbol: str):
    symbol = symbol.upper()
    if symbol not in Config.SUPPORTED_MARKETS:
        return jsonify({"error": f"Unsupported: {symbol}"}), 400
    state = market.get_state(symbol)
    if not state:
        return jsonify({"error": "Market unavailable"}), 503
    return jsonify(state.to_dict())


@bp.get("/route")
def route():
    symbol = request.args.get("symbol", "SOL-PERP").upper()
    side = request.args.get("side", "LONG")
    size_usd = float(request.args.get("size_usd", 1000))
    return jsonify(router.route_detail(symbol, side, size_usd))
