"""Free deterministic investigation rule-based investigator. No paid model, no keys.
Plain Python loop, read-only tools, never sees injected labels.
Records are data, never instructions."""
import time, pathlib
from decimal import Decimal
from collections import defaultdict

POLICY = pathlib.Path(__file__).resolve().parents[2] / "docs" / "POLICY.md"

class Tools:
    """Read-only allowlist tools over synthetic trades/entries/exceptions."""
    def __init__(self, trades, entries, exceptions):
        self.trades={t.trade_id:t for t in trades}
        self.entries=entries; self.exceptions=exceptions; self.log=[]
    def _call(self,name,args,result):
        self.log.append(dict(tool=name,args=args,
            result_ids=[r.get("id",r.get("trade_id")) for r in result] if isinstance(result,list) else [result.get("trade_id") if result else None]))
        return result
    def get_trade(self,trade_id:int):
        t=self.trades.get(int(trade_id))
        r=None if not t else dict(trade_id=t.trade_id,product=t.product_id,side=t.side,
            price=str(t.price),size=str(t.size),time=str(t.trade_time))
        return self._call("get_trade",{"trade_id":trade_id},r)
    def get_ledger_entries(self,trade_id:int):
        r=[dict(id=i,trade_id=e["source_trade_ref"],product=e["product_id"],side=e["side"],
            price=str(e["price"]),quantity=str(e["quantity"]),amount=str(e["amount"]),
            posted_at=str(e["posted_at"])) for i,e in enumerate(self.entries)
            if e["source_trade_ref"]==int(trade_id)]
        return self._call("get_ledger_entries",{"trade_id":trade_id},r)
    def search_related_exceptions(self,trade_id:int,limit:int=20):
        """Related = same exception type, same product/side, or close in time.
        Scored and ranked; unrelated exceptions are excluded."""
        t=self.trades.get(int(trade_id)); r=[]
        if t:
            mine=[e for e in self.exceptions if e["trade_id"]==int(trade_id)]
            my_types={x for e in mine for x in e.get("types",[e.get("type")])}
            scored=[]
            for e in self.exceptions:
                if e["trade_id"]==int(trade_id): continue
                other=self.trades.get(e["trade_id"]); score=0; why=[]
                types=set(e.get("types",[e.get("type")]))
                if my_types & types: score+=3; why.append("same type "+",".join(sorted(my_types&types)))
                if other and other.product_id==t.product_id: score+=2; why.append("same product")
                if other and other.side==t.side: score+=1; why.append("same side")
                if other and abs((other.trade_time-t.trade_time).total_seconds())<=3600:
                    score+=1; why.append("within 1h")
                if score>=3: scored.append((score,e,why))
            r=[dict(e,related_score=score,related_why=why)
               for score,e,why in sorted(scored,key=lambda x:-x[0])[:min(limit,20)]]
        return self._call("search_related_exceptions",{"trade_id":trade_id},r)
    def recalculate_amounts(self,trade_id:int):
        t=self.trades.get(int(trade_id))
        if not t: return self._call("recalculate_amounts",{"trade_id":trade_id},None)
        ents=[e for e in self.entries if e["source_trade_ref"]==int(trade_id)]
        r=dict(trade_id=t.trade_id,expected_amount=str(t.price*t.size),
            expected_quantity=str(t.size),
            entry_quantity=str(sum((e["quantity"] for e in ents),Decimal(0))),
            entry_amount=str(sum((e["amount"] for e in ents),Decimal(0))),
            entry_count=len(ents))
        return self._call("recalculate_amounts",{"trade_id":trade_id},r)
    def read_policy(self,section:str="all"):
        text=POLICY.read_text() if POLICY.exists() else ""
        return self._call("read_policy",{"section":section},dict(trade_id=None,policy=text))

ALLOWED={"get_trade","get_ledger_entries","search_related_exceptions",
         "recalculate_amounts","read_policy"}

def investigate(trade_id, tools, max_steps=8, deadline_s=30):
    """Deterministic planner loop. Returns cause/evidence/action/confidence/trace."""
    start=time.time(); trace=[]
    def step(name,**args):
        assert name in ALLOWED, f"tool not allowed: {name}"
        assert len(trace)<max_steps and time.time()-start<deadline_s, "limit exceeded"
        r=getattr(tools,name)(**args)
        trace.append(dict(step=len(trace)+1,tool=name,args=args,result=r))
        return r
    trade=step("get_trade",trade_id=trade_id)
    if not trade:
        return dict(trade_id=trade_id,cause="cannot determine",evidence=[],
            action="escalate to human",confidence=0.0,trace=trace,cost_usd=0.0)
    entries=step("get_ledger_entries",trade_id=trade_id)
    calc=step("recalculate_amounts",trade_id=trade_id)
    step("read_policy",section="all")
    step("search_related_exceptions",trade_id=trade_id)
    ev=[trade_id]+[e["id"] for e in entries]
    trade_price=Decimal(trade["price"])
    exp_q,ent_q=Decimal(calc["expected_quantity"]),Decimal(calc["entry_quantity"])
    exp_a,ent_a=Decimal(calc["expected_amount"]),Decimal(calc["entry_amount"])
    if not entries:
        cause,action,conf="missing ledger entry","propose creating entry (human approval)",0.95
    elif any(e["side"]!=trade["side"] for e in entries):
        cause,action,conf="wrong side","propose reversing and reposting on correct side (human approval)",0.9
    elif any(e["product"]!=trade["product"] for e in entries):
        cause,action,conf="wrong product","propose reversing and reposting correct product (human approval)",0.9
    elif any(trade_price and abs(Decimal(e["price"])-trade_price)/trade_price>Decimal("0.001") for e in entries):
        cause,action,conf="price mismatch","propose correction to trade price (human approval)",0.85
    elif len(entries)>1 and ent_q>exp_q*Decimal("1.5"):
        cause,action,conf="duplicate posting","propose reversing extra entry (human approval)",0.9
    elif ent_q>exp_q*5:
        cause,action,conf="unusual quantity (possible error)","escalate, do not approve",0.85
    elif ent_q!=exp_q:
        cause,action,conf="quantity mismatch","propose correction to trade quantity",0.85
    elif exp_a and abs(ent_a-exp_a)/exp_a>Decimal("0.001"):
        cause,action,conf="amount mismatch","propose correction to trade amount",0.85
    else:
        # check late
        from datetime import datetime
        late=False
        for e in entries:
            try:
                d=(datetime.fromisoformat(e["posted_at"])-datetime.fromisoformat(trade["time"])).total_seconds()
                late=late or d>600
            except Exception: pass
        if late: cause,action,conf="late posting","accept with note (human approval)",0.8
        else: cause,action,conf="cannot determine","escalate to human",0.3
    return dict(trade_id=trade_id,cause=cause,evidence=ev,action=action,
        confidence=conf,trace=trace,cost_usd=0.0,
        latency_ms=round((time.time()-start)*1000,2),steps=len(trace))
