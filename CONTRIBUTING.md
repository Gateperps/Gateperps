# Contributing to Gateperps

PRs welcome.

## Setup
```bash
git clone https://github.com/Gateperps/Gateperps.git
cd Gateperps && cp .env.example .env
npm run setup
```

## Tests
```bash
pytest tests/ -v
```
The gate engine and gateway release logic are fully unit-tested with mocked market state.

## Branches
`feature/`, `hotfix/`, `chore/`

## Commits
Conventional: `feat:`, `fix:`, `chore:`, `docs:`

## Roadmap
- Live venue adapters (Drift / Zeta / Mango order placement)
- WebSocket market feed instead of polled state
- More gate types: spread, depth, oracle-divergence, PnL-target
- Gate templates / shareable strategies
- Persistent gateway state across restarts
- Real liquidation-defense execution (reduce/exit on-chain)
