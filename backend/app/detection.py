"""Detection: rules + IsolationForest, plain-English reasons. SIMULATED."""
from dataclasses import dataclass
from decimal import Decimal
from collections import Counter, defaultdict

@dataclass
class Flag:
    trade_id: int; exception_type: str; severity: str; reason: str; source: str

def rule_flags(trades, entries, recon):
    flags=[]; by_ref=defaultdict(list)
    for i,e in enumerate(entries): by_ref[e["source_trade_ref"]].append(i)
    tmap={t.trade_id:t for t in trades}
    for tid in recon.unmatched_trades:
        if by_ref.get(tid):  # entry exists but didn't match (e.g. unusual qty)
            flags.append(Flag(tid,"quantity_mismatch","high",
                f"Trade {tid} has a SIMULATED entry with quantity far from trade size.","rule"))
        else:
            flags.append(Flag(tid,"missing","high",
                f"Trade {tid} has no matching SIMULATED ledger entry after grace window.","rule"))
    for i in recon.unmatched_entries:
        e=entries[i]
        dup = len(by_ref[e["source_trade_ref"]])>1
        flags.append(Flag(e["source_trade_ref"],
            "duplicate" if dup else "unmatched_entry","medium",
            f"SIMULATED ledger entry for trade {e['source_trade_ref']} is "
            + ("an extra duplicate posting." if dup else "unmatched to any trade."),"rule"))
    for m in recon.matches:
        t=tmap[m.trade_id]
        for i in m.entry_indexes:
            e=entries[i]
            delay=(e["posted_at"]-t.trade_time).total_seconds()
            if delay>600:
                flags.append(Flag(t.trade_id,"late_posting","medium",
                    f"Posted {delay/60:.0f} min after trade (limit 10 min).","rule"))
            if m.stage=="fuzzy":
                if e["quantity"]!=t.size:
                    flags.append(Flag(t.trade_id,"quantity_mismatch","high",
                        f"Quantity {e['quantity']} vs trade {t.size}.","rule"))
                amt=t.price*t.size
                if amt and abs(e["amount"]-amt)/amt>Decimal("0.001"):
                    flags.append(Flag(t.trade_id,"amount_mismatch","high",
                        f"Amount {e['amount']} vs expected {amt:.2f}.","rule"))
    return flags

def ml_flags(trades, entries, contamination=0.05):
    """IsolationForest on entry features; flags unusual quantity/amount/delay."""
    try:
        from sklearn.ensemble import IsolationForest
    except ImportError:
        return []
    if len(entries)<50: return []
    tmap={t.trade_id:t for t in trades}
    X=[]; 
    for e in entries:
        t=tmap.get(e["source_trade_ref"])
        delay=(e["posted_at"]-t.trade_time).total_seconds() if t else 0
        ratio=float(e["quantity"]/t.size) if t and t.size else 1.0
        X.append([float(e["quantity"]),float(e["amount"]),delay,ratio])
    model=IsolationForest(contamination=contamination,random_state=42)
    pred=model.fit_predict(X)
    return [Flag(entries[i]["source_trade_ref"],"unusual_activity","medium",
        f"IsolationForest outlier: quantity ratio {X[i][3]:.1f}x trade size, "
        f"delay {X[i][2]:.0f}s.","ml")
        for i,p in enumerate(pred) if p==-1]

def evaluate(flags, injected):
    """Precision/recall/F1 overall + by type, vs injected labels (trade_id,type)."""
    truth={(e["trade_id"],e["error_type"]) for e in injected if e["error_type"]!="split_entry"}  # split correctly matched = normal
    pred={(f.trade_id,f.exception_type) for f in flags}
    def prf(p,t):
        tp=len(p&t); prec=tp/len(p) if p else 0; rec=tp/len(t) if t else 0
        f1=2*prec*rec/(prec+rec) if prec+rec else 0
        return dict(precision=round(prec,4),recall=round(rec,4),f1=round(f1,4),tp=tp)
    by={}
    for et in sorted({t for _,t in truth}):
        by[et]=prf({x for x in pred if x[1]==et},{x for x in truth if x[1]==et})
    return dict(overall=prf(pred,truth),by_error_type=by)

def group_flags(flags):
    """One exception per trade, listing every flag reason/type."""
    by={}
    for f in flags:
        g=by.setdefault(f.trade_id,dict(trade_id=f.trade_id,types=[],reasons=[],
            severity=f.severity,source=f.source))
        if f.exception_type not in g["types"]: g["types"].append(f.exception_type)
        g["reasons"].append(f.reason)
        if f.severity=="high": g["severity"]="high"
    return list(by.values())
