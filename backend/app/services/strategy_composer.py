from dataclasses import dataclass, field
from typing import Optional
import httpx

from app.config import Config
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.rate_limiter import llm_limiter
from app.utils.helpers import trim_context

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are the Gateperps Strategy Composer.

A trader describes, in plain language, a conditional perpetuals order on Solana.
Your job is to compile it into a concrete gated-order spec the gateway can arm.

Available gate types:
- price        : mark price vs threshold (USD)
- funding      : 8h funding rate vs threshold (decimal, e.g. 0.0001 = 0.01%)
- volatility   : recent realized volatility % vs threshold
- time         : UTC hour (0-23) vs threshold
- liq_distance : distance to liquidation % vs threshold
- oi_imbalance : open-interest skew (-1..1) vs threshold

Comparators: <= >= < > ==
Logic: ALL (every gate must pass) or ANY (first to pass releases)

Respond ONLY in this JSON shape:
{
  "symbol": "SOL-PERP",
  "side": "LONG|SHORT",
  "size_usd": <number>,
  "leverage": <number>,
  "logic": "ALL|ANY",
  "gates": [
    {"gate_type": "...", "comparator": "...", "threshold": <number>, "note": "..."}
  ],
  "summary": "one plain-language sentence restating the compiled order",
  "confidence": <0.0-1.0>
}

If the request is ambiguous or unsafe, set confidence low and explain in summary."""


@dataclass
class ComposedStrategy:
    symbol: str
    side: str
    size_usd: float
    leverage: float
    logic: str
    gates: list[dict]
    summary: str
    confidence: float
    raw: str

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol, "side": self.side,
            "size_usd": self.size_usd, "leverage": self.leverage,
            "logic": self.logic, "gates": self.gates,
            "summary": self.summary, "confidence": self.confidence,
        }


class StrategyComposer:
    def __init__(self, config: type = Config):
        self._api_key = config.LLM_API_KEY
        self._base_url = config.LLM_BASE_URL.rstrip("/")
        self._model = config.LLM_MODEL_NAME
        self._http = httpx.Client(timeout=30.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=2.0)
    def compose(self, intent: str) -> ComposedStrategy:
        llm_limiter.acquire()
        user_msg = f"Compile this conditional perp order into a gated-order spec:\n\n{trim_context(intent)}"

        is_anthropic = "anthropic" in self._base_url
        if is_anthropic:
            payload = {"model": self._model, "max_tokens": 600, "system": SYSTEM_PROMPT,
                       "messages": [{"role": "user", "content": user_msg}]}
            headers = {"x-api-key": self._api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/messages", headers=headers, json=payload)
        else:
            payload = {"model": self._model, "max_tokens": 600,
                       "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]}
            headers = {"Authorization": f"Bearer {self._api_key}", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/chat/completions", headers=headers, json=payload)

        resp.raise_for_status()
        data = resp.json()
        raw = data["content"][0]["text"] if is_anthropic else data["choices"][0]["message"]["content"]
        return self._parse(raw)

    def _parse(self, raw: str) -> ComposedStrategy:
        import json
        try:
            start, end = raw.find("{"), raw.rfind("}") + 1
            p = json.loads(raw[start:end])
            return ComposedStrategy(
                symbol=p.get("symbol", "SOL-PERP"),
                side=p.get("side", "LONG"),
                size_usd=float(p.get("size_usd", 0)),
                leverage=float(p.get("leverage", 1)),
                logic=p.get("logic", "ALL"),
                gates=p.get("gates", []),
                summary=p.get("summary", ""),
                confidence=float(p.get("confidence", 0)),
                raw=raw,
            )
        except Exception as e:
            logger.warning(f"Compose parse failed: {e}")
            return ComposedStrategy(
                symbol="", side="", size_usd=0, leverage=1, logic="ALL",
                gates=[], summary=f"Parse error: {e}", confidence=0.0, raw=raw,
            )
