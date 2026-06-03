from dataclasses import dataclass
from typing import Optional

from app.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

VENUE_FEE_TAKER = {"drift": 0.0006, "zeta": 0.0005, "mango": 0.0004}
VENUE_LIQUIDITY = {"drift": 1.0, "zeta": 0.7, "mango": 0.6}


class VenueRouter:
    def __init__(self, config: type = Config):
        self._config = config

    def best_venue(self, symbol: str, side: str, size_usd: float) -> str:
        scores: dict[str, float] = {}
        for venue in self._config.SUPPORTED_VENUES:
            fee_score = 1.0 - VENUE_FEE_TAKER.get(venue, 0.001) * 100
            liq_score = VENUE_LIQUIDITY.get(venue, 0.5)
            # larger orders weight liquidity more heavily
            size_weight = min(1.0, size_usd / 50_000)
            scores[venue] = fee_score * (1 - size_weight) * 0.4 + liq_score * (0.5 + size_weight * 0.3)
        best = max(scores, key=scores.__getitem__)
        return best

    def route_detail(self, symbol: str, side: str, size_usd: float) -> dict:
        best = self.best_venue(symbol, side, size_usd)
        return {
            "symbol": symbol,
            "side": side,
            "size_usd": size_usd,
            "recommended_venue": best,
            "fee_taker": VENUE_FEE_TAKER[best],
            "liquidity_score": VENUE_LIQUIDITY[best],
            "venues_compared": list(self._config.SUPPORTED_VENUES),
        }
