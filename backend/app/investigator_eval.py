"""Rule-based investigator vs rules baseline. Labels ONLY here.
Known types, new error types, unsolvable and unflagged clean cases.
Reports correct cause AND correct action. Generated; never hand-type."""
import json, pathlib
from decimal import Decimal
from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile
from app.detection import rule_flags, ml_flags, group_flags
from app.investigator import Tools, investigate

CAUSE_MAP={"missing":"missing ledger entry","duplicate":"duplicate posting",
 "amount_mismatch":"amount mismatch","quantity_mismatch":"quantity mismatch",
 "late_posting":"late posting","unusual_activity":"unusual quantity (possible error)",
 "wrong_side":"wrong side","wrong_product":"wrong product","price_mismatch":"price mismatch",
 "fee_deducted":"amount mismatch"}
ACTION_OK={"missing ledger entry":"creating entry","duplicate posting":"reversing extra",
 "amount mismatch":"correction to trade amount","quantity mismatch":"correction to trade quantity",
 "late posting":"accept with note","unusual quantity (possible error)":"escalate",
 "wrong side":"correct side","wrong product":"correct product",
 "price mismatch":"correction to trade price","cannot determine":"escalate",
 "no exception":"no action"}

def _mutated(trades,entries,grouped,kind,n=20):
    out=[]
    clean=[t for t in trades if any(e["source_trade_ref"]==t.trade_id for e in entries)]
    for t in clean[:n]:
        ents=[dict(e) for e in entries if e["source_trade_ref"]==t.trade_id]
        e=dict(ents[0])
        if kind=="wrong_side": e["side"]="sell" if t.side=="buy" else "buy"
        elif kind=="wrong_product": e["product_id"]="ETH-USD" if t.product_id=="BTC-USD" else "BTC-USD"
        elif kind=="price_mismatch": e["price"]=t.price*Decimal("1.02")
        elif kind=="fee_deducted": e["amount"]=e["amount"]*Decimal("0.99")
        all_e=[x for x in entries if x["source_trade_ref"]!=t.trade_id]+[e]
        out.append((t.trade_id,kind,investigate(t.trade_id,Tools(trades,all_e,grouped))))
    return out

def run_eval():
    trades=synthetic_trades(2000,seed=42)
    entries,errors=build_ledger(trades,seed=42,error_rate=0.15)
    recon=reconcile(trades,entries)
    grouped=group_flags(rule_flags(trades,entries,recon)+ml_flags(trades,entries))
    truth={e["trade_id"]:e["error_type"] for e in errors if e["error_type"]!="split_entry"}
    base={g["trade_id"]:g["types"] for g in grouped}
    cases=[g["trade_id"] for g in grouped if g["trade_id"] in truth][:100]
    rows=[]
    for tid in cases:
        r=investigate(tid,Tools(trades,entries,grouped))
        rows.append((tid,truth[tid],r))
    def score(rows):
        cause=sum(1 for _,kind,r in rows if r["cause"]==CAUSE_MAP.get(kind))
        action=sum(1 for _,kind,r in rows
                   if ACTION_OK.get(CAUSE_MAP.get(kind,""),"") in r["action"])
        baseline=sum(1 for tid,kind,r in rows if kind in base.get(tid,[]))
        return dict(cases=len(rows),correct_cause=cause,correct_action=action,
                    baseline_correct_label=baseline,
                    cause_rate=round(cause/len(rows),4) if rows else 0,
                    action_rate=round(action/len(rows),4) if rows else 0,
                    baseline_rate=round(baseline/len(rows),4) if rows else 0)
    known=score(rows)
    new_rows=[]
    for kind in ["wrong_side","wrong_product","price_mismatch","fee_deducted"]:
        new_rows+=_mutated(trades,entries,grouped,kind)
    new=score(new_rows)
    # unsolvable: unknown trade + ambiguous (entry matches qty/amount but no flag context removed)
    # 20 unsolvable: 10 unknown trade records + 10 claimed exceptions whose
    # entry matches the trade exactly (no evidence of any error)
    unsolvable=[(999900+i,"cannot determine",
                 investigate(999900+i,Tools(trades,entries,grouped))) for i in range(10)]
    perfect=[t for t in trades if t.trade_id not in truth][:10]
    for t in perfect:
        entry=dict(product_id=t.product_id,side=t.side,price=t.price,quantity=t.size,
                   amount=t.price*t.size,posted_at=t.trade_time,
                   source_trade_ref=t.trade_id,status="posted")
        rest=[e for e in entries if e["source_trade_ref"]!=t.trade_id]
        unsolvable.append((t.trade_id,"cannot determine",
                           investigate(t.trade_id,Tools(trades,rest+[entry],grouped))))
    # unflagged clean trades: investigator should not invent a cause
    flagged={g["trade_id"] for g in grouped}
    clean=[t for t in trades if t.trade_id not in flagged and t.trade_id not in truth][:20]
    unflagged=[(t.trade_id,"cannot determine",investigate(t.trade_id,Tools(trades,entries,grouped))) for t in clean]
    def special(rows):
        return dict(cases=len(rows),
          correct_cause=sum(1 for _,exp,r in rows if r["cause"]==exp),
          correct_action=sum(1 for _,exp,r in rows if ACTION_OK[exp] in r["action"]),
          baseline_correct_label=0)
    unsupported=0
    for tid,_,r in rows:
        valid={tid}|{i for i,e in enumerate(entries) if e["source_trade_ref"]==tid}
        if not set(r["evidence"])<=valid: unsupported+=1
    return dict(cases=known["cases"],investigator_correct_cause=known["correct_cause"],
      baseline_correct_label=known["baseline_correct_label"],
      investigator_accuracy=known["cause_rate"],baseline_accuracy=known["baseline_rate"],
      known_types=known,new_error_types=new,unsolvable=special(unsolvable),
      unflagged_clean=special(unflagged),unsupported_evidence=unsupported,
      avg_steps=round(sum(r["steps"] for _,_,r in rows)/len(rows),2),
      avg_latency_ms=round(sum(r["latency_ms"] for _,_,r in rows)/len(rows),2),
      cost_per_case_usd=0.0)

if __name__=="__main__":
    out=pathlib.Path(__file__).resolve().parents[2]/"frontend"/"public"/"investigator_eval.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    data=run_eval(); out.write_text(json.dumps(data,indent=1)); print(json.dumps(data,indent=1))
