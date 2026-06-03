import sys, os
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.liq_defense import LiqDefense, GuardStatus, DefenseAction, _defenses


def setup_function():
    _defenses.clear()


def make_defense(price=150.0):
    market = MagicMock()
    market.get_price.return_value = price
    return LiqDefense(market_data=market), market


def test_create_guard():
    d, _ = make_defense()
    g = d.create_guard("SOL-PERP", "LONG", 150.0, 10.0, action="reduce", floor_pct=12.0)
    assert g.status == GuardStatus.WATCHING
    assert g.liq_price < 150.0  # long liq below entry


def test_guard_not_triggered_when_safe():
    d, market = make_defense(price=150.0)
    # entry 150, 10x long → liq ~135.75, distance from 150 ~9.5%... actually let's use lower lev
    d.create_guard("SOL-PERP", "LONG", 150.0, 3.0, floor_pct=5.0)
    market.get_price.return_value = 150.0  # far from liq
    triggered = d.evaluate_once()
    assert len(triggered) == 0


def test_guard_triggers_near_liquidation():
    d, market = make_defense()
    g = d.create_guard("SOL-PERP", "LONG", 150.0, 10.0, floor_pct=15.0)
    # move price down close to liq price
    market.get_price.return_value = g.liq_price * 1.05  # within 5% of liq
    triggered = d.evaluate_once()
    assert len(triggered) == 1
    assert g.status == GuardStatus.TRIGGERED
    assert g.trigger_distance is not None


def test_cancel_guard():
    d, _ = make_defense()
    g = d.create_guard("SOL-PERP", "LONG", 150.0, 5.0)
    cancelled = d.cancel(g.id)
    assert cancelled.status == GuardStatus.CANCELLED


def test_cancelled_guard_does_not_trigger():
    d, market = make_defense()
    g = d.create_guard("SOL-PERP", "LONG", 150.0, 10.0, floor_pct=15.0)
    d.cancel(g.id)
    market.get_price.return_value = g.liq_price * 1.02
    triggered = d.evaluate_once()
    assert len(triggered) == 0


def test_short_guard_liq_above_entry():
    d, _ = make_defense()
    g = d.create_guard("SOL-PERP", "SHORT", 150.0, 10.0)
    assert g.liq_price > 150.0
