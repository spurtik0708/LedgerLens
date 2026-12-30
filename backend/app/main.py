"""LedgerLens API. SIMULATED ledger; public demo = replay/synthetic only."""
import os, time
from collections import Counter, defaultdict, deque
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile
from app.detection import rule_flags, ml_flags, evaluate
from app import db

app = FastAPI(title="LedgerLens", description="SIMULATED ledger reconciliation")

# simple in-memory rate limit: 120 req/min/IP (public demo protection)
_hits = defaultdict(deque)
@app.middleware("http")
async def readonly(request: Request, call_next):
    if os.getenv("LEDGERLENS_READONLY") == "1" and request.method not in ("GET", "HEAD"):
        return JSONResponse({"detail": "public demo is read-only"}, status_code=403)
    return await call_next(request)

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    now = time.time(); q = _hits[request.client.host if request.client else "?"]
    while q and q[0] < now - 60: q.popleft()
    if len(q) >= 120:
        return JSONResponse({"detail": "rate limited"}, status_code=429)
    q.append(now)
    return await call_next(request)

def run_pipeline(n=2000, seed=42, error_rate=0.15):
    trades = synthetic_trades(n, seed=seed)
    entries, errors = build_ledger(trades, seed=seed, error_rate=error_rate)
    recon = reconcile(trades, entries)
    flags = rule_flags(trades, entries, recon)
    return trades, entries, errors, recon, flags

_cache = {}
def state():
    if "s" not in _cache:
        trades, entries, errors, recon, flags = run_pipeline()
        exc = [dict(id=i+1, trade_id=f.trade_id, type=f.exception_type,
                    severity=f.severity, reason=f.reason, source=f.source,
                    status="open", assignee=None, comments=[])
               for i, f in enumerate(flags + ml_flags(trades, entries))]
        db.init_and_seed(flags + ml_flags(trades, entries))
        _cache["s"] = dict(trades=trades, entries=entries, errors=errors,
                           recon=recon, flags=flags, exceptions=exc, audit=[])
    return _cache["s"]

@app.get("/health")
def health():
    return {"status": "ok", "ledger": "SIMULATED", "mode": "replay"}

@app.get("/api/overview")
def overview():
    s = state(); r = s["recon"]
    return {"ledger": "SIMULATED", "trades": len(s["trades"]),
            "entries": len(s["entries"]), "matched": len(r.matches),
            "match_rate": round(len(r.matches)/len(s["trades"]), 4),
            "open_exceptions": sum(1 for e in s["exceptions"] if e["status"]=="open"),
            "stages": Counter(m.stage for m in r.matches),
            "feed_health": {"source": "replay", "status": "healthy"}}

@app.get("/api/exceptions")
def list_exceptions(type: str | None = None, severity: str | None = None,
                    status: str | None = None, limit: int = Query(50, le=200)):
    state(); items = db.list_exceptions(type, severity, status, limit)
    return {"ledger": "SIMULATED", "count": len(items), "items": items}

class Action(BaseModel):
    actor: str = Field(min_length=1, max_length=64)
    comment: str | None = Field(default=None, max_length=500)

@app.post("/api/exceptions/{exc_id}/{action}")
def act(exc_id: int, action: str, body: Action):
    if action not in ("assign", "comment", "approve", "reject"):
        raise HTTPException(400, "unknown action")
    state(); exc = db.act(exc_id, action, body.actor, body.comment)
    if not exc: raise HTTPException(404, "exception not found")
    return exc

@app.get("/api/evaluation")
def evaluation():
    s = state()
    return {"ledger": "SIMULATED",
            "rules_only": evaluate(s["flags"], s["errors"]),
            "rules_ml": evaluate(s["flags"] + ml_flags(s["trades"], s["entries"]), s["errors"])}

@app.get("/api/audit")
def audit():
    state(); return {"ledger": "SIMULATED", "items": db.audit()}

import pathlib
_dist = pathlib.Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _dist.exists():
    app.mount("/", StaticFiles(directory=str(_dist), html=True), name="ui")
