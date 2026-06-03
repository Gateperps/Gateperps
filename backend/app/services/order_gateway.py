import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from app.config import Config
from app.services.market_data import MarketDataService
from app.services.gate_engine import GateSet, GateLogic, Gate, make_gate
from app.utils.logger import get_logger
from app.utils.helpers import new_id, utcnow_iso, liquidation_price, distance_to_liquidation, short_id

logger = get_logger(__name__)

_orders: dict[str, "GatedOrder"] = {}
_releases: list["ReleaseEvent"] = []


class OrderStatus(str, Enum):
    ARMED = "armed"          # waiting on gates
    RELEASED = "released"    # gates passed, sent to venue
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class OrderSide(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


@dataclass
class ReleaseEvent:
    id: str
    order_id: str
    symbol: str
    side: str
    venue: str
    release_price: float
    gates_snapshot: dict
    created_at: str = field(default_factory=utcnow_iso)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side,
            "venue": self.venue,
            "release_price": self.release_price,
            "gates_snapshot": self.gates_snapshot,
            "created_at": self.created_at,
        }


@dataclass
class GatedOrder:
    id: str
    symbol: str
    side: OrderSide
    size_usd: float
    leverage: float
    gate_set: GateSet
    owner: str = ""
    status: OrderStatus = OrderStatus.ARMED
    venue: Optional[str] = None
    created_at: str = field(default_factory=utcnow_iso)
    released_at: Optional[str] = None
    release_price: Optional[float] = None
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "side": self.side.value,
            "size_usd": self.size_usd,
            "leverage": self.leverage,
            "owner": self.owner,
            "status": self.status.value,
            "venue": self.venue,
            "gate_set": self.gate_set.to_dict(),
            "created_at": self.created_at,
            "released_at": self.released_at,
            "release_price": self.release_price,
            "note": self.note,
        }


class OrderGateway:
    """
    Evaluates armed gated orders against live market state on an interval.
    When an order's full gate set passes, it releases the order to a venue.
    """

    def __init__(
        self,
        market_data: Optional[MarketDataService] = None,
        router=None,
        config: type = Config,
    ):
        self._market = market_data or MarketDataService(config)
        self._router = router
        self._config = config
        self._eval_interval = config.GATE_EVAL_INTERVAL
        self._thread: Optional[threading.Thread] = None
        self._running = False

    def arm(
        self,
        symbol: str,
        side: str,
        size_usd: float,
        leverage: float,
        gate_set: GateSet,
        owner: str = "",
        note: str = "",
    ) -> GatedOrder:
        if symbol not in self._config.SUPPORTED_MARKETS:
            raise ValueError(f"Unsupported market: {symbol}")
        if leverage > self._config.MAX_LEVERAGE:
            raise ValueError(f"Leverage exceeds max ({self._config.MAX_LEVERAGE}x)")
        if size_usd > self._config.MAX_ORDER_SIZE_USD:
            raise ValueError(f"Size exceeds max (${self._config.MAX_ORDER_SIZE_USD})")
        if len(gate_set.gates) > self._config.MAX_GATES_PER_ORDER:
            raise ValueError(f"Too many gates (max {self._config.MAX_GATES_PER_ORDER})")
        if not gate_set.gates:
            raise ValueError("At least one gate is required")

        order = GatedOrder(
            id=new_id(), symbol=symbol, side=OrderSide(side.upper()),
            size_usd=size_usd, leverage=leverage, gate_set=gate_set,
            owner=owner, note=note,
        )
        _orders[order.id] = order
        logger.info(
            f"Order armed: {symbol} {side.upper()} ${size_usd} {leverage}x "
            f"with {len(gate_set.gates)} gates [{gate_set.logic.value}] id={short_id(order.id)}"
        )
        return order

    def cancel(self, order_id: str) -> Optional[GatedOrder]:
        order = _orders.get(order_id)
        if order and order.status == OrderStatus.ARMED:
            order.status = OrderStatus.CANCELLED
            logger.info(f"Order cancelled: {short_id(order_id)}")
        return order

    def get(self, order_id: str) -> Optional[GatedOrder]:
        return _orders.get(order_id)

    def list_orders(self, status: Optional[str] = None, owner: Optional[str] = None) -> list[GatedOrder]:
        orders = list(_orders.values())
        if status:
            orders = [o for o in orders if o.status.value == status]
        if owner:
            orders = [o for o in orders if o.owner == owner]
        return orders

    def evaluate_once(self) -> list[ReleaseEvent]:
        """Evaluate all armed orders against current market state. Returns any releases."""
        released = []
        armed = [o for o in _orders.values() if o.status == OrderStatus.ARMED]
        for order in armed:
            try:
                state = self._market.get_state(order.symbol)
                if not state:
                    continue
                if order.gate_set.evaluate(state):
                    event = self._release(order, state)
                    released.append(event)
            except Exception as e:
                logger.error(f"Eval failed for {short_id(order.id)}: {e}")
        return released

    def _release(self, order: GatedOrder, state) -> ReleaseEvent:
        venue = "drift"
        if self._router:
            try:
                venue = self._router.best_venue(order.symbol, order.side.value, order.size_usd)
            except Exception:
                pass
        order.status = OrderStatus.RELEASED
        order.released_at = utcnow_iso()
        order.release_price = state.mark_price
        order.venue = venue

        event = ReleaseEvent(
            id=new_id(), order_id=order.id, symbol=order.symbol,
            side=order.side.value, venue=venue,
            release_price=state.mark_price,
            gates_snapshot=order.gate_set.to_dict(),
        )
        _releases.append(event)
        logger.info(
            f"🚪 Order RELEASED: {order.symbol} {order.side.value} @ {state.mark_price:.2f} "
            f"[{venue}] id={short_id(order.id)}"
        )
        return event

    def get_releases(self, limit: int = 50) -> list[ReleaseEvent]:
        return list(reversed(_releases))[:limit]

    def start_loop(self) -> None:
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info(f"Gate evaluation loop started (interval={self._eval_interval}s)")

    def stop_loop(self) -> None:
        self._running = False

    def _loop(self) -> None:
        while self._running:
            self.evaluate_once()
            time.sleep(self._eval_interval)
