# LedgerLens 🔍

Real-time reconciliation & anomaly detection platform.
**Ledger is SIMULATED everywhere. No employer/client data, code, formats or rules.**

## What it does
Ingests BTC-USD / ETH-USD trades, reconciles against a simulated internal
ledger with seeded labelled errors, flags exceptions with plain-English
reasons, measures accuracy (precision/recall/F1) vs injected labels.

## ⚠️ Data terms
Coinbase Market Data Terms (2026-08-07): personal/research only, no
redistribution/display of data or derived works without written consent.
**Live mode private/local only; public demo replay/synthetic only.**
Frankfurter FX: free reference rates, rate + date stored/shown.

## Architecture
```
Coinbase WS matches+heartbeat (private) ─┐
Replay/synthetic ────────────────────────┼─> Ingestor (idempotent)
REST backfill on gaps ───────────────────┘        │
   SIMULATED ledger (7 error types)     Matching exact→tolerance→many-to-one→fuzzy
                                                  │
                              Rules + Isolation Forest (reason+severity)
                                                  │
                              FastAPI ─> React+TS UI
```
No Kafka: no measured need yet.

## Measured results (synthetic seed 42, 2000 trades, 15% errors)
| Mode | Precision | Recall | F1 |
|---|---|---|---|
| Rules only | 0.690 | 0.706 | 0.698 |
| Rules + ML | 0.651 | 0.864 | 0.743 |

Synthetic results, not production claims.

## Run locally
```bash
docker compose up -d
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload
cd ../frontend && npm install && npm run dev
cd ../backend && python -m pytest -q
```

## Decisions
Decimal money, UTC/IST, idempotent unique trade key, labels isolated from
detection, grace window, reason per flag, no paid AI, rate-limited demo.

## Limitations
Live feed unit-tested not CI-run; frontend build not CI-verified; API state
in-memory replay (Postgres models ready, wiring next); split scoring and
missing precision as measured; throughput ceiling unmeasured.

## Stack
Python · FastAPI · PostgreSQL · SQLAlchemy · pandas · scikit-learn ·
React+TypeScript · Docker Compose · pytest · GitHub Actions
