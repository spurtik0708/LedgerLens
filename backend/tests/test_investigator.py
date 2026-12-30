import pathlib, re
from decimal import Decimal
from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile
from app.detection import rule_flags, ml_flags, group_flags
from app.investigator import Tools, investigate
from app.investigator_eval import run_eval
import inspect, app.investigator as inv_mod
ROOT=pathlib.Path(__file__).resolve().parents[2]

def setup():
    t=synthetic_trades(500,seed=1); e,err=build_ledger(t,seed=1,error_rate=0.2)
    g=group_flags(rule_flags(t,e,reconcile(t,e))+ml_flags(t,e))
    return t,e,g

def test_renamed_rule_based_investigator():
    for f in ["README.md","PROJECT.md","frontend/src/App.tsx"]:
        assert not re.search(r"\bagent\b",(ROOT/f).read_text(),re.I),f
    assert "Rule-based investigator" in (ROOT/"frontend/src/App.tsx").read_text()

def test_checks_side_product_price():
    t,e,g=setup(); trade=t[0]
    base=[x for x in e if x["source_trade_ref"]!=trade.trade_id]
    orig=[dict(x) for x in e if x["source_trade_ref"]==trade.trade_id]
    if not orig: orig=[dict(product_id=trade.product_id,side=trade.side,price=trade.price,
        quantity=trade.size,amount=trade.price*trade.size,posted_at=trade.trade_time,
        source_trade_ref=trade.trade_id,status="posted")]
    for mutate,cause in [
        (lambda x:x.update(side="sell" if trade.side=="buy" else "buy"),"wrong side"),
        (lambda x:x.update(product_id="ETH-USD" if trade.product_id=="BTC-USD" else "BTC-USD"),"wrong product"),
        (lambda x:x.update(price=trade.price*Decimal("1.05")),"price mismatch")]:
        entry=dict(orig[0]); mutate(entry)
        r=investigate(trade.trade_id,Tools(t,base+[entry],g))
        assert r["cause"]==cause,(cause,r["cause"])

def test_eval_new_unsolvable_unflagged():
    d=run_eval()
    assert d["new_error_types"]["cases"]==80
    assert d["unsolvable"]["cases"]>=20 and d["unflagged_clean"]["cases"]==20
    assert d["known_types"]["correct_action"]>0
    assert "injection" not in str(d).lower()

def test_no_prompt_injection_claim():
    for f in ["README.md","PROJECT.md","docs/INVESTIGATOR_DESIGN.md"]:
        s=(ROOT/f).read_text().lower()
        assert "prompt-injection cases escalate" not in s
        assert "no prompt-injection claim" in s

def test_related_exceptions_are_related():
    t,e,g=setup(); tools=Tools(t,e,g)
    tid=g[0]["trade_id"]; rel=tools.search_related_exceptions(tid)
    assert rel and all(r["related_score"]>=3 and r["related_why"] for r in rel)
    assert all(r["trade_id"]!=tid for r in rel)
    assert rel!=[x for x in g if x["trade_id"]!=tid][:20]

def test_chatbot_and_readme_dedup():
    app=(ROOT/"frontend/src/App.tsx").read_text()
    assert "investigator_accuracy" in app and "agent_accuracy" not in app
    readme=(ROOT/"README.md").read_text()
    assert readme.count("Rule-based investigator + chatbot")==1
    assert readme.count("## Investigation")==0

def test_investigator_trace_and_no_labels():
    t,e,g=setup(); r=investigate(g[0]["trade_id"],Tools(t,e,g))
    assert r["steps"]<=8 and r["evidence"] and r["cost_usd"]==0
    assert "injected" not in inspect.getsource(inv_mod).lower().replace("never sees injected","")
