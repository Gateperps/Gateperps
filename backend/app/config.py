import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # LLM
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.anthropic.com/v1")
    LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "claude-sonnet-4-6")
    DEEPINFRA_API_KEY: str = os.getenv("DEEPINFRA_API_KEY", "")
    DEEPINFRA_BASE_URL: str = os.getenv("DEEPINFRA_BASE_URL", "https://api.deepinfra.com/v1/openai")
    DEEPINFRA_MODEL_NAME: str = os.getenv("DEEPINFRA_MODEL_NAME", "meta-llama/Meta-Llama-3.1-70B-Instruct")

    # Solana
    SOLANA_RPC_URL: str = os.getenv("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
    SOLANA_WS_URL: str = os.getenv("SOLANA_WS_URL", "wss://api.mainnet-beta.solana.com")
    HELIUS_API_KEY: str = os.getenv("HELIUS_API_KEY", "")
    HELIUS_RPC_URL: str = os.getenv("HELIUS_RPC_URL", "")

    # Price data
    COINGECKO_API_KEY: str = os.getenv("COINGECKO_API_KEY", "")
    COINGECKO_BASE_URL: str = os.getenv("COINGECKO_BASE_URL", "https://api.coingecko.com/api/v3")

    # Gateway
    GATE_EVAL_INTERVAL: int = int(os.getenv("GATE_EVAL_INTERVAL", "5"))
    MAX_GATES_PER_ORDER: int = int(os.getenv("MAX_GATES_PER_ORDER", "6"))
    LIQ_DEFENSE_FLOOR_PCT: float = float(os.getenv("LIQ_DEFENSE_FLOOR_PCT", "12.0"))
    VOLATILITY_EXTREME_PCT: float = float(os.getenv("VOLATILITY_EXTREME_PCT", "8.0"))
    MAX_LEVERAGE: float = float(os.getenv("MAX_LEVERAGE", "20.0"))
    MAX_ORDER_SIZE_USD: float = float(os.getenv("MAX_ORDER_SIZE_USD", "100000.0"))

    # Flask
    DEBUG: bool = os.getenv("FLASK_DEBUG", "true").lower() == "true"
    PORT: int = int(os.getenv("FLASK_PORT", "5001"))

    SUPPORTED_MARKETS: list[str] = [
        m.strip() for m in os.getenv(
            "SUPPORTED_MARKETS",
            "SOL-PERP,BTC-PERP,ETH-PERP,WIF-PERP,BONK-PERP,JUP-PERP,JTO-PERP"
        ).split(",")
    ]
    SUPPORTED_VENUES: list[str] = ["drift", "zeta", "mango"]

    @classmethod
    def validate(cls) -> None:
        if not cls.LLM_API_KEY:
            raise ValueError("LLM_API_KEY is required. Copy .env.example to .env")
