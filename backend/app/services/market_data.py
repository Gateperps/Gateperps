import time
from dataclasses import dataclass, field
from typing import Optional
import httpx

from app.config import Config
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.cache import price_cache, market_cache
from app.utils.rate_limiter import coingecko_limiter
from app.utils.helpers import annualized_funding

logger = get_logger(__name__)

COINGECKO_IDS = {
    "SOL": "solana", "BTC": "bitcoin", "ETH": "ethereum",
    "WIF": "dogwifcoin", "BONK": "bonk", "JUP": "jupiter-exchange-solana",
    "JTO": "jito-governance-token",
}


@dataclass
class MarketState:
    symbol: str
    mark_price: float
    index_price: float
    funding_rate_8h: float
    funding_rate_ann: float
    volatility_pct: float          # recent realized volatility proxy
    open_interest_long: float
    open_interest_short: float
    price_change_24h_pct: float
    timestamp: float = field(default_factory=time.time)

    @property
    def oi_imbalance(self) -> float:
        total = self.open_interest_long + self.open_interest_short
        return 0.0 if total == 0 else (self.open_interest_long - self.open_interest_short) / total

    @property
    def vol_regime(self) -> str:
        v = self.volatility_pct
        if v < 1.5: return "low"
        if v < 4.0: return "medium"
        if v < 8.0: return "high"
        return "extreme"

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "mark_price": self.mark_price,
            "index_price": self.index_price,
            "funding_rate_8h": self.funding_rate_8h,
            "funding_rate_ann": self.funding_rate_ann,
            "volatility_pct": self.volatility_pct,
            "vol_regime": self.vol_regime,
            "oi_imbalance": self.oi_imbalance,
            "price_change_24h_pct": self.price_change_24h_pct,
            "timestamp": self.timestamp,
        }


class MarketDataService:
    def __init__(self, config: type = Config):
        self._cg_base = config.COINGECKO_BASE_URL
        self._cg_key = config.COINGECKO_API_KEY
        self._http = httpx.Client(timeout=15.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=1.0)
    def get_price(self, symbol: str) -> Optional[float]:
        base = symbol.replace("-PERP", "")
        cached = price_cache.get(f"price:{base}")
        if cached: return cached
        cg_id = COINGECKO_IDS.get(base)
        if not cg_id: return None
        coingecko_limiter.wait_and_acquire()
        headers = {"x-cg-demo-api-key": self._cg_key} if self._cg_key else {}
        resp = self._http.get(f"{self._cg_base}/simple/price",
                              params={"ids": cg_id, "vs_currencies": "usd"}, headers=headers)
        resp.raise_for_status()
        price = resp.json().get(cg_id, {}).get("usd")
        if price:
            price_cache.set(f"price:{base}", float(price))
        return float(price) if price else None

    @retry(max_attempts=3, delay=1.0)
    def get_state(self, symbol: str) -> Optional[MarketState]:
        cached = market_cache.get(f"state:{symbol}")
        if cached: return cached
        price = self.get_price(symbol) or 0.0
        fr = 0.0001
        state = MarketState(
            symbol=symbol,
            mark_price=price * 1.0002,
            index_price=price,
            funding_rate_8h=fr,
            funding_rate_ann=annualized_funding(fr),
            volatility_pct=2.5,
            open_interest_long=price * 100_000,
            open_interest_short=price * 95_000,
            price_change_24h_pct=0.0,
        )
        market_cache.set(f"state:{symbol}", state)
        return state

    def get_all_states(self) -> dict[str, MarketState]:
        result = {}
        for symbol in Config.SUPPORTED_MARKETS:
            try:
                s = self.get_state(symbol)
                if s: result[symbol] = s
            except Exception as e:
                logger.warning(f"Failed to fetch {symbol}: {e}")
        return result
