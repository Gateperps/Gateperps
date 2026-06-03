# Gateperps

## Overview
Programmable execution gateway for Solana perpetuals. Traders submit *gated orders* —
an order plus conditions ("gates") that must all pass before the order is released to a venue.

## Stack
- **Backend**: Python 3.11, Flask 3.0, httpx
- **Frontend**: Vue 3 + Vite, Pinia, Axios
- **AI**: Anthropic Claude (primary), DeepInfra (fallback)

## Structure
```
backend/app/
  config.py               — gateway params (eval interval, max gates, liq floor)
  __init__.py             — Flask factory (3 blueprints)
  api/
    order.py              — arm, cancel, list, evaluate, releases, LLM compose
    market.py             — live market state + venue routing
    defense.py            — liquidation-defense guards
  services/
    market_data.py        — live MarketState (price, funding, volatility, OI)
    gate_engine.py        — Gate + GateSet, 6 gate types, ALL/ANY logic [core]
    order_gateway.py      — armed orders, tick evaluation, release to venue [core]
    venue_router.py       — best-venue selection at release time
    liq_defense.py        — standing guards: reduce/exit on liq-distance breach
    strategy_composer.py  — LLM: plain language → gated-order spec
    registry.py           — shared singletons (one gateway state)
  utils/ logger, cache, rate_limiter, retry, helpers (liq price, distance)

frontend/src/
  views/Console.vue       — armed orders + live gate states + releases
  views/Compose.vue       — natural-language → gates → arm
  views/Market.vue        — the values gates evaluate against
  views/Defense.vue       — liquidation-defense guards
  components/GateChip.vue

tests/
  test_gate_engine.py     — gate + gateset logic (ALL/ANY, every gate type)
  test_order_gateway.py   — arm, partial-pass, full-pass release, cancel
  test_liq_defense.py     — guard trigger on liq-distance breach
```

## Gate types
price · funding · volatility · time · liq_distance · oi_imbalance
Each: `value <comparator> threshold`. GateSet logic: ALL (every gate) or ANY (first).

## How it works
1. Arm a gated order (order + gate set)
2. The gateway evaluates every gate against live MarketState on an interval
3. When the full gate set passes, the order releases to the best venue
4. Until then, it waits — no human watching required

## API
- `POST /api/order/arm`        — `{symbol, side, size_usd, leverage, logic, gates[]}`
- `POST /api/order/compose`    — `{intent}` → LLM-compiled gate spec
- `POST /api/order/evaluate`   — trigger one evaluation pass
- `GET  /api/order/releases`
- `POST /api/defense/guard`    — `{symbol, side, entry_price, leverage, action, floor_pct}`
- `GET  /api/market/`

## Dev
```bash
npm run dev      # both servers (gateway loop auto-starts)
pytest tests/ -v # no API keys needed
python backend/scripts/simulate_gate.py  # watch a gated order release
```
