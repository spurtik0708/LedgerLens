"""Staged matching. SIMULATED ledger. Never reads injected-error labels."""
from dataclasses import dataclass, field
from datetime import timedelta
from decimal import Decimal

@dataclass
class MatchResult:
    trade_id: int; entry_indexes: list; stage: str; score: Decimal

@dataclass
class ReconResult:
    matches: list = field(default_factory=list)
    unmatched_trades: list = field(default_factory=list)   # trade_ids
    unmatched_entries: list = field(default_factory=list)  # entry indexes
    pending_trades: list = field(default_factory=list)     # within grace window

def reconcile(trades, entries, now=None, grace_seconds=120,
              amount_tol=Decimal("0.01"), qty_tol=Decimal("0.000001")):
    used=set(); matches=[]
    def cand(t):
        return [i for i,e in enumerate(entries) if i not in used
                and e["product_id"]==t.product_id and e["side"]==t.side]
    # Stage 1 exact
    for t in trades:
        amt=t.price*t.size
        for i in cand(t):
            e=entries[i]
            if e["price"]==t.price and e["quantity"]==t.size and abs(e["amount"]-amt)<=amount_tol:
                used.add(i); matches.append(MatchResult(t.trade_id,[i],"exact",Decimal("1"))); break
    done={m.trade_id for m in matches}
    # Stage 2 tolerance (price/qty close, amount within 0.1%)
    for t in trades:
        if t.trade_id in done: continue
        amt=t.price*t.size
        best=None
        for i in cand(t):
            e=entries[i]
            if abs(e["quantity"]-t.size)<=qty_tol and amt and abs(e["amount"]-amt)/amt<=Decimal("0.001"):
                best=i; break
        if best is not None:
            used.add(best); matches.append(MatchResult(t.trade_id,[best],"tolerance",Decimal("0.99"))); done.add(t.trade_id)
    # Stage 3 many-to-one (split entries sum to trade)
    for t in trades:
        if t.trade_id in done: continue
        parts=[i for i in cand(t) if entries[i]["source_trade_ref"]==t.trade_id]
        if len(parts)>=2 and abs(sum(entries[i]["quantity"] for i in parts)-t.size)<=qty_tol:
            for i in parts: used.add(i)
            matches.append(MatchResult(t.trade_id,parts,"many_to_one",Decimal("0.98"))); done.add(t.trade_id)
    # Stage 4 fuzzy (same ref, quantity within 20% — flagged match, low score)
    for t in trades:
        if t.trade_id in done: continue
        for i in cand(t):
            e=entries[i]
            if e["source_trade_ref"]==t.trade_id and t.size and abs(e["quantity"]-t.size)/t.size<=Decimal("0.2"):
                used.add(i); matches.append(MatchResult(t.trade_id,[i],"fuzzy",Decimal("0.7"))); done.add(t.trade_id); break
    unmatched=[]; pending=[]
    for t in trades:
        if t.trade_id in done: continue
        if now and now < t.trade_time+timedelta(seconds=grace_seconds):
            pending.append(t.trade_id)
        else:
            unmatched.append(t.trade_id)
    return ReconResult(matches, unmatched,
        [i for i in range(len(entries)) if i not in used], pending)
