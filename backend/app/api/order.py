from flask import Blueprint, jsonify, request
from app.services.registry import gateway, composer
from app.services.gate_engine import GateSet, GateLogic, make_gate
from app.utils.logger import get_logger

bp = Blueprint("order", __name__)
logger = get_logger(__name__)


def _build_gate_set(body: dict) -> GateSet:
    logic = GateLogic(body.get("logic", "ALL"))
    gates = [
        make_gate(g["gate_type"], g["comparator"], g["threshold"], g.get("note", ""))
        for g in body.get("gates", [])
    ]
    return GateSet(gates=gates, logic=logic)


@bp.post("/arm")
def arm():
    body = request.get_json(silent=True) or {}
    for f in ["symbol", "side", "size_usd", "leverage", "gates"]:
        if f not in body:
            return jsonify({"error": f"Missing: {f}"}), 400
    try:
        gate_set = _build_gate_set(body)
        order = gateway.arm(
            symbol=body["symbol"].upper(),
            side=body["side"],
            size_usd=float(body["size_usd"]),
            leverage=float(body["leverage"]),
            gate_set=gate_set,
            owner=body.get("owner", ""),
            note=body.get("note", ""),
        )
        return jsonify(order.to_dict()), 201
    except (ValueError, KeyError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Arm error: {e}")
        return jsonify({"error": str(e)}), 500


@bp.post("/<order_id>/cancel")
def cancel(order_id: str):
    order = gateway.cancel(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order.to_dict())


@bp.get("/")
def list_orders():
    status = request.args.get("status")
    owner = request.args.get("owner")
    orders = gateway.list_orders(status=status, owner=owner)
    return jsonify({"orders": [o.to_dict() for o in orders], "total": len(orders)})


@bp.get("/<order_id>")
def get_order(order_id: str):
    order = gateway.get(order_id)
    if not order:
        return jsonify({"error": "Order not found"}), 404
    return jsonify(order.to_dict())


@bp.post("/evaluate")
def evaluate():
    """Manually trigger one gate-evaluation pass (useful without the background loop)."""
    releases = gateway.evaluate_once()
    return jsonify({"released": [r.to_dict() for r in releases], "count": len(releases)})


@bp.get("/releases")
def releases():
    limit = min(int(request.args.get("limit", 50)), 200)
    return jsonify({"releases": [r.to_dict() for r in gateway.get_releases(limit)]})


@bp.post("/compose")
def compose():
    body = request.get_json(silent=True) or {}
    intent = body.get("intent", "").strip()
    if not intent:
        return jsonify({"error": "intent required"}), 400
    try:
        result = composer.compose(intent)
        return jsonify(result.to_dict())
    except Exception as e:
        logger.error(f"Compose error: {e}")
        return jsonify({"error": str(e)}), 500
