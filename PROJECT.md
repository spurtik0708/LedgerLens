# LedgerLens: Project Documentation

LedgerLens reconciles a stream of trades against an internal ledger, flags disagreements with a plain-English reason, and measures its own accuracy against errors planted on purpose.

**Live demo:** https://spurtik0708.github.io/LedgerLens/

> All trades in the demo are synthetic and the ledger is simulated. No employer or client data, code, formats or rules are used.

## Contents

- [The problem](#the-problem)
- [How it works](#how-it-works)
- [Test data and planted errors](#test-data-and-planted-errors)
- [Matching](#matching)
- [Detection](#detection)
- [Results](#results)
- [Project structure](#project-structure)
- [Running it](#running-it)
- [API](#api)
- [Design decisions](#design-decisions)
- [Limitations and next steps](#limitations-and-next-steps)

## The problem

Finance teams need to confirm that their books agree with what actually happened. Records can be missing, posted twice, posted late, split into parts or entered with the wrong value. LedgerLens models this on crypto trades.

## How it works

```mermaid
flowchart TD
    A[Synthetic trades] --> B[Simulated ledger with planted errors]
    B --> C[Staged matching]
    C --> D[Rules and Isolation Forest]
    D --> E[One exception per trade]
    E --> F[Dashboard]
    D --> G[Scoring against injected labels]
```

The public demo is a static React page. A GitHub Actions workflow runs the Python pipeline, writes `demo.json`, builds the page and publishes it to GitHub Pages.

## Test data and planted errors

2,000 BTC-USD and ETH-USD trades are generated with a fixed seed (42), so every run gives the same result. About 15% receive one of seven error types.

| Error type | What is planted |
| --- | --- |
| `missing` | No ledger entry |
| `duplicate` | The entry is posted twice |
| `amount_mismatch` | Amount is 5% higher |
| `quantity_mismatch` | Quantity is 10% lower |
| `late_posting` | Posted 30 minutes after the trade |
| `split_entry` | Posted as two halves |
| `unusual_activity` | Quantity and amount are 20 times larger |

A split entry that adds up correctly is normal, so it is not scored as an error.

## Matching

Stages run from strictest to loosest. Matched entries cannot be used again. Every stage requires the same product and side.

| Stage | Rule | Matches in demo |
| --- | --- | --- |
| Exact | Same price and quantity, amount within 0.01 | 1,777 |
| Tolerance | Same quantity, amount within 0.1% | 0 |
| Many-to-one | Entries sharing a trade reference add up to the trade | 42 |
| Fuzzy | Same trade reference, quantity within 20% | 96 |

In total 1,915 of 2,000 trades match (95.75%).

## Detection

**Rules** flag trades with no usable entry, duplicate entries, amount or quantity differences, and postings more than 10 minutes after the trade.

**Isolation Forest** looks at quantity, amount, posting delay and the ratio of entry quantity to trade size. Its contamination setting is 0.05.

The demo groups 418 individual flags into 275 exceptions, one per trade, each listing every reason.

## Results

| Scoring method | Setup | Precision | Recall | F1 |
| --- | --- | --- | --- | --- |
| By error type | Rules only | 0.690 | 0.817 | 0.748 |
| By error type | Rules + ML | 0.651 | 1.000 | 0.789 |
| By trade | Rules only | 1.000 | 1.000 | 1.000 |
| By trade | Rules + ML | 0.971 | 1.000 | 0.985 |

- **By error type** requires the flag to carry the planted label.
- **By trade** only asks whether a trade with an error was flagged.

**What this shows:** the rules alone flag all 267 trades that have errors. At trade level, Isolation Forest finds nothing new and adds 8 false positives. Its gain in the first table comes from labelling 20x entries as `unusual_activity`, which the rules call a quantity mismatch.

The errors and rules were designed together, so these scores should not be expected on real data.

## Project structure

```
backend/app/
  replay.py       synthetic trades and error injection
  matching.py     four-stage matching
  detection.py    rules, Isolation Forest, scoring, grouping
  export_demo.py  writes demo.json for the public page
  main.py         FastAPI application
  db.py           exception and audit storage
  models.py       SQLAlchemy data model
  feed.py         live feed parsing and gap recovery
  live.py         local-only live feed command
backend/tests/    pytest suite
frontend/src/     React and TypeScript dashboard
```

**Stack:** Python, FastAPI, SQLAlchemy, PostgreSQL, pandas, scikit-learn, React, TypeScript, Vite, pytest, GitHub Actions.

## Running it

You need Python 3.12, Node 20 and Docker. Commands start from the repository root.

Backend, with PostgreSQL:

```bash
docker compose up -d
cd backend
pip install -r requirements.txt
export DATABASE_URL=postgresql+psycopg://ledgerlens:ledgerlens@localhost:5432/ledgerlens
uvicorn app.main:app --reload
```

Without `DATABASE_URL`, the backend uses a local SQLite file.

Dashboard, in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the address that Vite prints, including the `/LedgerLens/` path.

Tests and demo export, from `backend/`:

```bash
python -m pytest -q
python -m app.export_demo
```

Live feed, for private use only:

```bash
python -m app.live
```

It prints Coinbase trades with an approximate INR value from Frankfurter reference rates. These trades are not yet fed into matching. Coinbase market data terms restrict redistribution and public display, so read them before using it.

## API

| Method and path | Purpose |
| --- | --- |
| `GET /health` | Service status |
| `GET /api/overview` | Totals, match rate and open exceptions |
| `GET /api/exceptions` | List, filtered by type, severity or status |
| `POST /api/exceptions/{id}/{action}` | `assign`, `comment`, `approve` or `reject` |
| `GET /api/evaluation` | Accuracy scores |
| `GET /api/audit` | Action history |

Setting `LEDGERLENS_READONLY=1` blocks write requests.

## Design decisions

- **Decimal arithmetic** for prices and amounts in the pipeline.
- **Labels kept apart:** matching and detection never read the injected error labels.
- **Staged matching:** each match records which rule produced it.
- **Generated demo data:** the public page shows pipeline output, not typed figures.
- **No message queue:** no measured need for one yet.

## Limitations and next steps

- The demo replays synthetic data. It is not a real-time system.
- Approve and reject on the public page change only your browser, and reset on refresh.
- The API stores ungrouped flags (418), while the demo shows grouped exceptions (275).
- The pipeline does not yet save trades or ledger entries to the database.
- Split and fuzzy matching depend on a trade reference in the ledger.
- Gap recovery reads only recent trades from the REST API.
- Performance has not been measured.

Next: test with error types the rules were not designed for, connect the live feed to matching, group exceptions in the API and measure throughput.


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
