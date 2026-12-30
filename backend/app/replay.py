"""Replay/synthetic data + seeded labelled error injection. SIMULATED ledger."""
import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

ERROR_TYPES = ["missing","duplicate","amount_mismatch","quantity_mismatch",
               "late_posting","split_entry","unusual_activity"]

@dataclass
class Trade:
    product_id: str; trade_id: int; side: str
    price: Decimal; size: Decimal; trade_time: datetime

def synthetic_trades(n=200, seed=42, start=None):
    rng = random.Random(seed)
    start = start or datetime(2026,1,1,tzinfo=timezone.utc)
    prices = {"BTC-USD": Decimal("97000"), "ETH-USD": Decimal("3400")}
    out=[]
    for i in range(n):
        p = rng.choice(list(prices))
        drift = Decimal(str(rng.uniform(-0.001,0.001)))
        prices[p] = (prices[p]*(1+drift)).quantize(Decimal("0.01"))
        out.append(Trade(p, 1000+i, rng.choice(["buy","sell"]), prices[p],
            Decimal(str(round(rng.uniform(0.001,0.5),6))),
            start+timedelta(seconds=i*3)))
    return out

def build_ledger(trades, seed=42, error_rate=0.15, run_id="run-1"):
    """Return (ledger_entries, injected_errors) as dicts. Deterministic per seed."""
    rng = random.Random(seed)
    entries, errors = [], []
    for t in trades:
        amount = (t.price*t.size).quantize(Decimal("0.00000001"))
        base = dict(product_id=t.product_id, side=t.side, price=t.price,
                    quantity=t.size, amount=amount,
                    posted_at=t.trade_time+timedelta(seconds=rng.randint(1,30)),
                    source_trade_ref=t.trade_id, status="posted")
        if rng.random() >= error_rate:
            entries.append(base); continue
        et = rng.choice(ERROR_TYPES)
        if et == "missing":
            errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={}))
        elif et == "duplicate":
            entries += [base, dict(base)]
            errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={}))
        elif et == "amount_mismatch":
            e=dict(base); e["amount"]=(amount*Decimal("1.05")).quantize(Decimal("0.00000001"))
            entries.append(e); errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={"factor":"1.05"}))
        elif et == "quantity_mismatch":
            e=dict(base); e["quantity"]=t.size*Decimal("0.9")
            entries.append(e); errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={"factor":"0.9"}))
        elif et == "late_posting":
            e=dict(base); e["posted_at"]=t.trade_time+timedelta(minutes=30)
            entries.append(e); errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={"delay_min":30}))
        elif et == "split_entry":
            half=(t.size/2)
            for _ in range(2):
                e=dict(base); e["quantity"]=half; e["amount"]=(t.price*half).quantize(Decimal("0.00000001"))
                entries.append(e)
            errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={"parts":2}))
        elif et == "unusual_activity":
            e=dict(base); e["quantity"]=t.size*Decimal("20"); e["amount"]=amount*Decimal("20")
            entries.append(e); errors.append(dict(run_id=run_id,error_type=et,trade_id=t.trade_id,details={"factor":"20"}))
    return entries, errors
