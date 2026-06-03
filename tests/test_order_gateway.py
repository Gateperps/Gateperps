import sys, os
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.order_gateway import OrderGateway, OrderStatus, _orders, _releases
from app.services.gate_engine import GateSet, GateLogic, make_gate
from app.services.market_data import MarketState
from app.services.venue_router import VenueRouter


def setup_function():
    _orders.clear()
    _releases.clear()


def state(price=150.0, funding=0.0001, vol=2.5):
    return MarketState(
        symbol="SOL-PERP", mark_price=price, index_price=price,
        funding_rate_8h=funding, funding_rate_ann=0, volatility_pct=vol,
        open_interest_long=1e6, open_interest_short=1e6, price_change_24h_pct=0.0,
    )


def make_gateway():
    market = MagicMock()
    return OrderGateway(market_data=market, router=VenueRouter()), market


def make_gate_set():
    return GateSet(gates=[
        make_gate("price", "<=", 140.0),
        make_gate("funding", "<", 0.0),
    ], logic=GateLogic.ALL)


def test_arm_creates_armed_order():
    gw, _ = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    assert order.status == OrderStatus.ARMED


def test_arm_rejects_unsupported_market():
    gw, _ = make_gateway()
    try:
        gw.arm("FAKE-PERP", "LONG", 2000.0, 5.0, make_gate_set())
        assert False
    except ValueError:
        pass


def test_arm_rejects_empty_gates():
    gw, _ = make_gateway()
    try:
        gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, GateSet(gates=[], logic=GateLogic.ALL))
        assert False
    except ValueError:
        pass


def test_order_does_not_release_until_gates_pass():
    gw, market = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    market.get_state.return_value = state(price=150.0, funding=0.0002)  # neither passes
    released = gw.evaluate_once()
    assert len(released) == 0
    assert order.status == OrderStatus.ARMED


def test_order_releases_when_all_gates_pass():
    gw, market = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    market.get_state.return_value = state(price=138.0, funding=-0.0001)  # both pass
    released = gw.evaluate_once()
    assert len(released) == 1
    assert order.status == OrderStatus.RELEASED
    assert order.release_price == 138.0
    assert order.venue in ("drift", "zeta", "mango")


def test_partial_pass_does_not_release():
    gw, market = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    market.get_state.return_value = state(price=138.0, funding=0.0002)  # price ok, funding no
    released = gw.evaluate_once()
    assert len(released) == 0
    assert order.status == OrderStatus.ARMED


def test_cancel_order():
    gw, _ = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    cancelled = gw.cancel(order.id)
    assert cancelled.status == OrderStatus.CANCELLED


def test_cancelled_order_never_releases():
    gw, market = make_gateway()
    order = gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    gw.cancel(order.id)
    market.get_state.return_value = state(price=138.0, funding=-0.0001)
    released = gw.evaluate_once()
    assert len(released) == 0


def test_release_recorded_in_history():
    gw, market = make_gateway()
    gw.arm("SOL-PERP", "LONG", 2000.0, 5.0, make_gate_set())
    market.get_state.return_value = state(price=138.0, funding=-0.0001)
    gw.evaluate_once()
    assert len(gw.get_releases()) == 1
