from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from app.config import Config
from app.services.market_data import MarketDataService
from app.utils.logger import get_logger
from app.utils.helpers import new_id, utcnow_iso, liquidation_price, distance_to_liquidation

logger = get_logger(__name__)

_defenses: dict[str, "DefenseGuard"] = {}


class DefenseAction(str, Enum):
    ALERT = "alert"            # warn only
    REDUCE = "reduce"          # force-reduce by reduce_pct
    EXIT = "exit"              # close entirely


class GuardStatus(str, Enum):
    WATCHING = "watching"
    TRIGGERED = "triggered"
    CANCELLED = "cancelled"


@dataclass
class DefenseGuard:
    id: str
    symbol: str
    side: str
    entry_price: float
    leverage: float
    floor_pct: float           # trigger when liq distance < floor
    action: DefenseAction
    reduce_pct: float = 50.0
    owner: str = ""
    status: GuardStatus = GuardStatus.WATCHING
    created_at: str = field(default_factory=utcnow_iso)
    triggered_at: Optional[str] = None
    trigger_distance: Optional[float] = None

    @property
    def liq_price(self) -> float:
        return liquidation_price(self.entry_price, self.leverage, self.side)

    def to_dict(self, current_price: Optional[float] = None) -> dict:
        d = {
            "id": self.id,
            "symbol": self.symbol,
            "side": self.side,
            "entry_price": self.entry_price,
            "leverage": self.leverage,
            "liq_price": self.liq_price,
            "floor_pct": self.floor_pct,
            "action": self.action.value,
            "reduce_pct": self.reduce_pct,
            "owner": self.owner,
            "status": self.status.value,
            "created_at": self.created_at,
            "triggered_at": self.triggered_at,
            "trigger_distance": self.trigger_distance,
        }
        if current_price is not None:
            dist = distance_to_liquidation(current_price, self.liq_price)
            d["current_price"] = current_price
            d["current_liq_distance_pct"] = round(dist, 2)
            d["armed_zone"] = dist < self.floor_pct
        return d


class LiqDefense:
    def __init__(self, market_data: Optional[MarketDataService] = None, config: type = Config):
        self._market = market_data or MarketDataService(config)
        self._config = config

    def create_guard(
        self,
        symbol: str,
        side: str,
        entry_price: float,
        leverage: float,
        action: str = "reduce",
        floor_pct: Optional[float] = None,
        reduce_pct: float = 50.0,
        owner: str = "",
    ) -> DefenseGuard:
        guard = DefenseGuard(
            id=new_id(), symbol=symbol, side=side.upper(),
            entry_price=entry_price, leverage=leverage,
            floor_pct=floor_pct if floor_pct is not None else self._config.LIQ_DEFENSE_FLOOR_PCT,
            action=DefenseAction(action), reduce_pct=reduce_pct, owner=owner,
        )
        _defenses[guard.id] = guard
        logger.info(
            f"Defense guard: {symbol} {side.upper()} floor={guard.floor_pct}% "
            f"action={action} liq=${guard.liq_price:.2f}"
        )
        return guard

    def cancel(self, guard_id: str) -> Optional[DefenseGuard]:
        guard = _defenses.get(guard_id)
        if guard and guard.status == GuardStatus.WATCHING:
            guard.status = GuardStatus.CANCELLED
        return guard

    def get(self, guard_id: str) -> Optional[DefenseGuard]:
        return _defenses.get(guard_id)

    def list_guards(self, owner: Optional[str] = None) -> list[DefenseGuard]:
        guards = list(_defenses.values())
        if owner:
            guards = [g for g in guards if g.owner == owner]
        return guards

    def evaluate_once(self) -> list[DefenseGuard]:
        """Check every watching guard. Trigger those that breach their floor."""
        triggered = []
        watching = [g for g in _defenses.values() if g.status == GuardStatus.WATCHING]
        for guard in watching:
            price = self._market.get_price(guard.symbol)
            if not price:
                continue
            dist = distance_to_liquidation(price, guard.liq_price)
            if dist < guard.floor_pct:
                guard.status = GuardStatus.TRIGGERED
                guard.triggered_at = utcnow_iso()
                guard.trigger_distance = round(dist, 2)
                logger.warning(
                    f"🛡️ Defense TRIGGERED: {guard.symbol} {guard.side} "
                    f"dist={dist:.2f}% < floor={guard.floor_pct}% → {guard.action.value}"
                )
                triggered.append(guard)
        return triggered

    def with_status(self, guard: DefenseGuard) -> dict:
        price = self._market.get_price(guard.symbol)
        return guard.to_dict(current_price=price)
