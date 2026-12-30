# LedgerLens 🔍

Real-time reconciliation & anomaly detection platform.
**Ledger is SIMULATED everywhere. No employer/client data, code, formats or rules.**

Full documentation: [PROJECT.md](PROJECT.md)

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
| Rules only | 0.690 | 0.817 | 0.748 |
| Rules + ML | 0.651 | 1.000 | 0.789 |

Synthetic results, not production claims. Flags are grouped one exception
per trade: 418 flags → 275 open exceptions (rules+ML). Per-type evaluation
above is unchanged by grouping; trade-level grouped scores: rules
precision/recall/F1 1.0/1.0/1.0 (267 trades), rules+ML 0.971/1.0/0.985
(275 trades) — ML adds 8 false-positive trades.
Live demo: https://spurtik0708.github.io/LedgerLens/ (generated demo.json
from the real pipeline in the Pages workflow; approve/reject is
browser-only demo, resets on refresh).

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
Live feed unit-tested, run locally only (`python -m app.live`); public demo
read-only replay; throughput ceiling unmeasured.

## Stack
Python · FastAPI · PostgreSQL · SQLAlchemy · pandas · scikit-learn ·
React+TypeScript · Docker Compose · pytest · GitHub Actions

## Rule-based investigator + chatbot (free, no paid model)
- Rule-based investigator: plain Python deterministic loop,
  5 read-only tools (get trade, ledger entries, related exceptions,
  recalculate, policy), trace logging, evidence IDs, confidence,
  "cannot determine" on weak evidence, human approve/reject only.
  Checks side, product and price as well as quantity and amount.
  Never sees injected error labels.
- Evaluation (generated, `python -m app.investigator_eval`): known types
  100/100 correct cause and action,
  baseline 100/100;
  new error types (wrong side/product, price mismatch, fee deducted)
  78/80 cause and action, baseline 0 — expected, because the baseline has no rules for the new error types;
  unsolvable 20/20,
  unflagged clean 20/20;
  unsupported evidence 0, $0/case.
- No prompt-injection claim: no model reads record text, so that test
  would prove nothing. Revisit only if an LLM is added.
- Chatbot "Ask LedgerLens": free rule-based Q&A over real demo data
  (match rate, exceptions, F1, investigator, trade ID). No API key.
- Public demo shows saved real investigator runs, labelled. Design:
  docs/INVESTIGATOR_DESIGN.md, policy: docs/POLICY.md.
