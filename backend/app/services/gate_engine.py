from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from app.services.market_data import MarketState
from app.utils.logger import get_logger
from app.utils.helpers import new_id, utcnow_iso

logger = get_logger(__name__)


class GateType(str, Enum):
    PRICE = "price"
    FUNDING = "funding"
    VOLATILITY = "volatility"
    TIME = "time"
    LIQ_DISTANCE = "liq_distance"
    OI_IMBALANCE = "oi_imbalance"


class Comparator(str, Enum):
    LTE = "<="
    GTE = ">="
    LT = "<"
    GT = ">"
    EQ = "=="


@dataclass
class Gate:
    id: str
    gate_type: GateType
    comparator: Comparator
    threshold: float
    note: str = ""
    last_value: Optional[float] = None
    last_passed: bool = False

    def evaluate(self, state: MarketState, position_liq_distance: Optional[float] = None) -> bool:
        value = self._extract_value(state, position_liq_distance)
        self.last_value = value
        if value is None:
            self.last_passed = False
            return False
        self.last_passed = self._compare(value, self.threshold)
        return self.last_passed

    def _extract_value(self, state: MarketState, liq_dist: Optional[float]) -> Optional[float]:
        if self.gate_type == GateType.PRICE:
            return state.mark_price
        if self.gate_type == GateType.FUNDING:
            return state.funding_rate_8h
        if self.gate_type == GateType.VOLATILITY:
            return state.volatility_pct
        if self.gate_type == GateType.OI_IMBALANCE:
            return state.oi_imbalance
        if self.gate_type == GateType.LIQ_DISTANCE:
            return liq_dist
        if self.gate_type == GateType.TIME:
            from app.utils.helpers import utcnow
            return float(utcnow().hour)
        return None

    def _compare(self, value: float, threshold: float) -> bool:
        c = self.comparator
        if c == Comparator.LTE: return value <= threshold
        if c == Comparator.GTE: return value >= threshold
        if c == Comparator.LT: return value < threshold
        if c == Comparator.GT: return value > threshold
        if c == Comparator.EQ: return abs(value - threshold) < 1e-9
        return False

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "gate_type": self.gate_type.value,
            "comparator": self.comparator.value,
            "threshold": self.threshold,
            "note": self.note,
            "last_value": self.last_value,
            "last_passed": self.last_passed,
        }


class GateLogic(str, Enum):
    ALL = "ALL"   # every gate must pass
    ANY = "ANY"   # first gate to pass releases


@dataclass
class GateSet:
    gates: list[Gate]
    logic: GateLogic = GateLogic.ALL

    def evaluate(self, state: MarketState, liq_distance: Optional[float] = None) -> bool:
        if not self.gates:
            return False
        results = [g.evaluate(state, liq_distance) for g in self.gates]
        if self.logic == GateLogic.ALL:
            return all(results)
        return any(results)

    def to_dict(self) -> dict:
        return {
            "logic": self.logic.value,
            "gates": [g.to_dict() for g in self.gates],
        }


def make_gate(gate_type: str, comparator: str, threshold: float, note: str = "") -> Gate:
    return Gate(
        id=new_id(),
        gate_type=GateType(gate_type),
        comparator=Comparator(comparator),
        threshold=float(threshold),
        note=note,
    )
