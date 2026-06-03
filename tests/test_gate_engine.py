import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.gate_engine import make_gate, GateSet, GateLogic, GateType, Comparator
from app.services.market_data import MarketState


def state(price=150.0, funding=0.0001, vol=2.5, oi_imb=0.05):
    return MarketState(
        symbol="SOL-PERP", mark_price=price, index_price=price,
        funding_rate_8h=funding, funding_rate_ann=funding * 1095 * 100,
        volatility_pct=vol,
        open_interest_long=1e6 * (1 + oi_imb), open_interest_short=1e6 * (1 - oi_imb),
        price_change_24h_pct=0.0,
    )


def test_price_gate_passes_below_threshold():
    g = make_gate("price", "<=", 140.0)
    assert g.evaluate(state(price=138.0)) is True
    assert g.last_passed is True


def test_price_gate_fails_above_threshold():
    g = make_gate("price", "<=", 140.0)
    assert g.evaluate(state(price=145.0)) is False


def test_funding_gate_negative():
    g = make_gate("funding", "<", 0.0)
    assert g.evaluate(state(funding=-0.0002)) is True
    assert g.evaluate(state(funding=0.0002)) is False


def test_volatility_gate():
    g = make_gate("volatility", "<", 8.0)
    assert g.evaluate(state(vol=4.0)) is True
    assert g.evaluate(state(vol=9.5)) is False


def test_gate_records_last_value():
    g = make_gate("price", "<=", 140.0)
    g.evaluate(state(price=138.5))
    assert g.last_value == 138.5


def test_gateset_all_requires_every_gate():
    gs = GateSet(gates=[
        make_gate("price", "<=", 140.0),
        make_gate("funding", "<", 0.0),
    ], logic=GateLogic.ALL)
    # price passes, funding fails → ALL fails
    assert gs.evaluate(state(price=138.0, funding=0.0002)) is False
    # both pass → ALL passes
    assert gs.evaluate(state(price=138.0, funding=-0.0001)) is True


def test_gateset_any_needs_one():
    gs = GateSet(gates=[
        make_gate("price", "<=", 140.0),
        make_gate("funding", "<", 0.0),
    ], logic=GateLogic.ANY)
    # price fails, funding passes → ANY passes
    assert gs.evaluate(state(price=150.0, funding=-0.0001)) is True
    # both fail → ANY fails
    assert gs.evaluate(state(price=150.0, funding=0.0002)) is False


def test_empty_gateset_never_passes():
    gs = GateSet(gates=[], logic=GateLogic.ALL)
    assert gs.evaluate(state()) is False


def test_oi_imbalance_gate():
    g = make_gate("oi_imbalance", "<", 0.0)  # shorts crowded
    assert g.evaluate(state(oi_imb=-0.2)) is True
    assert g.evaluate(state(oi_imb=0.2)) is False


def test_liq_distance_gate_uses_position_value():
    g = make_gate("liq_distance", "<", 12.0)
    assert g.evaluate(state(), position_liq_distance=8.0) is True
    assert g.evaluate(state(), position_liq_distance=20.0) is False
