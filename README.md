# Gateperps ⛩️

<div align="center">

**A programmable execution gateway for Solana perpetuals.**
*Your orders don't hit the market until your conditions are met.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Node 18+](https://img.shields.io/badge/node-18+-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)
[![CI](https://github.com/Gateperps/Gateperps/actions/workflows/ci.yml/badge.svg)](https://github.com/Gateperps/Gateperps/actions)
[![Solana](https://img.shields.io/badge/Solana-mainnet-9945FF.svg)](https://solana.com/)

</div>

---

## The problem nobody talks about

On Solana perps, the gap between *deciding* to trade and *actually executing* is where most retail money dies.

You set a mental stop, then watch a wick blow through it while you're asleep. You want to long SOL but only if funding flips negative — so you sit there refreshing a dashboard. You'd add to a position on a pullback, but by the time you see the pullback it's already gone. Every one of these is the same failure: **a trading decision that depends on a condition, executed by a human who can't watch the condition 24/7.**

Centralized exchanges solved a sliver of this with stop-loss and take-profit. On-chain perps mostly didn't. And neither solved the interesting cases — funding-conditional entries, volatility circuit breakers, liquidation-distance defenses, multi-condition orders.

Gateperps is the layer that does.

---

## What Gateperps is

Gateperps is an **execution gateway** that sits between your intent and the Solana perp venues. You don't send orders. You send *gated orders* — an order plus a set of programmable conditions ("gates") that must all evaluate true before anything touches the chain.

A gate is a single rule: a price threshold, a funding-rate condition, a volatility ceiling, a time window, a liquidation-distance floor. You stack them. The gateway evaluates every gate against live market state on each tick, and the moment the full set passes, the order is released to execution. Until then, it waits — patiently, mechanically, without you watching.

It is the difference between *"I'll long SOL when it dips to 140 if funding is still negative and volatility hasn't spiked"* being a sentence in your head versus a condition the machine enforces.

### What it gives you

- **Gate Engine** — compose orders from price, funding, volatility, time, and liquidation-distance gates; AND/OR logic across them
- **Order Router** — once gates pass, routes the release to the venue with the best execution at that moment
- **Liquidation Defense** — a standing gate that force-reduces or exits a position when its liquidation distance crosses a floor
- **Circuit Breakers** — volatility gates that pause your standing orders during chaos instead of filling into a cascade
- **Strategy Composer** — describe a gated strategy in plain language; an LLM compiles it into a concrete gate set you can review before arming
- **Execution Console** — a live Vue dashboard of armed orders, gate states, and release history

---

## How a gated order flows

```
        You define intent
              │
   ┌──────────▼───────────┐
   │   Gated Order         │   "long 2 SOL-PERP, 5x,
   │   order + gate set    │    when price ≤ 140
   └──────────┬───────────┘    AND funding < 0
              │                 AND volatility < high"
   ┌──────────▼───────────┐
   │     Gate Engine       │   evaluates every gate
   │  tick-by-tick eval    │   against live market state
   └──────────┬───────────┘
              │  all gates pass?
        ┌─────┴─────┐
        │ no → wait │
        │ yes → ▼   │
   ┌──────────▼───────────┐
   │    Order Router       │   pick best venue, release
   └──────────┬───────────┘
              │
   ┌──────────▼───────────┐
   │   Solana Perp Venue   │
   └──────────────────────┘
```

---

## Gate types

| Gate | Evaluates | Example |
|------|-----------|---------|
| `price` | mark price vs threshold | release when SOL ≤ 140 |
| `funding` | funding rate sign/magnitude | release when funding < 0 |
| `volatility` | recent realized vol regime | block when vol = extreme |
| `time` | wall-clock window | only arm 13:00–17:00 UTC |
| `liq_distance` | distance to liquidation | defend when < 12% |
| `oi_imbalance` | open-interest skew | release when shorts crowded |

Stack any combination. Choose `ALL` (every gate must pass) or `ANY` (first gate to pass releases).

---

## Quickstart

### Docker

```bash
git clone https://github.com/Gateperps/Gateperps.git
cd Gateperps
cp .env.example .env
docker compose up
```

Console: http://localhost:3000 · Gateway API: http://localhost:5001

### Manual

```bash
cd backend && pip install -e . && python run.py
cd frontend && npm install && npm run dev
```

---

## Configuration

```env
LLM_API_KEY=your_key
LLM_MODEL_NAME=claude-sonnet-4-6
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
GATE_EVAL_INTERVAL=5          # seconds between gate evaluations
MAX_GATES_PER_ORDER=6
LIQ_DEFENSE_FLOOR_PCT=12.0
VOLATILITY_EXTREME_PCT=8.0
```

---

## A note on scope

Gateperps ships as a working gateway with a simulated execution layer so you can build, test, and reason about gated strategies end-to-end without risking capital. The venue adapters (Drift, Zeta, Mango) are structured as drop-in modules — wiring them to live order placement is the natural next step, and the gate evaluation logic is identical whether the release is simulated or real.

This is infrastructure for people who think about *when* an order should fire, not just *what* it should be.

---

## Project structure

```
gateperps/
├── backend/
│   ├── app/
│   │   ├── api/        # order, gate, market, defense endpoints
│   │   ├── models/     # GatedOrder, Gate, ReleaseEvent
│   │   ├── services/   # gate engine, order router, market data, liq defense, LLM composer
│   │   └── utils/      # logger, cache, rate limiter, retry, helpers
│   └── scripts/        # arm + simulate gate release
├── frontend/
│   └── src/
│       ├── views/      # Console, Compose, Market, Defense
│       └── components/ # OrderCard, GateChip, ReleaseFeed
└── tests/
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

---

<div align="center">
<sub>Built on Solana. Your conditions, enforced.</sub>
</div>
