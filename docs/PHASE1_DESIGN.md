# LedgerLens — Phase 1: Design & Data Model

**SIMULATED ledger. No employer/client data, code, formats or rules.**

## Goal
Ingest live BTC-USD/ETH-USD trades, reconcile vs simulated internal ledger,
flag + explain exceptions, measure detection accuracy vs injected labels.

## Data sources & terms (checked 2026-12-30)
- Coinbase Exchange WebSocket `matches` + `heartbeat` channels
  (docs.cdp.coinbase.com/exchange/websocket-feed/channels): heartbeat every
  second with sequence + last trade id; matches can drop messages — detect
  trade-id gaps, backfill via REST trades endpoint.
- **Coinbase Market Data Terms (updated 2026-08-07, coinbase.com/legal/market_data):
  personal/research use only; may not build app for other end users;
  may not redistribute/display/disseminate data or derived works to third
  parties without prior written consent. Retention period not addressed.**
  => **Live mode is private/local only. Public demo runs replay/synthetic
  data only, never live Coinbase data or derivatives of it.**
- Frankfurter (frankfurter.dev): free, no key, reference rates (not live
  quotes), daily. Store rate + rate_date, display both. USD->INR.

## Architecture
```
Coinbase WS (private) ─┐
Replay file/synthetic ─┼─> Ingestor (idempotent) ─> PostgreSQL
REST backfill ─────────┘        │                     │
                                v                     v
                        Ledger simulator      Matching engine
                        (seeded errors,       (exact>tolerance>
                         labelled)             fuzzy>many-to-one)
                                                      │
                              Detection (SQL rules + IsolationForest)
                                                      │
                              FastAPI ─> React/TS UI (overview, queue,
                                         evaluation, guided demo)
```
No Kafka: measured need first. Single-process asyncio + Postgres queues
suffice at BTC/ETH match rates; revisit if throughput test proves otherwise.

## Core decisions
- Money: `Decimal` / Postgres `NUMERIC(38,18)`, never float.
- Time: UTC `TIMESTAMPTZ` storage, IST display in UI.
- Idempotency: unique `(source, product_id, trade_id)`; upsert DO NOTHING.
- Late arrival grace window (default 120s, configurable) before exception.
- Every flag: rule/feature-based plain-English reason + severity. No paid AI.
- Ground truth: injected error labels stored separately, never visible to
  matching/detection code paths (evaluation reads them).
- Public demo: read-only replay dataset, rate-limited, no mutations persist
  (or sandboxed reset), labelled SIMULATED everywhere.

## Data model (see backend/app/models.py)
- `external_trades` — source, product, trade_id, side, price, size,
  trade_time, received_at, raw JSONB. Unique(source,product,trade_id).
- `ledger_entries` — SIMULATED; entry_id, product, side, price, quantity,
  amount, posted_at, source_trade_ref (nullable), status.
- `injected_errors` — ground truth: ledger_entry_id/external_trade_id,
  error_type (missing|duplicate|amount_mismatch|quantity_mismatch|
  late_posting|split_entry|unusual_activity), details JSONB, seed/run_id.
- `matches` — external_trade_id, ledger_entry_id(s), stage
  (exact|tolerance|fuzzy|many_to_one), score, matched_at.
- `exceptions` — type, severity, reason, status
  (open|assigned|approved|rejected), assignee, detected_at,
  detection_delay_ms, features JSONB.
- `exception_comments`, `audit_log` — who/what/when, append-only.
- `fx_rates` — pair, rate, rate_date, fetched_at, source.
- `feed_health` — product, last_trade_id, last_heartbeat_at, gaps, reconnects.
- `evaluation_runs` — run_id, config, precision/recall/F1 overall + by type,
  rules_only vs rules+ML.

## Phases
1 Design/data model (this) · 2 Replay+injection · 3 Matching ·
4 Detection+evaluation · 5 API · 6 UI · 7 Live feed (private) ·
8 Deployment (public = replay only) + docs.
