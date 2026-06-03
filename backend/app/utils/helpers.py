import uuid
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)

def utcnow_iso() -> str:
    return utcnow().isoformat()

def new_id() -> str:
    return str(uuid.uuid4())

def short_id(full_id: str) -> str:
    return full_id[:8] if len(full_id) >= 8 else full_id

def pct_change(old: float, new: float) -> float:
    return 0.0 if old == 0 else (new - old) / abs(old) * 100.0

def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))

def safe_div(num: float, den: float, default: float = 0.0) -> float:
    return default if den == 0 else num / den

def liquidation_price(entry: float, leverage: float, direction: str) -> float:
    margin_pct = 1.0 / leverage
    if direction.upper() == "LONG":
        return entry * (1 - margin_pct + 0.005)
    return entry * (1 + margin_pct - 0.005)

def distance_to_liquidation(current_price: float, liq_price: float) -> float:
    return abs(pct_change(current_price, liq_price))

def annualized_funding(rate_8h: float) -> float:
    return ((1 + rate_8h) ** (3 * 365) - 1) * 100

def trim_context(text: str, max_tokens: int = 4000) -> str:
    max_chars = max_tokens * 4
    return text if len(text) <= max_chars else text[:max_chars] + "\n...[truncated]"

def format_usd(value: float) -> str:
    prefix = "-$" if value < 0 else "$"
    return f"{prefix}{abs(value):,.2f}"
