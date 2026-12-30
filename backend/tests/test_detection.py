from app.replay import synthetic_trades, build_ledger
from app.matching import reconcile
from app.detection import rule_flags, ml_flags, evaluate

def run():
    trades=synthetic_trades(2000,seed=42)
    entries,errors=build_ledger(trades,seed=42,error_rate=0.15)
    recon=reconcile(trades,entries)
    return trades,entries,errors,recon

def test_rules_detect_missing_and_duplicate():
    trades,entries,errors,recon=run()
    flags=rule_flags(trades,entries,recon)
    ev=evaluate(flags,errors)
    assert ev["by_error_type"]["missing"]["recall"]>0.8
    assert ev["by_error_type"]["duplicate"]["recall"]>0.8
    assert all(f.reason for f in flags)

def test_ml_adds_unusual():
    trades,entries,errors,recon=run()
    flags=rule_flags(trades,entries,recon)+ml_flags(trades,entries)
    ev=evaluate(flags,errors)
    assert ev["overall"]["f1"]>0.5

def test_unusual_not_flagged_missing():
    trades,entries,errors,recon=run()
    flags=rule_flags(trades,entries,recon)
    unusual={e["trade_id"] for e in errors if e["error_type"]=="unusual_activity"}
    missing_flagged={f.trade_id for f in flags if f.exception_type=="missing"}
    assert not (unusual & missing_flagged)

def test_split_not_counted_as_error():
    trades,entries,errors,recon=run()
    flags=rule_flags(trades,entries,recon)
    ev=evaluate(flags,errors)
    assert "split_entry" not in ev["by_error_type"]

def test_grouped_one_exception_per_trade():
    from app.detection import group_flags
    trades,entries,errors,recon=run()
    flags=rule_flags(trades,entries,recon)+ml_flags(trades,entries)
    grouped=group_flags(flags)
    assert len({g["trade_id"] for g in grouped})==len(grouped)
    assert all(g["reasons"] for g in grouped)
    assert sum(len(g["reasons"]) for g in grouped)==len(flags)
