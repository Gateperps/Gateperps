from flask import Blueprint, jsonify, request
from app.services.registry import defense
from app.utils.logger import get_logger

bp = Blueprint("defense", __name__)
logger = get_logger(__name__)


@bp.post("/guard")
def create_guard():
    body = request.get_json(silent=True) or {}
    for f in ["symbol", "side", "entry_price", "leverage"]:
        if f not in body:
            return jsonify({"error": f"Missing: {f}"}), 400
    try:
        guard = defense.create_guard(
            symbol=body["symbol"].upper(),
            side=body["side"],
            entry_price=float(body["entry_price"]),
            leverage=float(body["leverage"]),
            action=body.get("action", "reduce"),
            floor_pct=float(body["floor_pct"]) if body.get("floor_pct") else None,
            reduce_pct=float(body.get("reduce_pct", 50.0)),
            owner=body.get("owner", ""),
        )
        return jsonify(defense.with_status(guard)), 201
    except (ValueError, KeyError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.post("/<guard_id>/cancel")
def cancel_guard(guard_id: str):
    guard = defense.cancel(guard_id)
    if not guard:
        return jsonify({"error": "Guard not found"}), 404
    return jsonify(defense.with_status(guard))


@bp.get("/")
def list_guards():
    owner = request.args.get("owner")
    guards = defense.list_guards(owner=owner)
    return jsonify({"guards": [defense.with_status(g) for g in guards], "total": len(guards)})


@bp.post("/evaluate")
def evaluate():
    triggered = defense.evaluate_once()
    return jsonify({"triggered": [g.to_dict() for g in triggered], "count": len(triggered)})
