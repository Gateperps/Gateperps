#!/usr/bin/env python3
"""Arm a gated order, then move the market until its gates pass and it releases."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock
from app.services.market_data import MarketDataService, MarketState
from app.services.venue_router import VenueRouter
from app.services.order_gateway import OrderGateway
from app.services.gate_engine import GateSet, GateLogic, make_gate
from app.utils.logger import get_logger

logger = get_logger("simulate")


def state_at(price, funding, vol):
    return MarketState(
        symbol="SOL-PERP", mark_price=price, index_price=price,
        funding_rate_8h=funding, funding_rate_ann=funding * 1095 * 100,
        volatility_pct=vol, open_interest_long=1e6, open_interest_short=1.1e6,
        price_change_24h_pct=0.0,
    )


def main():
    print("\n⛩️  Gateperps Gate Simulation\n" + "="*55)

    market = MagicMock(spec=MarketDataService)
    router = VenueRouter()
    gateway = OrderGateway(market_data=market, router=router)

    # Arm: long SOL when price <= 140 AND funding < 0 AND volatility < high(8%)
    gate_set = GateSet(
        gates=[
            make_gate("price", "<=", 140.0, "buy the dip"),
            make_gate("funding", "<", 0.0, "shorts paying"),
            make_gate("volatility", "<", 8.0, "not chaos"),
        ],
        logic=GateLogic.ALL,
    )
    order = gateway.arm("SOL-PERP", "LONG", 2000.0, 5.0, gate_set, owner="trader1",
                        note="dip + negative funding entry")
    print(f"\nArmed: LONG SOL-PERP $2000 5x")
    print("Gates (ALL must pass):")
    for g in gate_set.gates:
        print(f"  • {g.gate_type.value} {g.comparator.value} {g.threshold}  ({g.note})")

    # Walk the market through scenarios
    scenarios = [
        ("price too high, funding positive", state_at(152.0, 0.0002, 3.0)),
        ("price dipping, funding still positive", state_at(141.0, 0.0001, 3.5)),
        ("price hit but volatility spikes", state_at(139.0, -0.0001, 9.5)),
        ("price + funding + calm vol — all pass", state_at(138.5, -0.0002, 4.0)),
    ]

    print("\nMarket walk:")
    for label, st in scenarios:
        market.get_state.return_value = st
        releases = gateway.evaluate_once()
        passed = [g.last_passed for g in gate_set.gates]
        marks = "".join("✓" if p else "✗" for p in passed)
        status = "RELEASED 🚪" if releases else "waiting"
        print(f"  [{marks}] price={st.mark_price:>6.1f} fund={st.funding_rate_8h:+.4f} "
              f"vol={st.volatility_pct:>4.1f}%  → {status}  ({label})")
        if releases:
            r = releases[0]
            print(f"\n  Released to venue: {r.venue} @ ${r.release_price:.2f}")
            break

    print(f"\n{'='*55}")
    print(f"Final order status: {order.status.value}")
    if order.release_price:
        print(f"Release price: ${order.release_price:.2f} on {order.venue}")
    print("\n✓ Done\n")


if __name__ == "__main__":
    main()
